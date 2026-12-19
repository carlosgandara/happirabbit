CREATE TABLE IF NOT EXISTS consent_receipts(
 receipt TEXT PRIMARY KEY, owner INTEGER REFERENCES users(id),
 evidence TEXT NOT NULL, closed_at TIMESTAMP, expires_at TIMESTAMP,
 CHECK ((owner IS NOT NULL AND closed_at IS NULL AND expires_at IS NULL)
 OR (owner IS NULL AND closed_at IS NOT NULL AND expires_at > closed_at AND expires_at IS NOT NULL)));
CREATE INDEX IF NOT EXISTS consent_owner ON consent_receipts(owner);
CREATE INDEX IF NOT EXISTS consent_expiry ON consent_receipts(expires_at);
