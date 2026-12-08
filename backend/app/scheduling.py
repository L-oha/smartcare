"""Interpret scheduling preferences without sending free text off the server."""
import re

from sqlmodel import Session, select

from .models import Provider, Slot


# Example phrases define the classes of this small nearest-example model.
TIME_EXAMPLES = {
    (8, 12): ("morning", "before noon", "early in the day", "before lunch"),
    (12, 17): ("afternoon", "after lunch", "midday"),
    (15, 24): ("after 3", "after 3 pm", "after three", "late afternoon"),
    (17, 24): ("evening", "after 5", "after 5 pm", "after work"),
}


def words(message):
    return re.findall(r"[a-z0-9]+", message.lower())


def similarity(message, example):
    tokens = words(example)
    width = len(tokens)
    if not all(token in message for token in tokens):
        return 0
    return max(
        (sum(a == b for a, b in zip(message[i:i + width], tokens))
         for i in range(len(message) - width + 1)),
        default=0,
    )


def interpret(message, specialties):
    tokens = words(message)
    choices = [(similarity(tokens, example), hours)
               for hours, examples in TIME_EXAMPLES.items() for example in examples]
    score, hours = max(choices, key=lambda choice: choice[0])
    specialty = next(
        (name for name in specialties if similarity(tokens, name) == len(words(name))),
        None,
    )
    return (hours if score else None), specialty


def available_options(message, session: Session, now):
    rows = session.exec(
        select(Slot, Provider).join(Provider)
        .where(Slot.is_booked.is_(False), Slot.start_time > now)
    ).all()
    hours, specialty = interpret(message, sorted({provider.specialty for _, provider in rows}))
    rows.sort(key=lambda row: (
        -int(bool(specialty and row[1].specialty == specialty))
        -int(bool(hours and hours[0] <= row[0].start_time.hour < hours[1])),
        row[0].start_time,
        row[0].id,
    ))
    options = [
        {"slot_id": slot.id, "provider": provider.name, "specialty": provider.specialty,
         "start_time": slot.start_time.isoformat()}
        for slot, provider in rows[:5]
    ]
    return options, {"hours": hours, "specialty": specialty}
