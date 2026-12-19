"""Enforce retention without polling idle databases throughout the day."""
from datetime import UTC, datetime, timedelta
from threading import Thread
from time import monotonic, sleep
import os

from sqlalchemy import text
from models import db


def purge(now):
    # Small transactions bound lock time. All identifiers are fixed here.
    from modules.consent import receipt_table
    jobs = ((receipt_table(),"receipt","expires_at",now),
            ("account_tokens","digest","expires_at",now),
            ("login_sessions","id","expires_at",now),
            ("admin_activity","id","at",now-timedelta(days=30)))
    if receipt_table() == "encrypted_consent_receipts":
        jobs += (("consent_receipts", "id", "expires", now),)
    for table, key, stamp, cutoff in jobs:
        detached = " AND user_id IS NULL AND closed_at IS NOT NULL" if stamp == "expires" else ""
        sql = text(f"""DELETE FROM {table} WHERE {stamp}<=:cutoff{detached} AND {key} IN
                   (SELECT {key} FROM {table} WHERE {stamp}<=:cutoff{detached} ORDER BY {stamp} LIMIT 500)""")
        while True:
            with db.engine.begin() as conn:
                if conn.execute(sql,dict(cutoff=cutoff)).rowcount < 500:
                    break


def capacity():
    limit = int(os.getenv("DATABASE_LIMIT_BYTES", "0"))
    if not limit:
        return True
    with db.engine.connect() as conn:
        used = conn.scalar(text("SELECT pg_database_size(current_database())"))
    return used * 5 < limit * 4


def refresh(app, *, failed_only=False):
    from auth import neon_endpoint, neon_public_keys
    import brevo_probe

    def cleanup():
        purge(datetime.now(UTC).replace(tzinfo=None))
        return True

    checks = {"retention": cleanup}
    if os.getenv("DATABASE_LIMIT_BYTES"):
        checks["storage"] = capacity
    if app.config["MAIL_ENABLED"]:
        checks["email"] = brevo_probe.main
    if app.config["NEON_AUTH_LINKING"]:
        checks["identity"] = lambda: neon_public_keys(neon_endpoint()).get_signing_keys()
    previous = app.extensions.get('operations', (0, {}))[1]
    results = {}
    for name, check in checks.items():
        if failed_only and previous.get(name):
            results[name] = True
            continue
        try:
            results[name] = bool(check())
        except Exception as exc:
            results[name] = False
            app.logger.error("Check failed: %s (%s)", name, type(exc).__name__)
    app.extensions["operations"] = (monotonic(), results)
    return all(results.values())


def start(app):
    def run():
        next_full = 0
        while True:
            retry = monotonic() < next_full
            if not retry:
                next_full = monotonic() + 86400
            with app.app_context():
                healthy = refresh(app, failed_only=retry)
            remaining = max(1, next_full - monotonic())
            sleep(remaining if healthy else min(remaining, 3600))
    Thread(target=run, name="maintenance", daemon=True).start()
