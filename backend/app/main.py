import base64, hashlib, hmac, json, os, secrets
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional

import httpx
from fastapi import FastAPI, Depends, HTTPException, Header
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, JSONResponse
from sqlalchemy import update
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, select

from .database import create_db_and_tables, get_session, engine
from .models import User, Provider, Slot, Appointment
from .validation import normalize_registration
from .scheduling import available_options

app = FastAPI(title="SmartCare API", version="1.0.0")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_credentials=True, allow_methods=["*"], allow_headers=["*"])

SECRET = os.getenv("APP_SECRET") or secrets.token_urlsafe(48)

class RegisterBody(dict): pass

from pydantic import BaseModel
class RegisterRequest(BaseModel):
    full_name: str
    email: str
    password: str
class LoginRequest(BaseModel):
    email: str
    password: str
class AppointmentRequest(BaseModel):
    slot_id: int
    reason: str = "General appointment"
class RescheduleRequest(BaseModel):
    new_slot_id: int
class ProviderRequest(BaseModel):
    name: str
    specialty: str
    bio: str = ""
class SlotRequest(BaseModel):
    provider_id: int
    start_time: datetime
class StatusRequest(BaseModel):
    status: str
class AIRequest(BaseModel):
    message: str

def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 120000)
    return base64.urlsafe_b64encode(salt + digest).decode()

def verify_password(password: str, encoded: str) -> bool:
    raw = base64.urlsafe_b64decode(encoded.encode())
    salt, expected = raw[:16], raw[16:]
    actual = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 120000)
    return hmac.compare_digest(actual, expected)

def make_token(user: User) -> str:
    payload = {"id": user.id, "role": user.role, "email": user.email, "exp": int((datetime.utcnow()+timedelta(hours=12)).timestamp())}
    body = base64.urlsafe_b64encode(json.dumps(payload).encode()).decode().rstrip("=")
    sig = hmac.new(SECRET.encode(), body.encode(), hashlib.sha256).hexdigest()
    return f"{body}.{sig}"

def parse_token(token: str) -> dict:
    try:
        body, sig = token.split(".", 1)
        expected = hmac.new(SECRET.encode(), body.encode(), hashlib.sha256).hexdigest()
        if not hmac.compare_digest(sig, expected): raise ValueError()
        padded = body + "=" * (-len(body) % 4)
        data = json.loads(base64.urlsafe_b64decode(padded).decode())
        if data["exp"] < int(datetime.utcnow().timestamp()): raise ValueError()
        return data
    except Exception:
        raise HTTPException(401, "Invalid or expired token")

def current_user(authorization: Optional[str] = Header(None), session: Session = Depends(get_session)) -> User:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(401, "Login required")
    data = parse_token(authorization[7:])
    user = session.get(User, data["id"])
    if not user: raise HTTPException(401, "User not found")
    return user

def admin_user(user: User = Depends(current_user)) -> User:
    if user.role != "admin": raise HTTPException(403, "Admin access required")
    return user

def seed_data(session: Session):
    admin_email = os.getenv("SMARTCARE_ADMIN_EMAIL", "").strip().lower()
    admin_password = os.getenv("SMARTCARE_ADMIN_PASSWORD", "")
    legacy_admin = session.exec(
        select(User).where(User.email == "admin@smartcare.demo", User.role == "admin")
    ).first()
    if legacy_admin and (admin_email != legacy_admin.email or not admin_password):
        legacy_admin.role = "patient"
        legacy_admin.password_hash = hash_password(secrets.token_urlsafe(48))
        session.add(legacy_admin)
    if admin_email and admin_password:
        admin = session.exec(select(User).where(User.email == admin_email)).first()
        if admin is None:
            session.add(User(full_name="SmartCare Administrator", email=admin_email,
                             password_hash=hash_password(admin_password), role="admin"))
        elif admin.role == "admin" or admin is legacy_admin:
            if not verify_password(admin_password, admin.password_hash):
                admin.password_hash = hash_password(admin_password)
            admin.role = "admin"
            session.add(admin)
    if not session.exec(select(Provider)).first():
        providers = [
            Provider(name="Dr. Maya Johnson", specialty="Family Medicine", bio="Routine checkups and general primary care."),
            Provider(name="Dr. Daniel Kim", specialty="Internal Medicine", bio="Adult preventive care and follow-up visits."),
            Provider(name="Dr. Sofia Patel", specialty="Pediatrics", bio="Primary care appointments for children and adolescents."),
        ]
        session.add_all(providers)
        session.flush()
        seed_demo_slots(session, 7)
    if os.getenv("SMARTCARE_DEMO_SLOTS") == "1":
        seed_demo_slots(session, 30)
    session.commit()


