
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

### 2026-12-15 Railway source change affected production during staging

Resolved availability incident. The Railway service source connection changed both environments even with staging selected. Production started be2e883 before the owner migration. The first worker error was Pending table migration requires owner setup for 002_rabbitfood. The public endpoint returned HTTP 502 while deployment status reported success. Both encrypted backups passed isolated restore and rollback schema checks. The authorized migration added seven tables in each environment without changing permissions on existing objects. Restored the shared source to protected main and verified the previous revision. Use railway redeploy --commit with the staging environment ID for one-off candidates. Never change the shared service source to stage a PR. Compare both public health revisions before and after.

Independent source review of be2e883 against cd3763e and the approved differences covered auth, navigation, Docker and migrations. Production hold for missing tables and staging cleared after owner migration and exact staging verification. PR 4 passed the source and production-audit checks including the full test suite and Docker startup. Merge 4770e4f passed live verification. All seven signed-out routes redirected to login. After release the original business table counts matched the backups. Activity, diagnostic and acceptance counts changed. Recent diagnostics showed authentication and policy 401/403 responses on timer and activity polling. The snapshot excludes production sequence state, so rebuild sequences on recovery.

### 2026-12-15 Brevo delivery and Google callback verification

Open. Brevo rejected both environments with HTTP 401 at startup after the final deployment. Verify the current egress addresses against the provider allowlist and retest delivery, verification and reset using disposable accounts. Staging reached the Google account chooser. Browser permissions prevented completing the Google callback. Returning login, policy acceptance and signed-in persistence require live verification before closing this incident.

### 2026-12-18 Production Google sign-in blocked before redirect

Open. The production sign-in button showed "Google sign-in could not start." A fresh browser attempt reproduced the failure. Neon Auth POST /sign-in/social returned HTTP 402 GENERIC_QUOTA_EXCEEDED with the production origin allowed. The specific exhausted quota is unknown. Check Neon usage and restore capacity, then verify the Google redirect, callback and returning account session. Monitor usage and check provider status codes before changing trusted domains.

### 2026-12-18 Production database quota and nightly snapshot failure

Open. The dedicated read-only PostgreSQL connection also returned a quota error. The Windows snapshot task returned 1 at 08:31 Pacific and recorded an OperationalError before pg_dump. Its original error detail is unavailable. No verified fresh snapshot from this run. Neon did not identify the exhausted resource. Check project usage and branch compute history before attributing cause. Review REMINDER_WORKER and periodic external health checks, visible timer and admin traffic. After capacity returns, verify reader access, snapshot success and Google login. Monitor quota headroom and failed snapshot status.

### 2026-12-18 Resource regression tests and local database fixture order

Running the platform module before Gym removed the shared temporary test database at platform teardown. Subsequent Gym registration returned 500. Running Gym before platform as in release discovery passed both tests. Run dependent modules before platform teardown. The first resource test also measured a separate countdown expiration query on every timer refresh. Consolidating state lookup and rechecking under lock only on expiration passed the one-query and single-save assertions. No production quota recovery inferred from these local tests.

### 2026-12-18 Resource test isolation and concurrent reminder claims

A synthetic reminder persisted after a resource test, causing the later deletion test to count one unrelated reminder. The resource test now deletes its disposable account through the existing workflow. Both passed in that order. The PostgreSQL measurement fixture initially used unescaped percent placeholders. Using escaped modulo operations allowed 50,000 synthetic rows to load. Four local workers claimed one due row once. Keep one stable mail key for every retry of the same occurrence and verify provider behavior before relying on remote deduplication.

### 2026-12-18 Redundant Google login steps

The Google form opened a second launcher and the verified callback selected the app chooser. The main buttons now initiate the provider handoff directly. Google opens the timer with User permissions and leaves administrator selection in Switch mode. The password form remains independent of provider availability. Local outage rendering and simulated authentication checks passed. The first test posted a mode selection without first loading the form after session rotation. It now loads the form to obtain fresh CSRF protection. Keep live callback verification pending until a real provider handoff is tested. A read-only production connection succeeded during this check. This does not verify provider availability.

### 2026-12-18 Idle return and concurrent renewal

Two requests holding the same expired access cookie and valid refresh cookie returned 200 then 401 in a disposable local reproduction. The first rotated the secret before the second could authenticate. The timer interpreted the second response as a sign-out. The reported three-minute timing was not reproduced. Immediate retries now recover the same successor using the server key, previous secret, signed session context and current or previous five-second window. The server still requires an unexpired matching session. Regression tests verified two successful concurrent requests, bounded retries, rejected stale secrets, expiry and logout. Production verification remains open.

### 2026-12-18 Staging 0.2.1 deployment and Brevo rejection

Open for email. Deployment b68f502d-7dc0-455e-9f2b-e0e347388a8e reached SUCCESS. Staging health returned 6fd0052 and production stayed at 4770e4f. Read-only checks matched all 164 expected columns, table migration checksums and nine application record counts before and after deployment. Signed-out timer redirected to login. Each Google entry reached accounts.google.com in one click. Provider callback and live authenticated idle renewal remain unverified. The staging mail probe returned HTTP 401 with rejected IP 152.55.181.208. Verify the sender IP in Brevo and retest delivery, verification and recovery before relying on email. Recheck egress after deployment.

