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

Before promotion, take a consistent encrypted backup and restore it to an isolated target. Verify schema, ownership and counts. Rehearse the previous application revision against the migrated copy. If rollback would lose data, block release and design a forward fix. Do not store private records, database URLs or backup links in this repository.

## Privacy and legal readiness

Before publishing revised terms or privacy disclosures, review the [six-item checklist for happirabbit.com](privacy-operations.md). A configured email address alone does not establish mailbox verification or legal review. Record outstanding items in the release decision.

## Final release only

After the owner's explicit final release command, obtain an independent review against the references and approved scope. Verify sign-up, delivery, Google callback, recovery, account isolation and persistence on staging. Capture traceable evidence tied to the full candidate commit. Keep private reports access-controlled.

The owner supplies RELEASE_EVIDENCE as a GitHub release-approval environment variable and the same JSON in the local audit environment. Use a JSON object with commit (40 lowercase hex characters), verified_at (UTC ISO 8601 timestamp) and an HTTPS report reference for each of the following keys.

- backup_restore
- rollback
- staging_smoke
- independent_review
- reference_comparison
- registration_recovery
- storage_verification

Use non-sensitive report references only. Never include access tokens or signed URLs. The check verifies presence, revision and a 24-hour freshness window. A person must open the reports, verify results and the independent reviewer's identity, and reject stale or incomplete evidence. Run the full local readiness audit before authorizing promotion. The hosted job independently checks the staging health revision. It does not have Railway credentials.

Mark the PR ready only after these checks. The owner inspects the exact diff including workflows and dependencies, then approves the GitHub environment. The protected job runs evidence checks, automated tests, Docker build and a disposable startup check. If any step fails, correct the issue and repeat affected checks. Never merge a failed or unreviewed revision.

After merge, check the Actions verification job and Railway deployment. Verify the exact main revision, health, sign-in, saved data and critical workflows. If verification fails, stop further promotions and record the incident. Prefer a reviewed revert PR when compatible. A code rollback does not restore lost database writes. Storage recovery requires separate authorization, a verified backup and reconciliation of newer records. Tag a release only after verification.

GitHub rules do not prevent direct Railway CLI uploads, manual redeploys or administrators editing provider settings. Restrict provider membership and deployment tokens separately. Do not store production deployment credentials in pull-request workflows.
