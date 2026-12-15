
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
