
## 2026-12-14 · Family integration checks

The first isolated launch rejected a loopback origin and then a reserved SQLite filename. Limited local HTTP to the four explicit loopback addresses with FAMILY_LOCAL enabled and gave each fixture a separate local database filename. Cleanup also failed on Windows with WinError 32 because the test held an open SQLite handle. Close that connection explicitly before deleting temporary data. A repeated four-app run completed including cleanup. No live records were used.

Open verification items include actual Google callbacks, real provider mail, migration rehearsal, hosted sessions and rollback. The local tests simulate external identity and email services. Do not infer customer readiness from local checks.

## 2026-12-14 · Empty timer preview

The disconnected local preview used an empty database. Verified ownership across the source accounts and imported the selected account into happiRabbit. The runtime connection returned 194 timer logs. Keep existing-storage checks enabled and verify actual records before deployment. The local preview and temporary import files were deleted.

## 2026-12-14 · Brevo access remains open

The sender probe returned HTTP 401 with an IP rejection. Check the outbound address from the actual runtime against the authorized IP list. Verify delivery with a disposable inbox after authorization. The probe alone cannot confirm delivery.

## 2026-12-14 · Open Railway build failure

Production service happirabbit failed at build time. Railpack listed only README.md from the initial GitHub commit c5f7f78. The application and Dockerfile are absent from that revision. Linking the CLI verified the project and service only. Before deploying, configure and verify storage and runtime secrets, publish the application source excluding secrets, then verify build, startup and saved records. Check repository contents before enabling future builds.

### 2026-12-14 · Production promotion 775ef8f held
The exact PR 2 commit started on Railway staging and /register returned 200 without the tracking paragraph. Production remains on 6f67c73. Protected audit passed storage, source and staging checks but lacked current revision evidence. The first deployment of release tooling triggers commercial scope. Obtain fresh reports including independent review and restore checks through the explicit final release process. The staging Brevo probe failed with HTTP 401 for 152.55.180.228. Recheck outbound authorization and test actual delivery. Staging has the extra 002 receipt table from PR 1. Verify closure compatibility before deletion tests. Production does not use that migration.

### 2026-12-14 · Production deployment 63333cc
Resolved the manual report blocker by replacing report URL validation with automated staging, source, functionality and container checks. PR 2 merged after GitHub run 49463528696 passed. Railway and the post-merge verification confirmed the merged revision. The live register page omitted the tracking paragraph and retained both fields. Read-only comparisons of all rows in 14 account and application tables matched, including active sessions. The signed-in card was tested locally.
Open email incident. The production startup probe returned Brevo HTTP 401 for 152.55.180.174 after the deployment. Staging separately reported 152.55.182.29. Confirm the addresses in Brevo and verify actual registration and recovery delivery after authorization. Recheck outbound addresses after each deployment.

### 2026-12-14 · Invalid form token on event logging
Production 63333cc returned HTTP 400 on a dot tap. The rendered form used token while the global request guard expected csrf_token. Tests supplied both names, hiding the fault. The production branch omitted an earlier fix. Reproduced the rejection in a disposable browser session. Restored the shared field and standalone forms, kept the global check and removed the conflicting weekly guard. Also restored the namespaced goal creation route check. Platform.test_modules submits actual rendered fields, rejects absent and invalid tokens and checks retry deduplication. All 11 local tests passed. Browser checks verified event persistence through sign-out, weekly progress, timer history and reminder completion. Preserve these checks across branches.

Production follow-up, 2026-12-14. Staging d28c71f confirmed one event and one journal entry after reload. GitHub run 49465238329 passed. Production cd3763e passed health, sign-in and signed-out route checks. Thirteen tables matched exactly. Existing active timer preserved and another account had a new timer. No authenticated production writes performed. Open Brevo incident persists with HTTP 401 on production 152.55.181.51 and staging 152.55.180.10. Check authorized senders and verify delivery after IP authorization.

### 2026-12-15 Local Google setup for a returning user
Local preview based on cd3763e used a disposable SQLite database without the verified identity. The signup callback also showed setup before checking identity. No server exception was required. Restored a separate writable PostgreSQL copy from the verified local snapshot and reused the sign-in lookup before registration. Keep previews on the working copy and check the effective database, issuer and records before interpreting an empty profile. Three interface tests passed. Desktop and mobile checks used simulated new and returning Google responses. Real sign-in reached Google. End-to-end account selection and callback remain unverified.

### 2026-12-15 RabbitFood form rendering (local)
The first dashboard render failed with UndefinedError because the editor macro imported before the shared layout defined its form helpers. Importing inside the body block restored the CSRF fields. Verified with test_food_history, test_food_isolation and test_interface_direct_sidebar. Check rendered forms after moving shared template imports.

### 2026-12-15 Gym Journal grouping and navigation (local, resolved)

A single exercise repeated its set count three times across weekly, daily and exercise summaries. The focused assertion expected two. The first layout correction omitted the nested set loop and broke Gym template rendering, which the sidebar and Gym checks detected. Restored the loop and used a details label when one exercise accounts for the entire day. The mobile check also caught the Journal title wrapping within the word, so the time zone now wraps independently. All 13 focused tests passed. Keep the daily count, grouped entry, direct navigation and mobile checks together when editing this shared template.
