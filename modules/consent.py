"""Consent evidence belongs to the acceptance transaction, never the activity feed."""
from datetime import UTC, datetime
import hashlib
import hmac
import json
from uuid import uuid4

from cryptography.fernet import Fernet, MultiFernet
from flask import current_app, request
from sqlalchemy import text
from models import db, PolicyAcceptance


def vault(keys):
    if not keys:
        raise RuntimeError("Configure CONSENT_ENCRYPTION_KEY before starting.")
    try:
        return MultiFernet([Fernet(k.strip().encode()) for k in keys.split(",")])
    except (ValueError, TypeError):
        raise RuntimeError("Invalid consent encryption key.") from None


def evidence(user, terms, privacy, accepted, *, legacy=False):
    payload = dict(account_id=user.id, email=user.email, terms=terms, privacy=privacy,
                   accepted_at=accepted.isoformat()+"Z", source="legacy" if legacy else "confirmation")
    if not legacy:
        device = {name: request.headers.get(name, "")[:512] for name in
                  ("User-Agent", "Sec-CH-UA", "Sec-CH-UA-Mobile", "Sec-CH-UA-Platform", "Accept-Language")}
        signature = json.dumps([user.id, device], sort_keys=True).encode()
        fingerprint = hmac.new(current_app.secret_key.encode(), b"consent-device-v1:"+signature,
                               hashlib.sha256).hexdigest()
        # Trust only the server-provided peer address. No client-supplied forwarding headers.
        payload.update(age_confirmed=True, policy_agreed=True, ip=request.remote_addr,
                       device=device, fingerprint=fingerprint)
    return current_app.extensions["consent"].encrypt(json.dumps(payload).encode()).decode()


def receipt_table():
    # Startup chooses between two fixed identifiers after validating the schema.
    return current_app.extensions["receipt_table"]


def record(user, terms, privacy, accepted, *, legacy=False):
    db.session.execute(text(f"""INSERT INTO {receipt_table()}(receipt,owner,evidence)
        VALUES (:receipt,:owner,:evidence)"""),
        dict(receipt=uuid4().hex, owner=user.id,
             evidence=evidence(user, terms, privacy, accepted, legacy=legacy)))


def expiry(closed):
    try:
        return closed.replace(year=closed.year+4)
    except ValueError:  # February 29 when the target century is not a leap year
        return closed.replace(year=closed.year+4, day=28)


def close(user):
    now = datetime.now(UTC).replace(tzinfo=None)
    # Legacy foreign keys must be detached only on an explicit account closure.
    if receipt_table() == "encrypted_consent_receipts":
        db.session.execute(text("""UPDATE consent_receipts SET user_id=NULL, closed_at=:now,
            expires=:expires, device_expires=:expires WHERE user_id=:owner"""),
            dict(owner=user.id,now=now,expires=expiry(now)))
    # Preserve only known facts for earlier confirmations.
    for acceptance in PolicyAcceptance.query.filter_by(user_id=user.id):
        if acceptance.privacy_version in ("happi-1","happi-2","happi-3","happi-4"):
            record(user, acceptance.terms_version, acceptance.privacy_version,
                   acceptance.accepted_at, legacy=True)
    db.session.execute(text(f"""UPDATE {receipt_table()} SET owner=NULL, closed_at=:now, expires_at=:expires
                               WHERE owner=:owner"""),dict(owner=user.id,now=now,expires=expiry(now)))
