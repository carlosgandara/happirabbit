"""Account-scoped policy evidence. Never emit these fields to diagnostics."""
import calendar
import hmac
import re
import secrets
from ipaddress import ip_address
from flask import current_app, g, request
from models import ConsentReceipt as Receipt, db

COOKIE = "hr_consent_browser"


def client_ip():
    if current_app.config["BEHIND_RAILWAY"] and not current_app.config["TRUST_EDGE_IP"]:
        return None
    raw = request.headers.get("X-Real-IP") if current_app.config["TRUST_EDGE_IP"] else request.remote_addr
    try:
        return str(ip_address(raw)) if raw and "%" not in raw else None
    except ValueError:
        return None


def client_label():
    ua = request.headers.get("User-Agent", "")[:512]
    browser = next((label for marker, label in (
        ("Edg/", "Edge"), ("OPR/", "Opera"), ("Firefox/", "Firefox"), ("FxiOS/", "Firefox"),
        ("Chrome/", "Chrome"), ("CriOS/", "Chrome"), ("Safari/", "Safari")
    ) if marker in ua), "Unknown")
    system = next((label for marker, label in (
        ("iPhone", "iOS"), ("iPad", "iPadOS"), ("Android", "Android"),
        ("Windows", "Windows"), ("Macintosh", "macOS"), ("Linux", "Linux")
    ) if marker in ua), "Unknown")
    return f"{browser} / {system}"


def capture(user, terms, privacy, at, method):
    token = request.cookies.get(COOKIE, "")
    if not re.fullmatch("[A-Za-z0-9_-]{43}", token):
        token = secrets.token_urlsafe(32)
    g.consent_browser = token
    label = client_label()
    key = current_app.secret_key.encode()
    fingerprint = hmac.digest(key, f"consent-v1|{user.id}|{token}|{label}".encode(), "sha256").hex()
    db.session.add(Receipt(id=secrets.token_hex(16), user_id=user.id, account_id=user.id,
        email=user.email, terms=terms, privacy=privacy, accepted_at=at, age_confirmed=True,
        method=method, ip=client_ip(), device=fingerprint, client=label))


def set_browser_cookie(response):
    if g.get("consent_browser") and response.status_code < 400:
        response.set_cookie(COOKIE, g.consent_browser, httponly=True, samesite="Lax",
                            secure=current_app.config["COOKIE_SECURE"], max_age=365*86400)


def anniversary(at, years):
    year = at.year + years
    return at.replace(year=year, day=min(at.day, calendar.monthrange(year, at.month)[1]))


def close_receipts(uid, now):
    config = current_app.config
    Receipt.query.filter_by(user_id=uid).update(dict(user_id=None, closed_at=now,
        expires=anniversary(now, config["CONSENT_YEARS"]),
        device_expires=anniversary(now, config["CONSENT_DEVICE_YEARS"])))


def purge(connection, now):
    def batch(column):
        return db.select(Receipt.id).where(column <= now).order_by(column).limit(500)
    removed = connection.execute(db.delete(Receipt).where(Receipt.id.in_(batch(Receipt.expires))))
    cleared = connection.execute(db.update(Receipt).where(Receipt.id.in_(batch(Receipt.device_expires)))
        .values(ip=None, device=None, client=None, device_expires=None))
    return removed.rowcount + cleared.rowcount
