
## 2026-12-14 · Family integration checks

The first isolated launch rejected a loopback origin and then a reserved SQLite filename. Limited local HTTP to the four explicit loopback addresses with FAMILY_LOCAL enabled and gave each fixture a separate local database filename. Cleanup also failed on Windows with WinError 32 because the test held an open SQLite handle. Close that connection explicitly before deleting temporary data. A repeated four-app run completed including cleanup. No live records were used.

Open verification items include actual Google callbacks, real provider mail, migration rehearsal, hosted sessions and rollback. The local tests simulate external identity and email services. Do not infer customer readiness from local checks.

## 2026-12-14 · Empty timer preview

The disconnected local preview used an empty database. Verified ownership across the source accounts and imported the selected account into happiRabbit. The runtime connection returned 194 timer logs. Keep existing-storage checks enabled and verify actual records before deployment. The local preview and temporary import files were deleted.

## 2026-12-14 · Brevo access remains open

The sender probe returned HTTP 401 with an IP rejection. Check the outbound address from the actual runtime against the authorized IP list. Verify delivery with a disposable inbox after authorization. The probe alone cannot confirm delivery.

## 2026-12-14 · Open Railway build failure

Production service happirabbit failed at build time. Railpack listed only README.md from the initial GitHub commit c5f7f78. The application and Dockerfile are absent from that revision. Linking the CLI verified the project and service only. Before deploying, configure and verify storage and runtime secrets, publish the application source excluding secrets, then verify build, startup and saved records. Check repository contents before enabling future builds.

## 2026-12-14 · Open Brevo authorization on both Railway environments

Staging and production started with the owner-approved shared sending key and separate databases. Both startup probes returned HTTP 401 with rejected outbound addresses. Email registration and recovery remain unverified. Check the current deployment logs for each rejected IP and authorize those addresses in Brevo. After any redeploy, confirm current egress before testing delivery with a disposable account. Never log API keys or email links.

## 2026-12-14 · Module forms rejected after sign-in

Staging returned HTTP 400 Invalid form token on Create dot. The shared form macro and three individual forms used token instead of csrf_token. Weekly also checked the old name. Existing tests supplied both. Use the shared server check, submit actual rendered hidden fields and verify missing tokens fail. Confirm the deployed workflow before promotion. Registration, verification and recovery delivery succeeded on staging before the fix. Production mail remains unverified.
The rendered form test also exposed an outdated week endpoint comparison hiding Add a goal. Updated it to weekly.week. Local form creation passed for all three modules and missing tokens returned 400.

## 2026-12-14 · Production Google sign-in could not start

Production returned HTTP 403 INVALID_CALLBACKURL on Neon Auth social sign-in before account matching. Local and staging requests returned 200. The production branch trusted the older app origins but omitted the combined service. Added https://happirabbit-production.up.railway.app to its trusted domains without removing existing entries. Confirmed the list, repeated the same start request with HTTP 200 and verified the deployed sign-in button redirected to accounts.google.com. Startup failure resolved. Google authentication, callback and signed-in app session remain unverified because browser permissions block access to Google. Before each domain change verify the exact origin on the correct branch, test signup and sign-in callbacks separately and confirm the returning account can access its data. Do not log tokens or full callback URLs.

### 2026-12-14 · PostgreSQL migration rehearsal · resolved
Staging rehearsal stopped at SET LOCAL ROLE with insufficient privilege. The migration role lacked permission to assume the application role. The trial transaction rolled back. Verify each required grant with has_table_privilege and test read access separately through the actual application connection. Both checks passed without expanding role membership. Use this procedure for isolated roles.

### 2026-12-14 · Staging Brevo probe · open
Revision 400d127 started and served the expected policy. Brevo returned HTTP 401 for outbound IP 152.55.182.32. Email delivery remains unverified. Check the authorized IP list, authorize the staging address and repeat the probe and disposable delivery test. Check the outbound address after each deploy.

### 2026-12-14 · Missing history after consolidation · resolved for reported account
A verified user saw empty history in the combined service. The earlier import covered one selected account. Source data remained in the standalone databases. Matched verified issuer and subject across all three accounts, encrypted and verified a consistent snapshot of each affected data set, rehearsed on a copy and merged only missing records in a serializable transaction. A fresh production read matched source activities, timer history, goals and progress with preserved active session. Before cutover reconcile each authorized account separately, never match on email alone, and distinguish a partial import from a complete migration.

2026-12-14 follow-up on 1c79b59. Staging startup and registration page passed. Brevo returned HTTP 401 for the new outbound IP 152.55.181.255. Previous IP authorization does not cover this address. Keep open until authorized and delivery verified.

### 2026-12-14 · Commercial release 1c79b59194a0f52c52e15d4bf4c63d82ca69a916 · open
Production remains at 6f67c73. Clean commercial audit passed source, branch protections, deployment identity and storage isolation. Failed public policy contact and current release evidence. Independent source reviewer passed the committed source with a hold on promotion. Draft PR 1 has no protected full run. Staging registration returned an email delivery error confirmed by Brevo HTTP 401. Verify staging outbound authorization then repeat disposable registration, recovery, provider callbacks and persistence. Confirm monitored mailbox, operator and counsel decision, retention and scheduled purge. Require owner-reviewed reports before promotion.
Read-only application backup encrypted outside the repository and restored locally. All 22 application tables, their ownership links and sequence values matched. Rehearsed migration 002, rollback SQL, previous sign-in page and restricted-role closure using a synthetic account. Test role simulated app privileges. Production migration credentials, hosted schema ownership and production grants still need verification. Repeat the backup and compare per-account data immediately before promotion.

### 2026-12-14 · Staging email authorization resolved
Registration failed with Brevo 401 after a deployment changed the outbound IP. Following owner authorization of that IP, the same staged revision delivered verification and recovery messages to a disposable inbox. Verified the email link, password change, login, timer save, signed-out protection and journal persistence on return. Recheck after outbound address changes. This verifies email flows on staging only.
Staging 1c79b59 passed this retry. Commercial hold remains for public contact, legal and operational review, Google flows and protected release evidence.

Owner updated the release rules after 1c79b59. Pending mailbox verification and legal documentation are advisory. Historical audit results above describe the previous rules. Other technical gates and deployment approval remain in force.
