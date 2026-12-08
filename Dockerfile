FROM node:24-alpine AS frontend
WORKDIR /app/frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

FROM python:3.12-slim
WORKDIR /app
COPY backend/requirements.txt ./backend/requirements.txt
RUN pip install --no-cache-dir -r backend/requirements.txt
COPY backend/ ./backend/
COPY --from=frontend /app/frontend/dist ./frontend/dist
ENV PYTHONPATH=/app/backend
ARG APP_REVISION=local
ENV APP_REVISION=${APP_REVISION}
ENV PORT=8000
EXPOSE 8000
CMD ["sh","-c","uvicorn app.main:app --app-dir backend --host 0.0.0.0 --port ${PORT}"]
