# Production safeguards

The application uses short-lived branches. Railway watches main. Merging changes to main triggers production. Local edits, pushing a development branch and routine staging work do not authorize a final release.

## Readiness check

From the project root with Git, Python 3.12 and the authenticated Railway CLI, run `python scripts/production_audit.py`. The command reads settings without printing credentials. It exits nonzero on a failed or unknown check. Use `--source-only` on a committed branch to check the repository without network access. Neither command deploys anything.

The repo owner controls GitHub's release-approval environment. Keep required reviewers empty, administrator bypass off, and production credentials out of Actions. The main ruleset requires a pull request, resolved conversations, an up-to-date branch, production-audit from GitHub Actions and a successful deployment to release-approval. The environment runs automatically for eligible pull requests. Only a merge triggers Railway production. Independent engineering review remains separate.

## Development

[Automatic table setup](../README.md#automatic-table-setup) supports only new table groups. Each numbered SQL file must contain CREATE TABLE IF NOT EXISTS and any CREATE INDEX IF NOT EXISTS statements for that group. Use the same integer ID conventions as 002 and 003. Keep column changes and data migrations outside this path. Verify the snapshot reader has access to new tables before the next export.

1. Start a feature branch from current main. Use isolated test data. Run only relevant checks locally and inspect rendered changes.
2. Increment VERSION once per release candidate. Use major.minor.patch. The first candidate is 0.1.0. This is not a declaration of stability.
3. Never edit or delete a numbered migration. For schema changes, append the next numbered SQL file, for example 004_new_feature.sql. Test it on a disposable PostgreSQL copy and record rollback and compatibility. The audit detects changes to the three existing schema files, enforces numbering and checks for a nonempty migration. It does not execute SQL or prove compatibility. Keep production initialization off.
4. Use a draft PR for iteration. The lightweight job checks source and the safeguard tests. Never expose secrets in PRs or logs.

## Staging and recovery

Use the staging environment in the same Railway project. The service name must be happirabbit. Use an isolated database, different session keys, isolated Google authentication, a staging HTTPS URL and disposable accounts. The owner authorized one shared Brevo sending key. Both environments consume the same mail quota. Use disposable test recipients only in staging and rotate the key in both environments together. Never copy other production secrets or point staging at the live database. Deploy the exact branch commit through GitHub to staging. Set STAGING_URL in the GitHub release-approval environment to the staging Railway HTTPS origin without a trailing slash. Verify /health reports the candidate revision. Confirm separate database identity and grants directly, since different URLs alone cannot establish isolation.

Before commercial promotion or any storage change, take a consistent encrypted backup and restore it to an isolated target. Verify schema, ownership and counts. Rehearse the previous application revision against the migrated copy. If rollback would lose data, block release and design a forward fix. Do not store private records, database URLs or backup links in this repository.

## Privacy and legal readiness

Before publishing revised terms or privacy disclosures, review the operator, support contact, privacy controls, retention, dispute terms and privacy request process. A configured email address alone does not establish mailbox verification or legal review. Record outstanding items in the release decision.

## Production deployment

1. **Database preservation.** Verify the existing storage settings and compare account ownership, saved records and active timers before and after deployment. Investigate unexpected differences immediately.
2. **Security.** Keep branch protection, secret scanning, isolation and access tests enabled. Production credentials stay out of the pull request workflow.
3. **Functionality.** After staging serves the exact commit and the local audit passes, mark the pull request ready. GitHub runs the tests automatically. No separate approval click, report links or cosmetic review are required.
4. **Startup.** GitHub builds and starts the container against disposable storage. Merge the tested commit through the protected PR only after checks pass. Confirm Railway serves the merged main revision and sign-in page.
5. **Rollback.** Record the previous working revision. If verification fails, stop promotion and use a compatible revert through the protected path. Never roll back database contents as a side effect of deploying code.
