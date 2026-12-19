# Recovery and monitoring

## Before upgrading an existing installation

1. The operator generates a separate Fernet key in each environment using the README command. Store CONSENT_ENCRYPTION_KEY in private configuration and back up the key separately from the database. Never print it in CI logs or commit it.
2. Verify a restorable backup. The database owner applies migrations/007_consent_receipts.sql through the existing table setup process, staging first. Grant the application SELECT, INSERT, UPDATE and DELETE on consent_receipts. Do not grant app-wide schema ownership. Leave INITIALIZE_DATABASE off. Missing keys or pending tables block startup.
3. Verify key recovery against disposable evidence before accepting accounts. For rotation, supply comma-separated keys, newest first. Keep earlier keys while records or retained backups still need them. Removing the only working key destroys access. Only authorized operators with both the encrypted data and the key should review a receipt. No public or admin web route exposes it.
4. Existing users must accept happi-5. The confirmation records email, account ID, observed network peer, browser headers, an account-scoped header fingerprint, timestamp, age confirmation, agreement and policy versions. A proxy can mask the user IP. Identical headers can share a fingerprint. Historical records cannot supply missing device information.
5. Verify closure and failed deletion on staging with a disposable account. Check closure and expiry dates, deleted app data and continued access by another user. The four-calendar-year period is product policy pending legal review. Daily Gunicorn maintenance removes expired receipts. Backups have separate lifecycles. After restore, reconcile deletions and run expiry cleanup before reopening service. Keep the table and keys on rollback. Older releases lack the receipt workflow, so suspend account changes during rollback.

## Local evidence

Run only affected tests during edits, for example `python -B -m unittest discover -s tests -p test_table_setup.py`. The release workflow runs full discovery once. Application tests require PostgreSQL 18 on Windows or pg_config and server utilities on Linux. The test cluster uses loopback, generated credentials and temporary storage. It restores a fixture dump into a second database and compares all rows. It does not validate actual hosted backups. Run node --test tests/resource-usage.cjs for request budgets.

## GitHub notifications

After merge, run Happi Rabbit production monitoring manually under Actions. Check the hourly runs and confirm the intended recipient receives GitHub Actions failure notifications. The workflow requires no database credentials. A failed run reports only check names and booleans. A missing run cannot alert itself.

Gunicorn checks daily at startup and every 24 hours. Failed probes retry hourly. The hourly status reader uses cached results and does not query the database. Storage monitoring is optional. Set DATABASE_LIMIT_BYTES to the confirmed PostgreSQL database size budget for an alert at 80 percent. This does not measure compute or provider billing.

For a failure, check the deployed revision and Railway logs. Inspect Brevo authorization for email failures, the configured identity endpoint for signing-key failures and database access for maintenance failures. Retry after correction and retain the successful workflow URL. The mail probe omits recipients. Signing keys cannot prove Google login. Verify actual signup, verification delivery, reset, Google callback, mobile navigation, sign-out and persistence separately before release.