## 2026-12-18 - Consent retention on account closure

The deletion path removed policy acceptances with the profile. No independent consent evidence survived. Migration 007 and the closure transaction preserve encrypted confirmation evidence separately and schedule expiry four calendar years after closure. Local PostgreSQL and SQLite tests verified deletion, rollback, expiry and access isolation. PostgreSQL dump and restore matched the source fixture. Hosted verification remains open pending owner setup, key configuration and deployment. Previously deleted evidence cannot be recreated by this change.

## 2026-12-18 - Duplicate release suite

The release job ran full discovery twice because the default SQLite invocation remained alongside PostgreSQL. Migration and container checks also used SQLite storage. Removed fallback storage and the redundant run. The source audit checks the release plan, resource checks and change evidence. Eight safeguard tests and two PostgreSQL configuration and migration tests passed locally, including rejection of duplicate commands. Docker startup on the GitHub runner remains unverified.

### 2026-12-18 Password login forced administrator mode picker
Password sign-in sent the granted account to Home with choose_on_login, triggering /choose. Google entered Timer directly. Both now establish User mode and open Timer after required policy checks. Four local tests passed including simulated Google, password recovery, session and admin authorization checks. Keep direct redirect and access-denial assertions. Live Google and hosted verification remain pending.

### 2026-12-18 Staging cbb01bf migration and mail checks
A read-only schema check found three linked receipts in a legacy table with different columns. The first metadata query returned read-only off despite PGOPTIONS. Only SELECT ran. Explicit read-only transactions were verified for subsequent checks. A verified encrypted schema dump preceded the owner transaction. Migration 007 targets encrypted_consent_receipts on this layout. Use the application driver psycopg2 for verification. Both layout tests passed. Deployment 05d497c2-3e41-4715-97e9-9e05af62d6c0 succeeded. Schema checks and nine counts matched. Login and eight signed-out redirects passed. Open for mail. Brevo returned HTTP 401 with rejected staging IP 152.55.182.16. Authorize that IP, confirm a successful hourly probe, then verify delivery. Live Google and password sign-in remain unverified. No production change.

### 2026-12-18 Legacy receipt expiry
Review of cbb01bf found that cleanup selected only the new encrypted table on dual-table installations. Include legacy receipts only after detachment, closure and expiry. Exercise both layouts in the disposable PostgreSQL migration test. Production has no legacy receipt table.

### 2026-12-18 Production deployment b918828 — email verification open
PR 5 merged after independent source approval for 4d57d30, staging audit, PostgreSQL tests and container startup. The production reader could not dump sequence state. The owner authorized a one-time read-only backup, verified by archive inspection and an encryption round trip before migration 007. Keep the key separate. Production Railway deployment e49e1015-b244-48f7-8f4e-9f210bf07db1 reached SUCCESS. Read-only checks across 14 tables matched including the active timer. Signed-out redirects passed. Both Google entry points reached Google. Provider callbacks, delivery, reset and persistence through live sign-out remain unverified.

GitHub verify job 155553335104 reached the correct production revision but failed with HTTP 503. The status endpoint showed mail failure only. Brevo returned HTTP 401 rejecting production IP 152.55.180.24. Authorize the production address, allow the hourly in-process check to retry and rerun failed verification without deploying again. Changing Railway instances can change the outbound address. Previous revision 4770e4f. Preserve additive storage and key on rollback.

### 2026-12-18 Production registration after reported Brevo authorization — open
At 16:12:04 Pacific, support ID 3bfb479120d7dd8694a87b31 matched auth.register HTTP 503 and a Brevo 401 ip_restriction two milliseconds earlier. The disposable inbox was empty. The startup probe logged 152.55.180.24, but this send logged only the rejection category, so its actual egress IP remains unconfirmed. Check the rejected address and time in the Brevo account owning the production key. Authorize only the verified address and retry the same pending registration. Do not redeploy to retry. The isolated rejection and retry test passed using simulated mail. Live delivery, recovery, persistence and test account closure are pending. For future diagnosis, distinguish the send rejection from the cached startup probe.

### 2026-12-18 Production registration retry — delivery confirmed, verification open
After the owner reported updating Brevo IP authorization and resubmitted registration, the disposable inbox displayed one Happi Rabbit verification email at 16:17. A read-only production check found one matching unverified test account, a linked consent receipt and no login session. The cached email probe still returned false and GitHub job 155553335104 remained failed. One delivery confirms this send only. Check the next hourly probe and rerun failed verification when healthy. No live verification link, recovery, login, goal persistence or account closure was confirmed. No redeployment occurred during this retry.

### 2026-12-18 Concurrent timer starts failed locally