def seed_demo_slots(session: Session, days: int):
    now = datetime.now()
    existing = set(session.exec(
        select(Slot.provider_id, Slot.start_time).where(Slot.start_time > now)
    ).all())
    for provider in session.exec(select(Provider)).all():
        for day in range(1, days + 1):
            for hour in (9, 11, 14, 16):
                start = (now + timedelta(days=day)).replace(
                    hour=hour, minute=0, second=0, microsecond=0
                )
                if (provider.id, start) not in existing:
                    session.add(Slot(provider_id=provider.id, start_time=start))


@app.on_event("startup")
def startup():
    create_db_and_tables()
    with Session(engine) as session:
        seed_data(session)

@app.get("/api/health")
def health():
    return JSONResponse({"status": "ok"}, headers={
        "X-SmartCare-Revision": os.getenv("APP_REVISION", "local"),
        "Cache-Control": "no-store",
    })

@app.post("/api/auth/register")
def register(body: RegisterRequest, session: Session = Depends(get_session)):
    try:
        full_name, email = normalize_registration(body.full_name, body.email, body.password)
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc
    if session.exec(select(User).where(User.email == email)).first(): raise HTTPException(400, "Email already registered")
    user = User(full_name=full_name, email=email, password_hash=hash_password(body.password))
    session.add(user)
    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        raise HTTPException(400, "Email already registered") from None
    session.refresh(user)
    return {"token": make_token(user), "user": {"id":user.id,"full_name":user.full_name,"email":user.email,"role":user.role}}

@app.post("/api/auth/login")
def login(body: LoginRequest, session: Session = Depends(get_session)):
    user = session.exec(select(User).where(User.email == body.email.strip().lower())).first()
    if not user or not verify_password(body.password, user.password_hash): raise HTTPException(401, "Incorrect email or password")
    return {"token": make_token(user), "user": {"id":user.id,"full_name":user.full_name,"email":user.email,"role":user.role}}

@app.get("/api/auth/me")
def me(user: User = Depends(current_user)):
    return {"id":user.id,"full_name":user.full_name,"email":user.email,"role":user.role}

@app.get("/api/providers")
def providers(session: Session = Depends(get_session)):
    return session.exec(select(Provider)).all()

@app.get("/api/slots")
def slots(provider_id: Optional[int]=None, session: Session = Depends(get_session)):
    q = select(Slot).where(Slot.is_booked == False, Slot.start_time > datetime.now())
    if provider_id: q = q.where(Slot.provider_id == provider_id)
    return session.exec(q.order_by(Slot.start_time)).all()

@app.get("/api/appointments")
def my_appointments(user: User = Depends(current_user), session: Session = Depends(get_session)):
    rows = session.exec(select(Appointment).where(Appointment.user_id == user.id).order_by(Appointment.created_at.desc())).all()
    out=[]
    for a in rows:
        s=session.get(Slot,a.slot_id); p=session.get(Provider,s.provider_id) if s else None
        out.append({"id":a.id,"reason":a.reason,"status":a.status,"start_time":s.start_time if s else None,"provider_name":p.name if p else "Unknown","specialty":p.specialty if p else ""})
    return out

@app.post("/api/appointments")
def book(body: AppointmentRequest, user: User = Depends(current_user), session: Session = Depends(get_session)):
    claimed = session.exec(
        update(Slot)
        .where(Slot.id == body.slot_id, Slot.is_booked.is_(False), Slot.start_time > datetime.now())
        .values(is_booked=True)
    )
    if claimed.rowcount != 1:
        raise HTTPException(400, "That time is no longer available")
    appt = Appointment(user_id=user.id, slot_id=body.slot_id, reason=body.reason, status="confirmed")
    session.add(appt)
    session.commit()
    session.refresh(appt)
    return appt

@app.patch("/api/appointments/{appointment_id}/cancel")
def cancel(appointment_id:int,user:User=Depends(current_user),session:Session=Depends(get_session)):
    a=session.get(Appointment,appointment_id)
    if not a or (a.user_id!=user.id and user.role!="admin"): raise HTTPException(404,"Appointment not found")
    if a.status=="cancelled": return a
    a.status="cancelled"; s=session.get(Slot,a.slot_id)
    if s: s.is_booked=False; session.add(s)
    session.add(a);session.commit();session.refresh(a);return a

@app.patch("/api/appointments/{appointment_id}/reschedule")
def reschedule(appointment_id:int,body:RescheduleRequest,user:User=Depends(current_user),session:Session=Depends(get_session)):
    a=session.get(Appointment,appointment_id)
    if not a or a.user_id!=user.id: raise HTTPException(404,"Appointment not found")
    new=session.get(Slot,body.new_slot_id)
    if not new or new.is_booked: raise HTTPException(400,"New time is unavailable")
    old=session.get(Slot,a.slot_id)
    if old: old.is_booked=False; session.add(old)
    new.is_booked=True;a.slot_id=new.id;a.status="confirmed"
    session.add(new);session.add(a);session.commit();return {"ok":True}

