CREATE TABLE consent_receipts (
 id VARCHAR(48) PRIMARY KEY, user_id INTEGER REFERENCES users(id),
 account_id INTEGER NOT NULL, email VARCHAR(254) NOT NULL,
 terms VARCHAR(32) NOT NULL, privacy VARCHAR(32) NOT NULL,
 accepted_at TIMESTAMP NOT NULL, age_confirmed BOOLEAN, method VARCHAR(16) NOT NULL,
 ip VARCHAR(45), device VARCHAR(64), client VARCHAR(64),
 closed_at TIMESTAMP, expires TIMESTAMP, device_expires TIMESTAMP
);
CREATE INDEX ix_consent_receipts_user_id ON consent_receipts(user_id);
CREATE INDEX ix_consent_receipts_email ON consent_receipts(email);
CREATE INDEX ix_consent_receipts_accepted_at ON consent_receipts(accepted_at);
CREATE INDEX ix_consent_receipts_expires ON consent_receipts(expires);
CREATE INDEX ix_consent_receipts_device_expires ON consent_receipts(device_expires);
INSERT INTO consent_receipts (id,user_id,account_id,email,terms,privacy,accepted_at,method)
SELECT 'legacy-' || ROW_NUMBER() OVER (ORDER BY p.user_id,p.terms_version,p.privacy_version),
 p.user_id,p.user_id,u.email,p.terms_version,p.privacy_version,p.accepted_at,'legacy'
 FROM policy_acceptances p JOIN users u ON u.id=p.user_id;