The disposable PostgreSQL comparison reproduced primary key IntegrityError responses and missing logs on the base revision during simultaneous starts by different accounts. Per-account locks allowed two users to select the same MAX(id)+1. Starts and imports now allocate keys through the existing PostgreSQL sequences with bounded retries on occupied legacy keys. The concurrent start test, timer and restore tests passed locally. Keep the parallel regression test and check sequence privileges and alignment before deployment. No external database changes or live verification.

### 2026-12-18 Ten-user response budget exceeded locally, open

Against b918828, median p95 was 113.66 ms versus 92.04 ms with a 110.45 ms budget. The report correctly failed. Baseline timer failures changed completed request counts. The exact latency cause remains unknown. Profile common successful routes and database waits under ten simultaneous users before release. Keep the threshold unchanged.

### 2026-12-18 Staging bebdffb - Brevo IP rejection open

Railway staging deployment 88451d0e-2b6b-4047-8ab0-66cd8dd6728f served the expected revision. The startup email probe reported Brevo HTTP 401 for 152.55.181.129. Status returned 503 with email false and identity and retention true. Registration and recovery delivery remain unverified. Authorize only the reported staging address and check the next hourly probe before email tests. Check the current egress IP after each instance replacement. Nine database counts matched before and after. No production change.

### 2026-12-18 Timer start performance verified locally

The ten-user trace found 14 of the 16 slowest requests opening a connection on timer start in one run. Pool queue time was negligible. Each successful start separately read countdown, stopwatch and activity state, then reloaded the expired object after commit. Combine the three reads under the same owner lock and capture the returned values before commit. Keep the regression test for both timer types. No pool size changes.

Four alternating local batches per implementation, 300 requests each with zero failures, gave median timer start times of 103.22 ms for bebdffb and 83.15 ms locally. Median batch p95 across all routes was 82.57 and 81.01 ms respectively. Connection setup and timing variation remain. The original single regression cannot be attributed entirely to the repeated reads. All three release benchmark groups passed locally against b918828. No deployment.

### 2026-12-18 Staging 862b016 registration delivery open

Railway deployment ef3d099f-03b0-4f6c-9a0a-1a5252f73afd passed revision and storage checks. GitHub production-audit 155591385840 passed 69 tests, the browser resource checks, comparison and container startup. The startup Brevo probe rejected 152.55.182.20. After reported authorization, registration at 17:45:30 and retry at 17:46:08 Pacific returned 503. Each send logged HTTP 401 ip_restriction and the disposable mailbox was empty. Send IP remains unconfirmed. Check the exact rejected address in Brevo and retry the pending registration without redeploying. Keep delivery and callback verification open. Browser permissions prevented inspection of Google sign-in. Preserve the existing disposable lifecycle and check each new deployment from its own runtime.

### 2026-12-19 Linked timer integrity before release

Review of 2525919 found that replacing RabbitDot events cascaded their timer links away and background expiry deleted the selected stop dot link before completion. Signed snapshots now carry links and restore them only against the owner's existing timer records. Expiry uses the manual stop completion helper before deletion. Ten local PostgreSQL tests passed including test_restore_timer_link and test_background_expiry. Retain both regression cases. Live verification pending.

### 2026-12-19 Unnecessary timer writes

GitHub run 50571674604 blocked 89a02f3 on write statements at 1, 10 and 50 concurrent users. The 10-user case issued 202 statements versus 181 previously, with 140 rows changed in both runs. Every timer stop updated timer_dots even for an empty session. Check the indexed timer key under the existing owner lock before transferring links. All eight local linked-timer tests passed including test_empty_stop_skips_dot_write. Repeat the protected benchmark before promotion.

### 2026-12-19 Production 280e01b and staging ba931a0 Brevo access

Open. The protected PR 7 checks passed, but GitHub run 50516476567 failed the post-deployment email check. Production deployment 1580bed7-2926-4ddb-af98-1c0dab87d092 returned the expected health revision and all seven signed-out app redirects. The startup probe received HTTP 401 for 152.55.181.246 in production and 152.55.181.243 in staging. Production sender, enable flag and key were present. Account verification and recovery mail are at risk. Reminder mail is separately paused by design.

Authorize the exact current outbound IP in Brevo. Verify delivery with the authorized disposable account, wait for the maintenance retry and rerun the failed verification job. Keep this incident open until confirmed. Check outbound IP rejection on each deployment before changing authentication code. No production rollback or unrelated key rotation.

### 2026-12-20 RabbitDot checklist autosave

The local 0.2.4 browser preview showed Checks not saved after selecting an item. Finish still saved the event. The hidden action field masked form.action, so draft fetch and history navigation received an input instead of the URL. Read getAttribute("action") for both calls. Regression test and disposable PostgreSQL browser verification passed: check, close, reload, reopen, change rate and finish. No hosted changes.

## 2026-12-20 Activity History navigation

PR #9 identified that Earlier and Later reset comparisons because both links omitted pick and mode. Carry both values and test a comparison and earnings round trip. Hosted verification pending.

PR #9 follow-up. Empty windows excluded selected timers and caused a 404. Check missing timer names against the signed-in account’s logs. Test navigation in both directions and rejection for another account.
