# Production safeguards

The application uses short-lived branches. Railway watches main. Merging changes to main triggers production. Local edits, pushing a development branch and routine staging work do not authorize a final release.

## Readiness check

From the project root with Git, Python 3.12 and the authenticated Railway CLI, run `python scripts/production_audit.py`. The command reads settings without printing credentials. It exits nonzero on a failed or unknown check. Use `--source-only` on a committed branch to check the repository without network access. Neither command deploys anything.

The repo owner controls GitHub's release-approval environment. Keep its sole reviewer set to the owner, administrator bypass off, and production credentials out of Actions. The main ruleset requires a pull request, resolved conversations, an up-to-date branch, production-audit from GitHub Actions and a successful deployment to release-approval. That environment records permission to promote the candidate. Only a merge triggers Railway production. Owner approval can be given on the owner's own PR. Independent engineering review remains separate.

## Development

1. Start a feature branch from current main. Use isolated test data. Run only relevant checks locally and inspect rendered changes.
2. Increment VERSION once per release candidate. Use major.minor.patch. The first candidate is 0.1.0. This is not a declaration of stability.
3. Never edit or delete a numbered migration. For schema changes, append the next numbered SQL file, for example 002_add_index.sql. Test it on a disposable PostgreSQL copy and record rollback and compatibility. The audit detects changes to the three existing schema files, enforces numbering and checks for a nonempty migration. It does not execute SQL or prove compatibility. Keep production initialization off.
4. Use a draft PR for iteration. The lightweight job checks source and the safeguard tests. Never expose secrets in PRs or logs.

## Staging and recovery

Use the staging environment in the same Railway project. The service name must be happirabbit. Use an isolated database, different session keys, isolated Google authentication, a staging HTTPS URL and disposable accounts. The owner authorized one shared Brevo sending key. Both environments consume the same mail quota. Use disposable test recipients only in staging and rotate the key in both environments together. Never copy other production secrets or point staging at the live database. Deploy the exact branch commit through GitHub to staging. Set STAGING_URL in the GitHub release-approval environment to the staging Railway HTTPS origin without a trailing slash. Verify /health reports the candidate revision. Confirm separate database identity and grants directly, since different URLs alone cannot establish isolation.

Before commercial promotion or any storage change, take a consistent encrypted backup and restore it to an isolated target. Verify schema, ownership and counts. Rehearse the previous application revision against the migrated copy. If rollback would lose data, block release and design a forward fix. Do not store private records, database URLs or backup links in this repository.

## Privacy and legal readiness

Before publishing revised terms or privacy disclosures, review the [six-item checklist for happirabbit.com](privacy-operations.md). A configured email address alone does not establish mailbox verification or legal review. Record outstanding items in the release decision.

## Routine production and commercial launch

A routine production request still uses the protected pull request, owner approval, staging revision, storage and security checks, required tests, container startup and deployed verification. A staging push alone never authorizes production. The audit reads the full diff against the base commit, including both sides of renames. Keep separate release branches for unrelated changes.

| Scope | Eligible work | Required reports |
| --- | --- | --- |
| routine | Recognized UI templates, styles, navigation, the exact approved tracking paragraph removal and listed supporting files | storage_verification, rollback, staging_smoke, affected_tests, reference_comparison |
| account | Recognized account and authentication files, optionally with routine changes | All routine reports plus registration_recovery |
| commercial | Commercial launch, terms, privacy, schema, tracking, release tooling, unclassified files or mixed work including these | All account reports plus backup_restore, independent_review, legal_review, support_verification |

Legal review and monitored mailbox confirmation can remain pending for routine and account fixes. They remain mandatory for commercial launch. For affected account flows verify real registration and recovery from each entry point. Inspect behavior as well as paths. For example, hiding an agreement in CSS requires commercial review. Use RELEASE_SCOPE=account or RELEASE_SCOPE=commercial locally and in the protected GitHub environment to raise the scope. An unset value selects automatic classification. A lower setting cannot downgrade a stricter diff. Remove temporary overrides after the run. A commercial launch always uses the commercial override, including when the last change is cosmetic.

For every production candidate compare user ownership, per-account activity counts and active timers before and after deployment. Document any concurrent user writes. Stop and investigate unexpected differences. Record security and affected workflow checks in affected_tests. Run the existing source checks and container smoke test for all scopes. Routine CI runs interface and module regressions. Higher scopes run the full suite. Keep the protected job and explicit owner approval in all cases.

## Commercial release preparation

After the owner's explicit final release command, obtain an independent review against the references and approved scope. Verify sign-up, delivery, Google callback, recovery, account isolation and persistence on staging. Capture traceable evidence tied to the full candidate commit. Keep private reports access-controlled.

## Evidence for production updates

The owner supplies RELEASE_EVIDENCE as a GitHub release-approval environment variable and the same JSON in the local audit environment. Use a JSON object with commit (40 lowercase hex characters), verified_at (UTC ISO 8601 timestamp) and an HTTPS report reference for each required key in the scope table. The complete commercial list follows.

- legal_review
- support_verification
- affected_tests
- backup_restore
- rollback
- staging_smoke
- independent_review
- reference_comparison
- registration_recovery
- storage_verification

Use non-sensitive report references only. Never include access tokens or signed URLs. The check verifies presence, revision and a 24-hour freshness window. A person must open the reports, verify results and, when applicable, the independent reviewer's identity, and reject stale or incomplete evidence. Run the full local readiness audit before authorizing promotion. The hosted job independently checks the staging health revision. It does not have Railway credentials.

Mark the PR ready only after these checks. The owner inspects the exact diff including workflows and dependencies, then approves the GitHub environment. The protected job runs evidence checks, automated tests, Docker build and a disposable startup check. If any step fails, correct the issue and repeat affected checks. Never merge a failed or unreviewed revision.

After merge, check the Actions verification job and Railway deployment. Verify the exact main revision, health, sign-in, saved data and critical workflows. If verification fails, stop further promotions and record the incident. Prefer a reviewed revert PR when compatible. A code rollback does not restore lost database writes. Storage recovery requires separate authorization, a verified backup and reconciliation of newer records. Tag a release only after verification.

GitHub rules do not prevent direct Railway CLI uploads, manual redeploys or administrators editing provider settings. Restrict provider membership and deployment tokens separately. Do not store production deployment credentials in pull-request workflows.

## Rollback to 6f67c73 with migration 002 present

Pause writes. Use the authorized migration role on the verified target and run psql with -X -v ON_ERROR_STOP=1 -v receipt_years=4 -v device_years=4 -f scripts/rollback_consent.sql, substituting the deployed retention settings. This rollback-only trigger detaches receipts before the old app deletes a user. Verify the app role can update receipts and rehearse closure on an isolated restore. Stop on any error. Keep registration and new policy submissions paused during rollback because the earlier revision cannot capture the new evidence. Preserve the purge schedule with the newer CLI. On forward recovery pause writes and compare both tables before resuming. Drop the temporary trigger on happi.users then the function happi.close_legacy_receipts() in one transaction after the current release handles closure again. Keep evidence intact.
