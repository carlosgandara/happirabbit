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

## Change-based release checks

The protected job compares the entire PR head against its base, including earlier commits. Check the Actions summary for selected modules. Known app changes run their mapped tests plus security, account isolation and item actions. The timer route file also owns account settings, so only timer endpoint bodies qualify for focused checks there. Timer, Gym, Food and Weekly backend changes run the PostgreSQL comparison. Shared code, unfamiliar paths, additions, removals, renames and workflow changes select the full suite.

A successful production-audit job can supply the Python and benchmark results for identical head and base commits. A missing or unverifiable result runs the selected tests. Source, interface, staging revision, browser-resource, container and live deployment checks stay in place. On failure, inspect the first failed step and rerun failed jobs after resolving infrastructure issues. A code correction requires a new revision.

## Release performance comparison

Run `python -B scripts/performance_report.py --base origin/main` from the project root using the application environment and local PostgreSQL tools. Use a trusted base revision. The protected job uses the PR base SHA after checking the staged revision. Its GitHub Actions summary shows the measurements. A missing measurement or exceeded budget fails the job.

Each revision runs three times on fresh disposable local clusters. Each run seeds 50 accounts and exercises 20 single-user workflows, two groups of ten and one group of fifty. Each workflow starts and stops a timer, submits a meal, exercise and weekly visit twice with the same form, and opens other apps. Check exactly one saved record per intended action per account. Seed setup is excluded. Authentication tests use simulated Google responses. Verify the real Google callback and returning account on the deployed revision during final release.

Use the median per metric except for integrity failures, errors, idle SQL and analytics counts, where the maximum must be zero. The p95 request time may increase at most 20% per group. SQL statements, write statements, affected rows and total table growth including indexes may increase at most 10%. Index growth is shown separately and already included in total growth. Browser scripts run against a simulated clock. Idle SQL counts five status probes with the maintenance worker disabled. These are in-process measurements and exclude network, real provider latency and cloud billing.

When a gate fails, inspect the failing group, baseline failures and request counts before comparing timings. Reproduce confirmed defects with a permanent targeted test. Keep the failed run visible and correct the cause before release.
