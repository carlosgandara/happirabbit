# Happi Rabbit | Engineering rules

[Rule index](#appendix-a) · [Procedures](#appendix-b) · [Changelog](#appendix-c)

**MUST** means required, **MUST NOT** means prohibited and **SHOULD** means recommended under RFC 2119. Existing requirements remain mandatory.

PRs, tests and incident logs can cite a single rule, for example `DB-006`. IDs stay stable across edits and retired IDs remain reserved.

**Stop and report** applies only to the dependent action under [REL-014](#rel-014). Continue independent work.

<a id="work"></a>
## WORK — Working rules

- <a id="work-001"></a>**WORK-001** Every current and future app MUST follow the same platform rules.
- <a id="work-002"></a>**WORK-002** Agents MUST organize rules by system, keep each rule in one place and link to it from dependent systems.
- <a id="work-003"></a>**WORK-003** Agents MUST write one short sentence per rule and update the existing system section instead of appending notes.
- <a id="work-004"></a>**WORK-004** Agents MUST read the shared rules and the sections for the systems your task touches.
- <a id="work-005"></a>**WORK-005** Agents MUST answer questions with verified facts and MUST NOT make changes when asked only for an explanation.
- <a id="work-006"></a>**WORK-006** Agents MUST identify the affected screen, environment and evidence before recommending a change.
- <a id="work-007"></a>**WORK-007** Agents MUST state what remains unverified instead of guessing.
- <a id="work-008"></a>**WORK-008** Agents MUST explain procedures in order, including prerequisites, verification and recovery.
- <a id="work-009"></a>**WORK-009** Agents MUST use the simplest solution that preserves existing behavior and customer data.
- <a id="work-010"></a>**WORK-010** Agents MUST get explicit approval for extra features, steps, dependencies, services or release gates.
- <a id="work-011"></a>**WORK-011** Agents MUST keep unrelated work out of the change.
- <a id="work-012"></a>**WORK-012** After every code change, agents MUST immediately tell the user which files changed, what changed, why, and which environments were affected.
- <a id="work-013"></a>**WORK-013** Agents MUST report which checks passed, failed or remain unverified and disclose any unintended changes. Agents MUST explain results in plain language, including what changed, what it means for the user and what remains unverified.

- <a id="work-014"></a>**WORK-014** Before taking action, agents MUST tell the user exactly what they will change or check, where, and what they will leave untouched.
- <a id="work-015"></a>**WORK-015** Agents MUST enforce every applicable AGENTS.md rule before acting and stop the affected step on conflicts.
- <a id="work-016"></a>**WORK-016** Before editing, agents MUST inspect existing changes and record only necessary paths with `python scripts/scope.py plan <paths...>`.
- <a id="work-017"></a>**WORK-017** Agents MUST obtain explicit approval before expanding the task, even inside a listed file.
- <a id="work-018"></a>**WORK-018** Agents MUST compare every changed line with the request, remove only their own unrelated edits and preserve other work.
- <a id="work-019"></a>**WORK-019** Agents MUST use the scope checks below without bypassing them or treating a passing check as proof of user intent.

### Scope checks
1. Run `python scripts/scope.py install` once per checkout before planning.
2. Stage only authorized changes, then run `python scripts/scope.py show` to read the staged diff and tree ID.
3. After reviewing every line, run `python scripts/scope.py review <tree-id>` with the ID shown and repeat the review if anything changes.
4. Commit only when authorized. The local hook records the reviewed file list and exact revision in the commit message. GitHub checks that record before promotion. Keep private information out of commit messages.

<a id="plat"></a>
## PLAT — Platform

- <a id="plat-001"></a>**PLAT-001** The platform MUST provide login, sessions, navigation, storage access, email and diagnostics.
- <a id="plat-002"></a>**PLAT-002** Each app MUST own its workflows, business rules and records.
- <a id="plat-003"></a>**PLAT-003** Agents MUST reuse platform services instead of building separate versions inside an app.
- <a id="plat-004"></a>**PLAT-004** Agents MUST keep each app usable without starting or completing a workflow in another app.
- <a id="plat-005"></a>**PLAT-005** Agents MUST route changes to another app's records through the app that owns them.
- <a id="plat-006"></a>**PLAT-006** Agents MUST document only app-specific behavior in each app's section.
- <a id="plat-007"></a>**PLAT-007** Agents MUST run one Flask application from one repository with one deployment per environment.
- <a id="plat-008"></a>**PLAT-008** Agents MUST keep business rules in their owning module and external providers behind shared integrations.
- <a id="plat-009"></a>**PLAT-009** Agents MUST keep routes focused on validation, authorization and responses.
- <a id="plat-010"></a>**PLAT-010** Every app MUST show Archive and Delete together on each active item in its management screen without requiring Edit or prior archiving.
- <a id="plat-011"></a>**PLAT-011** Archive MUST preserve history, hide the item from active lists and show Restore and Delete together on the archived item.
- <a id="plat-012"></a>**PLAT-012** Delete MUST explain which records will be removed and require explicit confirmation verified by the server.

<a id="db"></a>
## DB — Database · [storage](modules/storage.py)

### DB — Storage

- <a id="db-001"></a>**DB-001** Agents MUST use the [shared storage layer](modules/storage.py) for persistent data.
- <a id="db-002"></a>**DB-002** Agents MUST use one configured database per environment and keep each app's records separate.
- <a id="db-003"></a>**DB-003** Agents MUST limit every read and write to the authorized account and operation.
- <a id="db-004"></a>**DB-004** Agents MUST use transactions and database constraints to protect concurrent writes and retries.
- <a id="db-005"></a>**DB-005** Agents MUST keep shared state in persistent storage across workers, restarts and deployments.

### DB — External access

- <a id="db-006"></a>**DB-006** Agents MUST limit access to Neon and all other external databases, including staging and production, to metadata inspection and authorized read queries.
- <a id="db-007"></a>**DB-007** Agents MUST use only a dedicated database-enforced read-only connection supplied through `AGENT_DATABASE_URL`.
- <a id="db-008"></a>**DB-008** If the reader is missing or its permissions are uncertain, agents MUST stop database work, report the gap and continue offline.
- <a id="db-009"></a>**DB-009** Agents MUST NOT use owner sessions, application credentials, management keys or administrative tools for agent access.
- <a id="db-010"></a>**DB-010** Agents MUST NOT create, change or delete external projects, branches, databases, schemas, roles, settings or records.
- <a id="db-011"></a>**DB-011** Agents MUST NOT trigger external writes indirectly through scripts, tests, APIs, deployments or other agents.
- <a id="db-012"></a>**DB-012** External database changes MUST remain under the owner's exclusive control.
- <a id="db-013"></a>**DB-013** Agents MUST keep the application's customer-facing read and write permissions separate from agent access.
- <a id="db-014"></a>**DB-014** Agents MUST NOT treat routine deployment approval as authorization for external database changes.

### DB — Environment boundaries

- <a id="db-016"></a>**DB-016** Agents MUST use `REQUIRE_EXISTING_DATABASE=1` and `INITIALIZE_DATABASE=0` for existing databases.
- <a id="db-017"></a>**DB-017** Agents MUST NOT substitute an empty database when the intended database is unavailable.
- <a id="db-018"></a>**DB-018** Agents MUST NOT treat a successful health check as proof that accounts or records are available.
- <a id="db-019"></a>**DB-019** Localhost MUST use a writable local PostgreSQL database restored from a verified Neon backup.
- <a id="db-021"></a>**DB-021** Agents MUST reuse the working database across restarts and preserve local edits during nightly refreshes.
- <a id="db-022"></a>**DB-022** Agents MUST keep localhost database traffic on loopback even when Google sign-in uses a hosted identity provider.
- <a id="db-023"></a>**DB-023** Agents MUST NOT use SQLite, a blank database, demo data or the read-only snapshot as the localhost application database.
- <a id="db-028"></a>**DB-028** Agents MUST keep the scheduled read-only Neon export separate from the local application connection.

<a id="db-p1"></a>
### DB-P1 — Verify storage before startup or deployment

Use step 4 in every environment. Include the other steps for localhost.

1. <a id="db-020"></a>**DB-020** On first local setup, agents MUST restore the verified local `happirabbit_snapshot` into a separate working database named `happirabbit_local`.
2. <a id="db-024"></a>**DB-024** On each Windows app restart, agents MUST load the encrypted local credential using the [local connection steps](docs/authentication.md#google-setup-and-local-profile-checks).
3. <a id="db-025"></a>**DB-025** Before startup, agents MUST verify that the effective `DATABASE_URL` targets loopback PostgreSQL and `happirabbit_local`.
4. <a id="db-015"></a>**DB-015** Agents MUST verify storage, schema and existing records with read-only checks before startup or deployment, allowing only pending new tables under [DB-043](#db-043).
5. <a id="db-027"></a>**DB-027** If the local working copy is missing or invalid, agents MUST stop startup and report the missing restore or configuration without falling back.
6. <a id="db-026"></a>**DB-026** Before reporting localhost ready, agents MUST confirm the running app uses `happirabbit_local` and recognizes the expected profile and records.

**Stop and report** — A failed preflight stops startup or deployment. A failed post-start check blocks readiness. [DB-008](#db-008) governs external access.

### DB — Nightly local snapshot

- <a id="db-029"></a>**DB-029** Windows Task Scheduler MUST run `Happi Rabbit - Nightly Neon Snapshot` daily at 2 AM local time on the configured PC.
- <a id="db-030"></a>**DB-030** The schedule MUST allow missed runs to start when the PC is available and the task owner is signed in.
- <a id="db-038"></a>**DB-038** Agents MUST reuse the existing task for requested refreshes instead of adding another schedule.
- <a id="db-031"></a>**DB-031** Agents MUST use `AGENT_DATABASE_URL` to read the production `happiRabbit` database's `happi` schema only.
- <a id="db-032"></a>**DB-032** Agents MUST refresh only the separate local PostgreSQL database `happirabbit_snapshot`.
- <a id="db-033"></a>**DB-033** Agents MUST treat the snapshot as read-only and keep localhost edits in a separate working database.
- <a id="db-034"></a>**DB-034** Agents MUST NOT overwrite working data, send local changes to Neon or use the snapshot as a full disaster recovery backup.
- <a id="db-035"></a>**DB-035** Agents MUST verify table counts against the same source snapshot and rebuild ID sequences locally before replacing the previous copy.
- <a id="db-036"></a>**DB-036** If validation fails, agents MUST stop replacement, keep the previous verified copy and report the failed step.
- <a id="db-037"></a>**DB-037** Agents MUST check the task result and timestamp in `%LOCALAPPDATA%\HappiRabbit\snapshot-status.txt` before reporting freshness.

### DB — Migration and recovery

- <a id="db-039"></a>**DB-039** Agents MUST verify ownership, a readable backup and rollback when reviewing an owner-managed migration.
- <a id="db-040"></a>**DB-040** Agents MUST rehearse migrations only on disposable local copies.
- <a id="db-041"></a>**DB-041** Agents MUST limit customer data copies to the authorized snapshot and local restore workflow without changing live records.
- <a id="db-042"></a>**DB-042** Agents MUST verify existing user data and active timers after deployment.
- <a id="db-043"></a>**DB-043** On a verified existing database, the local setup or owner-authorized deployment migration MUST automatically create each missing new application table from its versioned definition using `CREATE TABLE IF NOT EXISTS`.
- <a id="db-044"></a>**DB-044** The migration MUST preserve existing tables, records and `NULL` values and stop if a previously installed table is missing or incompatible.
- <a id="db-045"></a>**DB-045** Agents MUST verify the resulting schema before startup and follow [DB-006 through DB-014](#db-006) for external databases.

<a id="auth"></a>
## AUTH — Login and accounts · [authentication](auth.py)

### AUTH — Shared accounts

- <a id="auth-001"></a>**AUTH-001** The app MUST use the same login, registration, verification, recovery and sign-out behavior on localhost, staging and production.
- <a id="auth-002"></a>**AUTH-002** The app MUST use the [shared authentication flow](docs/authentication.md) for every app.
- <a id="auth-003"></a>**AUTH-003** Switching apps MUST NOT require another login.
- <a id="auth-004"></a>**AUTH-004** Signing out MUST end access to every app in that session.
- <a id="auth-005"></a>**AUTH-005** The app MUST show Google and email options on both sign-in and registration pages.
- <a id="auth-011"></a>**AUTH-011** The app MUST show returning users only the policy review they still owe.
- <a id="auth-013"></a>**AUTH-013** The app MUST NOT link, merge or grant access by email alone.
- <a id="auth-015"></a>**AUTH-015** Agents MUST keep standalone app accounts separate until the owner completes a verified migration.

### AUTH — Configuration

- <a id="auth-016"></a>**AUTH-016** Agents MUST match `BASE_URL`, trusted origins and Google callbacks to the intended environment.
- <a id="auth-017"></a>**AUTH-017** Agents MUST check `NEON_AUTH_LINKING` and `NEON_AUTH_BASE_URL` without exposing credentials.
- <a id="auth-018"></a>**AUTH-018** Agents MUST keep `SECRET_KEY` and `JWT_SECRET_KEY` stable across workers and unique to each environment.
- <a id="auth-019"></a>**AUTH-019** Agents MUST use the same loopback origin throughout login and allow insecure cookies only on HTTP loopback.
- <a id="auth-020"></a>**AUTH-020** Agents MUST rebuild a missing or stale Google bundle with `npm ci` followed by `npm run build:neon-auth`.
- <a id="auth-027"></a>**AUTH-027** Valid returning sessions MUST open the timer without another provider prompt or background keepalive.
- <a id="auth-028"></a>**AUTH-028** Concurrent renewals MUST preserve the same account and server expiry while rejecting stale credentials, revoked sessions and unauthorized admin access.

<a id="auth-p1"></a>
### AUTH-P1 — Resolve a Google identity

After step 2, use steps 3–4 for linked users or steps 5–6 for new users. Step 7 covers unexpected setup prompts.

1. <a id="auth-006"></a>**AUTH-006** The app MUST check the verified Google identity through the shared sign-in route after either Google entry point.
2. <a id="auth-009"></a>**AUTH-009** The app MUST NOT create an account on a failed identity check, provider outage or unlinked email match.
3. <a id="auth-012"></a>**AUTH-012** The app MUST verify the Google issuer and subject before granting access to an existing profile.
4. <a id="auth-007"></a>**AUTH-007** The app MUST send linked returning users to their existing profile without asking them to create a password or register again.
5. <a id="auth-008"></a>**AUTH-008** The app MUST NOT show Google account setup unless the sign-in route returns HTTP 403 with `google_signup_available`.
6. <a id="auth-010"></a>**AUTH-010** The app MUST require password setup, age confirmation and policy acceptance before creating a new Google profile.
7. <a id="auth-014"></a>**AUTH-014** If an existing user sees registration, agents MUST check the entry route, [database target](#db), auth endpoint and identity link before suggesting any account action.

**Stop and report** — A failed identity check or provider error stops account creation. If a returning user sees setup unexpectedly, stop account advice until [AUTH-014](#auth-014) is complete. Report the failing stage without exposing identity data.

<a id="auth-p2"></a>
### AUTH-P2 — Verify login by task

Select the checks for the current task before starting. Development scope is defined by [TEST-001](#test-001).

1. <a id="auth-024"></a>**AUTH-024** For deployed authentication changes and final releases, agents MUST verify affected flows in a fresh browser with disposable accounts.
2. <a id="auth-021"></a>**AUTH-021** Agents MUST verify login, registration, recovery and both Google handoffs before reporting the preview ready.
3. <a id="auth-022"></a>**AUTH-022** After changes to either Google flow, agents MUST verify new and returning users through both Google entry points.
4. <a id="auth-025"></a>**AUTH-025** At final release, agents MUST verify every registration entry, email delivery, reset link, Google callback, returning login and policy confirmation.
5. <a id="auth-026"></a>**AUTH-026** Agents MUST verify a saved goal survives sign-out and sign-in and that private pages reject signed-out access.
6. <a id="auth-029"></a>**AUTH-029** Agents MUST use the same authorized disposable account from registration through verification, login, saved progress, recovery and deletion, resuming at the last verified step after interruptions.
7. <a id="auth-030"></a>**AUTH-030** Agents MUST verify that used links fail, reset revokes old credentials and sessions, and the new password restores access to the same records.
8. <a id="auth-031"></a>**AUTH-031** Agents MUST test deletion last, only on the authorized disposable account, checking wrong-password rejection, sign-out, removal of owned data, receipt retention and isolation of other accounts.
9. <a id="auth-023"></a>**AUTH-023** Agents MUST report the local URL and distinguish simulations, provider redirects, verified callbacks and authenticated sessions.

**Stop and report** — If a required check fails or cannot run, stop the readiness claim and report the unverified flow under [TEST-005](#test-005).

<a id="ui"></a>
## UI — Navigation and forms · [shared layout](templates/base.html)

- <a id="ui-001"></a>**UI-001** The sidebar MUST show every app available to the signed-in user on the left at every screen size.
- <a id="ui-002"></a>**UI-002** The interface MUST open each app in one tap without a menu or intermediate chooser.
- <a id="ui-003"></a>**UI-003** The interface MUST give each form one purpose, one main heading and one primary action.
- <a id="ui-004"></a>**UI-004** The interface MUST put instructions and required disclosures beside the controls they explain.
- <a id="ui-005"></a>**UI-005** The interface MUST give age confirmation and policy agreement separate checkbox rows with visible spacing.
- <a id="ui-006"></a>**UI-006** The interface MUST link the Terms and Privacy Policy within the agreement and place the arbitration notice and opt-out link directly below it.
- <a id="ui-007"></a>**UI-007** The interface MUST keep analytics details in the Privacy Policy and preserve required notices.
- <a id="ui-008"></a>**UI-008** Agents MUST reuse shared components and remove redundant wording.
- <a id="ui-009"></a>**UI-009** Agents MUST trace every screen that uses a shared component before changing it.
- <a id="ui-010"></a>**UI-010** The interface MUST preserve keyboard access, visible focus, readable errors and mobile layouts.
- <a id="ui-011"></a>**UI-011** For UI edits, agents MUST run `python -B -m unittest discover -s tests -p test_platform.py -k interface` and inspect desktop and mobile layouts.
- <a id="ui-012"></a>**UI-012** Agents MUST submit rendered forms with their actual session, fields and selected action.
- <a id="ui-013"></a>**UI-013** Agents MUST preserve tests for missing and invalid security tokens.
- <a id="ui-014"></a>**UI-014** Each screen MUST have one primary purpose and follow the established pattern for equivalent screens.
- <a id="ui-015"></a>**UI-015** Tracking dashboards MUST show each active item once for quick logging without repeating totals, entry lists or setup forms.
- <a id="ui-016"></a>**UI-016** Tracking apps MUST keep item setup in management, entry history in Journal and comparisons in Progress or its equivalent.
- <a id="ui-017"></a>**UI-017** Agents MUST obtain explicit user approval before changing the purpose of a screen or adding another workflow to it.
- <a id="ui-018"></a>**UI-018** Tracking dashboards MUST reuse the RabbitFood tile layout and preserve each app's tap behavior unless the user explicitly requests a change.
- <a id="ui-019"></a>**UI-019** Tapping a Gym Rabbit tile MUST open the entry form and MUST NOT log or repeat a workout before the user selects Save workout.
- <a id="ui-020"></a>**UI-020** Agents MUST use unambiguous wording in replies and interfaces, with clear labels and units that distinguish counts, clock times and elapsed time.

<a id="mail"></a>
## MAIL — Email delivery

- <a id="mail-001"></a>**MAIL-001** Agents MUST check `ENABLE_EMAIL`, `EMAIL_FROM` and `BREVO_API_KEY` without printing secrets.
- <a id="mail-002"></a>**MAIL-002** Agents MUST use the shared email integration for verification, password recovery and reminder delivery.
- <a id="mail-003"></a>**MAIL-003** Agents MUST check the sender, provider access and actual error before requesting an IP change.
- <a id="mail-004"></a>**MAIL-004** Agents MUST restrict test email to approved recipients.
- <a id="mail-005"></a>**MAIL-005** Agents MUST prevent preview workers and retries from sending duplicate customer reminders.

<a id="admin"></a>
## ADMIN — Administration

- <a id="admin-001"></a>**ADMIN-001** The app MUST offer the User or Administrator choice only to the designated verified account with an active grant.
- <a id="admin-002"></a>**ADMIN-002** The app MUST check authorization on every administrator request.

<a id="diag"></a>
## DIAG — Diagnostics and incident recovery

- <a id="diag-001"></a>**DIAG-001** Agents MUST trace failures by support ID, time, route, revision and failure location.
- <a id="diag-002"></a>**DIAG-002** Agents MUST log only approved interaction metadata within the disclosed retention period.
- <a id="diag-003"></a>**DIAG-003** Agents MUST exclude secrets, cookies, tokens, query strings, form contents and private records from diagnostics.
- <a id="diag-004"></a>**DIAG-004** Agents MUST test access denial and redaction when diagnostics change.
- <a id="diag-005"></a>**DIAG-005** Before troubleshooting, building or deploying, agents MUST consult [project incidents](docs/error-solutions.md) and `~/.codex/app-error-solutions.md` when present.
- <a id="diag-006"></a>**DIAG-006** Agents MUST reproduce each production bug with a failing regression test and ship the passing test with the fix.
- <a id="diag-007"></a>**DIAG-007** Agents MUST record the date, revision, symptom, impact, first failure, cause, fix, verification and prevention in the project incident log.
- <a id="diag-008"></a>**DIAG-008** Agents MUST keep unresolved incidents open and share only verified, sanitized lessons.

<a id="time"></a>
## TIME — Time Tracker · [module](modules/timer/)

- <a id="time-001"></a>**TIME-001** Time Tracker MUST keep stopwatch, countdown, activities and time logs inside Time Tracker.
- <a id="time-002"></a>**TIME-002** Time Tracker MUST preserve the active timer when the user switches apps or reloads.
- <a id="time-003"></a>**TIME-003** Agents MUST verify elapsed time and the Journal after stopping a timer.
- <a id="time-004"></a>**TIME-004** Agents MUST check the full icon picker for duplicate meanings before changing choices.
- <a id="time-005"></a>**TIME-005** Agents MUST report overlaps and get approval before hiding or replacing icons or saved selections.

<a id="week"></a>
## WEEK — Weekly Rabbit · [module](modules/weekly/)

- <a id="week-001"></a>**WEEK-001** Weekly Rabbit MUST use Monday through Sunday for weekly goals.
- <a id="week-002"></a>**WEEK-002** Weekly Rabbit MUST keep goal creation, scheduling, progress and accomplishments inside Weekly Rabbit.
- <a id="week-003"></a>**WEEK-003** Weekly Rabbit MUST credit early entries to the selected day and retain the actual entry date.
- <a id="week-004"></a>**WEEK-004** Weekly Rabbit MUST add only the amount entered and show the saved amount and updated progress.
- <a id="week-005"></a>**WEEK-005** Weekly Rabbit MUST undo only the selected entry and recalculate completion.

<a id="dot"></a>
## DOT — RabbitDot · [module](modules/dots/)

- <a id="dot-001"></a>**DOT-001** RabbitDot MUST record one occurrence per intentional tap and ignore duplicate submissions.
- <a id="dot-002"></a>**DOT-002** RabbitDot MUST undo only the selected occurrence.
- <a id="dot-003"></a>**DOT-003** RabbitDot MUST keep dot history and patterns consistent with saved occurrences.

<a id="rem"></a>
## REM — Rabbit Reminder · [module](modules/reminders/)

- <a id="rem-001"></a>**REM-001** Rabbit Reminder MUST keep scheduling, snoozing, completion and reminder history inside Rabbit Reminder.
- <a id="rem-002"></a>**REM-002** Rabbit Reminder MUST respect the user's time zone when calculating delivery times.
- <a id="rem-003"></a>**REM-003** Agents MUST verify scheduled delivery separately from saving the reminder.
- <a id="rem-004"></a>**REM-004** Rabbit Reminder MUST keep completed, skipped and missed outcomes consistent with history.
- <a id="rem-005"></a>**REM-005** Reminder delivery MUST wait for the next deadline or schedule change and recover pending work after restart.

<a id="env"></a>
## ENV — Environment and portability · [configuration](config.py)

- <a id="env-001"></a>**ENV-001** When moving hosts, agents MUST change environment settings and preserve application logic.
- <a id="env-002"></a>**ENV-002** Agents MUST keep machine paths, credentials and provider identifiers out of source code.
- <a id="env-003"></a>**ENV-003** Agents MUST verify effective process settings because they can override `.env`.
- <a id="env-004"></a>**ENV-004** Agents MUST report missing configuration instead of silently disabling a feature.
- <a id="env-005"></a>**ENV-005** Agents MUST follow [external services](docs/external-services.md) for provider changes, identity mapping, cutover and rollback.

<a id="local"></a>
## LOCAL — Localhost · [setup](README.md)

- <a id="local-001"></a>**LOCAL-001** For each preview, agents MUST follow [DB-P1](#db-p1) and [AUTH-P2](#auth-p2).
- <a id="local-002"></a>**LOCAL-002** Agents MUST start the normal app with `python -B app.py` from the repository root.
- <a id="local-003"></a>**LOCAL-003** Agents MUST NOT launch a user preview through test fixtures or mocks.
- <a id="local-004"></a>**LOCAL-004** Agents MUST check the existing process before restarting the configured port.

<a id="host"></a>
## HOST — Hosted server · [Dockerfile](Dockerfile)

- <a id="host-001"></a>**HOST-001** Agents MUST use the existing Gunicorn entry point `app:app`, mail probe, port binding and [health check](railway.toml).
- <a id="host-002"></a>**HOST-002** Agents MUST use HTTPS and secure cookies on the actual public domain.
- <a id="host-003"></a>**HOST-003** Agents MUST verify the running revision, generated links and callbacks on the intended host.

<a id="dev"></a>
## DEV — Implementation

- <a id="dev-001"></a>**DEV-001** Agents MUST work on a feature branch with isolated data and start production fixes from current main.
- <a id="dev-002"></a>**DEV-002** Agents MUST inspect the designated reference before editing and preserve its working workflows.
- <a id="dev-003"></a>**DEV-003** Agents MUST record scope and evidence in [reference comparison](REFERENCE-COMPARISON.md) and [approved differences](APPROVED-DIFFERENCES.md).
- <a id="dev-004"></a>**DEV-004** Agents MUST keep changes dependent on an unavailable reference pending.
- <a id="dev-005"></a>**DEV-005** Agents MUST compare shared code and behavior for unapproved differences and stale evidence before release.
- <a id="dev-006"></a>**DEV-006** Agents MUST keep browser source in `frontend/`, templates in `templates/`, assets in `static/`, tests in `tests/` and documentation in `docs/`.
- <a id="dev-007"></a>**DEV-007** Agents MUST track source, manifests and lockfiles without committing generated bundles, secrets, caches, backups or local databases.
- <a id="dev-008"></a>**DEV-008** Before adding infrastructure, agents MUST measure current performance and operating costs, document the bottleneck and compare the expected monthly cost of each option.
- <a id="dev-009"></a>**DEV-009** Before implementation and during verification, agents MUST evaluate every change for security, simplicity, performance, operating cost, scalability, data integrity, maintainability, user experience and reliability, including recovery from failure.
- <a id="dev-010"></a>**DEV-010** Agents MUST choose the simplest design that meets the requirements without weakening security controls or risking customer data.
- <a id="dev-011"></a>**DEV-011** For recurring work, agents MUST estimate database calls, compute time and cost at idle and under expected load, check service limits and justify any polling interval against timing requirements.
- <a id="dev-012"></a>**DEV-012** Agents MUST verify idle behavior and eliminate unnecessary background work, including database queries that prevent idle services from sleeping.
- <a id="dev-013"></a>**DEV-013** The existing release suite MUST automatically check zero unnecessary idle queries and explicit per-active-user request, query and result-size budgets for changed workflows.
- <a id="dev-014"></a>**DEV-014** Agents MUST bound repeated reads, pause unnecessary refreshes and batch routine analytics while preserving immediate error reporting and per-request authorization.
- <a id="dev-015"></a>**DEV-015** Agents MUST verify index use with representative query plans and bound historical calculations without discarding records.
- <a id="dev-016"></a>**DEV-016** Agents MUST coordinate work across instances through durable claims and test concurrent execution, retries and recovery for duplicate effects.
- <a id="dev-017"></a>**DEV-017** Agents MUST report measured load, resource budgets and unverified operating limits before claiming capacity.

<a id="test"></a>
## TEST — Verification

- <a id="test-001"></a>**TEST-001** Agents MUST test only affected workflows during development and reuse passing results for the same revision.
- <a id="test-002"></a>**TEST-002** Agents MUST check first-time, returning, empty, error and retry states where affected.
- <a id="test-003"></a>**TEST-003** Agents MUST change expected behavior in tests only for an approved change.
- <a id="test-004"></a>**TEST-004** Agents MUST check for omitted fixes and weakened tests before promotion.
- <a id="test-005"></a>**TEST-005** Agents MUST report incomplete checks separately from deployment success.
- <a id="test-006"></a>**TEST-006** Agents MUST regression-test inactivity, sleep, browser restarts, concurrent tabs, interrupted requests and provider outages for affected workflows.
- <a id="test-007"></a>**TEST-007** Agents MUST reproduce reported failures and keep automated tests for the original trigger, recovery and rejected invalid requests.
- <a id="test-008"></a>**TEST-008** Application storage MUST use PostgreSQL in development, tests, staging and production, with SQLite reserved for portable import and export files.
- <a id="test-009"></a>**TEST-009** Tests MUST start disposable PostgreSQL and stop on setup failure without falling back to another database.
- <a id="test-010"></a>**TEST-010** Agents MUST run affected checks during edits and use the release workflow to select affected tests or one full PostgreSQL suite for shared or uncertain changes.
- <a id="test-011"></a>**TEST-011** The source audit MUST reject duplicate full suites, SQLite application storage in CI and missing resource checks.
- <a id="test-012"></a>**TEST-012** Before adding a dependency or parallel implementation, agents MUST document the existing alternative, why reuse fails and the user's approval in APPROVED-DIFFERENCES.md.
- <a id="test-013"></a>**TEST-013** Agents MUST preserve the shared architecture and enforce measured resource budgets under DEV-008 through DEV-017.

<a id="priv"></a>
## PRIV — Commercial and privacy changes

- <a id="priv-001"></a>**PRIV-001** Agents MUST check new services and assets for cost, rights, availability, failure recovery and support needs.
- <a id="priv-002"></a>**PRIV-002** Agents MUST compare data and service changes with the Terms, Privacy Policy and [privacy checklist](docs/releases.md).
- <a id="priv-003"></a>**PRIV-003** Agents MUST preserve published policies and version material changes with matching acceptance checks.
- <a id="priv-004"></a>**PRIV-004** Agents MUST verify operator, jurisdiction, domain, retention and request handling before publishing revised policies.
- <a id="priv-005"></a>**PRIV-005** Agents MUST keep personal addresses and credentials out of public policy settings.
- <a id="priv-006"></a>**PRIV-006** Agents MUST record inbox verification and legal review as advisory follow-ups without adding deployment gates.
- <a id="priv-007"></a>**PRIV-007** Agents MUST obtain approval for pricing, billing, tax, renewal, cancellation and refund terms before enabling payments.

<a id="rel"></a>
## REL — Deployment and release · [release guide](docs/releases.md)

- <a id="rel-001"></a>**REL-001** Agents MUST NOT treat local edits as permission to push or deploy.
- <a id="rel-002"></a>**REL-002** Agents MUST check automatic deployment targets before pushing only the requested branch.
- <a id="rel-003"></a>**REL-003** Agents MUST use staging for a routine Railway request unless the user has specified production for this work.
- <a id="rel-004"></a>**REL-004** Before promoting to production, agents MUST verify security, tests, rollback and [database checks](#db).
- <a id="rel-005"></a>**REL-005** Agents MUST run `python scripts/production_audit.py` on the committed candidate after staging serves it.
- <a id="rel-006"></a>**REL-006** Agents MUST promote production through the protected GitHub pull request after required checks pass.
- <a id="rel-007"></a>**REL-007** Agents MUST NOT push directly to main or upload production through the Railway CLI.
- <a id="rel-008"></a>**REL-008** For authentication changes and final releases, agents MUST follow [AUTH-P2](#auth-p2).
- <a id="rel-009"></a>**REL-009** Agents MUST start a final release only on an explicit “final release” command for the current work.
- <a id="rel-010"></a>**REL-010** A final release MUST include reference review, all checks selected under TEST-010, production deployment and live workflow verification.
- <a id="rel-011"></a>**REL-011** Agents MUST record an independent review against each non-cosmetic final candidate and repeat it if the candidate changes.
- <a id="rel-012"></a>**REL-012** Agents MUST NOT bypass required checks.
- <a id="rel-013"></a>**REL-013** After deployment, agents MUST verify the target environment, revision, affected workflows and [data integrity](#db).
- <a id="rel-014"></a>**REL-014** If a required check fails, agents MUST stop the dependent action and report the exact blocker and next corrective action.

<a id="appendix-a"></a>
## Appendix-A — Rule ID index

The last column maps each ID in ascending order to its original line in the pre-edit file identified in [Appendix C](#appendix-c). The two opening principles are included.

| Area | System | Rule IDs | Original lines in ID order |
| --- | --- | --- | --- |
| [WORK](#work) | Working rules | WORK-001–WORK-019 | Revision 16 |
| [PLAT](#plat) | Platform | PLAT-001–PLAT-009 | 29, 31, 33, 35, 37, 39, 41, 42, 43 |
| [PLAT](#plat) | Item management | PLAT-010 through PLAT-012 | Added in revision 3 |
| [DB](#db) | Database | DB-001–DB-042 | 51, 52, 53, 54, 55, 59, 60, 61, 62, 63, 64, 65, 66, 67, 71, 72, 73, 74, 78, 79, 80, 81, 82, 83, 84, 85, 86, 87, 91, 92, 93, 94, 95, 96, 97, 98, 99, 100, 104, 105, 106, 107 |
| [DB](#db) | New tables | DB-043 through DB-045 | Added in revision 2 |
| [AUTH](#auth) | Login and accounts | AUTH-001–AUTH-026 | 111, 112, 113, 114, 115, 116, 117, 118, 119, 120, 121, 122, 123, 124, 125, 129, 130, 131, 132, 133, 137, 138, 139, 140, 141, 142 |
| [AUTH] | Session continuity | AUTH-027 through AUTH-028 | Revision 10 |
| [AUTH](#auth) | Disposable account lifecycle | AUTH-029 through AUTH-031 | Revision 13 |
| [UI](#ui) | Navigation and forms | UI-001–UI-013 | 146, 147, 148, 149, 150, 151, 152, 153, 154, 155, 156, 157, 158 |
| [UI](#ui) | Screen responsibilities | UI-014 through UI-017 | Added in revision 4 |
| [UI](#ui) | Dashboard tiles | UI-018 through UI-019 | Added in revision 5 |
| [UI](#ui) | Unambiguous wording | UI-020 | Revision 17 |
| [MAIL](#mail) | Email delivery | MAIL-001–MAIL-005 | 162, 163, 165, 167, 169 |
| [ADMIN](#admin) | Administration | ADMIN-001–ADMIN-002 | 174, 175 |
| [DIAG](#diag) | Diagnostics and incident recovery | DIAG-001–DIAG-008 | 179, 181, 183, 185, 187, 188, 189, 190 |
| [TIME](#time) | Time Tracker | TIME-001–TIME-005 | 200, 202, 204, 206, 208 |
| [WEEK](#week) | Weekly Rabbit | WEEK-001–WEEK-005 | 216, 218, 220, 222, 224 |
| [DOT](#dot) | RabbitDot | DOT-001–DOT-003 | 232, 234, 236 |
| [REM](#rem) | Rabbit Reminder | REM-001–REM-004 | 244, 246, 248, 250 |
| [REM](#rem) | Delivery scheduling | REM-005 | Revision 8 |
| [ENV](#env) | Environment and portability | ENV-001–ENV-005 | 257, 258, 259, 260, 261 |
| [LOCAL](#local) | Localhost | LOCAL-001–LOCAL-004 | 265, 266, 267, 268 |
| [HOST](#host) | Hosted server | HOST-001–HOST-003 | 272, 273, 274 |
| [DEV](#dev) | Implementation | DEV-001–DEV-008 | 280, 282, 284, 286, 288, 290, 292, 294 |
| [DEV](#dev) | Engineering review and resource use | DEV-009 through DEV-017 | Revisions 7 through 9 |
| [TEST](#test) | Verification | TEST-001–TEST-005 | 298, 299, 300, 301, 302 |
| [TEST] | Session continuity | TEST-006 through TEST-007 | Revision 10 |
| [TEST](#test) | Engineering safeguards | TEST-008 through TEST-013 | Revision 11 |
| [PRIV](#priv) | Commercial and privacy changes | PRIV-001–PRIV-007 | 308, 310, 312, 314, 316, 318, 320 |
| [REL](#rel) | Deployment and release | REL-001–REL-014 | 325, 327, 329, 331, 333, 335, 337, 339, 340, 341, 342, 343, 344, 345 |

<a id="appendix-b"></a>
## Appendix-B — Procedure index

| Procedure | When to use it | Stop before |
| --- | --- | --- |
| [DB-P1](#db-p1) | Startup or deployment, with local-only steps for localhost | Launch, promotion or readiness when storage checks fail |
| [AUTH-P1](#auth-p1) | Either Google entry point | Granting access or creating a profile without the required identity result |
| [AUTH-P2](#auth-p2) | Preview, authentication changes or final release | Claiming readiness with missing evidence |

<a id="appendix-c"></a>
## Appendix-C — Changelog

| Date | Revision | Change |
| --- | --- | --- |
| 2026-12-15 | 1 | Indexed 179 rules by system, named three procedures and made existing stop conditions explicit. |
| 2026-12-15 | 2 | Require automatic creation of missing new tables during authorized migrations and preserve external access restrictions. |
| 2026-12-15 | 3 | Require Archive and Delete across all apps. |
| 2026-12-15 | 4 | Separate logging, setup, history and progress. |
| 2026-12-15 | 5 | Share RabbitFood tile styling and require explicit Gym Rabbit saves. |
| 2026-12-15 | 6 | Clarify PLAT-010 through PLAT-012 for visible actions and server confirmation. |
| 2026-12-18 | 7 | Require all nine engineering checks and assess recurring costs and idle resource use. |
| 2026-12-18 | 8 | Add resource regression checks and deadline-based reminder delivery. |
| 2026-12-18 | 9 | Require measured costs, indexed history, concurrent claims and performance budgets. |
| 2026-12-18 | 10 | Cover idle return, concurrent renewal and recovery after interruptions. |
| 2026-12-18 | 11 | Enforce PostgreSQL isolation, a single release suite and reuse checks. |
| 2026-12-18 | 12 | Report every code change and its verification to the user. |
| 2026-12-18 | 13 | Reuse one authorized account throughout each lifecycle test. |
| 2026-12-18 | 14 | Explain results in plain language. |
| 2026-12-18 | 15 | Select release checks from the complete change. |
| 2026-12-19 | 16 | Require advance scope statements and review of staged changes. |
| 2026-12-19 | 17 | Require clear wording and distinguish counts from times. |

Pre-edit AGENTS.md SHA-256: `48FC0068830828AC1BD3934B5FC17CCC640531FF756E65B8F17AFEF155E81957`.
