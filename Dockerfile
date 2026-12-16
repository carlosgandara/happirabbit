FROM node:24-bookworm-slim AS browser
WORKDIR /build
COPY package.json package-lock.json ./
RUN npm ci
COPY frontend ./frontend
RUN npm run build:neon-auth

FROM python:3.12-slim-bookworm
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 REQUIRE_EXISTING_DATABASE=1 COOKIE_SECURE=1
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY *.py ./
COPY modules ./modules
COPY migrations ./migrations
COPY templates ./templates
COPY static ./static
COPY frontend/forgetful ./frontend/forgetful
COPY --from=browser /build/static/js/neon-signup.bundle.js ./static/js/
USER 10001
CMD ["sh", "-c", "python brevo_probe.py && exec gunicorn --workers 1 --bind 0.0.0.0:${PORT:-8000} app:app"]
