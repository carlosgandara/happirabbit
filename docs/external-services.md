# External services

Railway runs the Docker image. To move hosts, supply the same environment on a Linux container host and test HTTPS, callbacks and existing data before switching traffic.

Neon provides PostgreSQL through DATABASE_URL with the happi schema selected. Before moving storage, take a consistent backup and restore it to an isolated PostgreSQL database. Verify permissions, ownership, counts and sign-in before cutover. Pause writes during the final copy. Keep the original intact for rollback and reconcile any later writes before switching back.

Neon Auth uses NEON_AUTH_BASE_URL and NEON_AUTH_LINKING for Google. Disable linking with 0 only after verifying password access. Changing identity providers requires verified relinking of issuer and subject.

Brevo uses ENABLE_EMAIL, BREVO_API_KEY and EMAIL_FROM. Disabling mail prevents verification and recovery delivery. Replace the sender integration and test delivery before switching providers. Enable REMINDER_WORKER=1 on every writer after retiring the legacy service. Workers claim due rows in PostgreSQL and reuse a stable UUID for each occurrence during [Brevo duplicate protection window](https://developers.brevo.com/docs/heterogenous-versions-batch-emails). Test a timed reminder in isolation. Provider switches and hosted rollback remain unverified.