@app.get("/api/admin/stats")
def stats(_:User=Depends(admin_user),session:Session=Depends(get_session)):
    return {"patients":len(session.exec(select(User).where(User.role=="patient")).all()),"providers":len(session.exec(select(Provider)).all()),"appointments":len(session.exec(select(Appointment)).all())}

@app.get("/api/admin/appointments")
def admin_appointments(_:User=Depends(admin_user),session:Session=Depends(get_session)):
    out=[]
    for a in session.exec(select(Appointment).order_by(Appointment.created_at.desc())).all():
        u=session.get(User,a.user_id);s=session.get(Slot,a.slot_id);p=session.get(Provider,s.provider_id) if s else None
        out.append({"id":a.id,"patient":u.full_name if u else "Unknown","provider":p.name if p else "Unknown","start_time":s.start_time if s else None,"status":a.status,"reason":a.reason})
    return out

@app.post("/api/admin/providers")
def create_provider(body:ProviderRequest,_:User=Depends(admin_user),session:Session=Depends(get_session)):
    p=Provider(**body.model_dump());session.add(p);session.commit();session.refresh(p);return p

@app.post("/api/admin/slots")
def create_slot(body:SlotRequest,_:User=Depends(admin_user),session:Session=Depends(get_session)):
    if not session.get(Provider,body.provider_id): raise HTTPException(404,"Provider not found")
    s=Slot(**body.model_dump());session.add(s);session.commit();session.refresh(s);return s

@app.patch("/api/admin/appointments/{appointment_id}/status")
def set_status(appointment_id:int,body:StatusRequest,_:User=Depends(admin_user),session:Session=Depends(get_session)):
    if body.status not in {"confirmed","completed","cancelled","no-show"}: raise HTTPException(400,"Invalid status")
    a=session.get(Appointment,appointment_id)
    if not a: raise HTTPException(404,"Appointment not found")
    a.status=body.status;session.add(a);session.commit();return {"ok":True}

@app.post("/api/ai/schedule-assistant")
def ai_schedule(body:AIRequest, user:User=Depends(current_user), session:Session=Depends(get_session)):
    if len(body.message) > 500:
        raise HTTPException(400, "Use 500 characters or fewer.")
    suggestions, preferences = available_options(body.message, session, datetime.now())
    if not suggestions:
        return {"mode": "local-model", "message": "No upcoming times are available.", "suggestions": []}
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        return {"mode": "local-model", "message": "Here are the closest available times.",
                "suggestions": suggestions}
    try:
        options = [{"slot_id": item["slot_id"], "specialty": item["specialty"],
                    "hour": datetime.fromisoformat(item["start_time"]).hour}
                   for item in suggestions]
        response = httpx.post(
            "https://api.openai.com/v1/responses",
            headers={"Authorization": f"Bearer {api_key}"},
            json={
                "model": os.getenv("OPENAI_MODEL") or "gpt-4.1-mini",
                "instructions": (
                    "Rank these appointment slots by the supplied scheduling preferences. "
                    "Return JSON with one key, slot_ids, containing each offered ID exactly once."
                ),
                "input": json.dumps({"preferences": preferences, "options": options}),
                "store": False,
                "text": {"format": {"type": "json_object"}},
            },
            timeout=5.0,
        )
        response.raise_for_status()
        content = next(
            part["text"] for item in response.json()["output"] if item["type"] == "message"
            for part in item["content"] if part["type"] == "output_text"
        )
        ids = json.loads(content)["slot_ids"]
        by_id = {item["slot_id"]: item for item in suggestions}
        if (not isinstance(ids, list) or any(type(value) is not int for value in ids)
                or len(ids) != len(by_id) or set(ids) != set(by_id)):
            raise ValueError("Invalid slot ranking")
        return {"mode": "ai", "message": "Here are the ranked appointment options.",
                "suggestions": [by_id[value] for value in ids]}
    except (httpx.HTTPError, ValueError, TypeError, KeyError, StopIteration):
        return {"mode": "fallback", "message": "Here are the closest available times.",
                "suggestions": suggestions}

# Serve React build in production
DIST = Path(__file__).resolve().parents[2] / "frontend" / "dist"
if DIST.exists():
    app.mount("/assets", StaticFiles(directory=DIST / "assets"), name="assets")
    @app.get("/{full_path:path}", include_in_schema=False)
    def spa(full_path: str):
        return FileResponse(DIST / "index.html")
