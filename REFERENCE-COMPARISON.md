# Modular Happi Rabbit

2026-12-14. Reviewed shared auth version checks, registration, Google setup, policy templates, diagnostic cleanup and reminder delivery. Keep the existing acceptance workflow and policy links.

December 14, 2026. Supersedes the prior distributed sign-in approach. The revisions below identify the original references. Nested worktrees were deleted during cleanup. Do not deploy or publish them inside this build.

- timer-tracker at 1c993b68eb1c1171d420a5148ea8376fd8d5ed94
- weeklyRabbit at a62c3e5912328a91ec9e40e230ac234dc39c5a74
- RabbitDot at 2d8c581023187b675582a2ef21fb843e94685817
- rabbitReminder at 82bf39af194d82b94b33eb7ee7e3898935d62c65

## Before editing

- Reuse Timer Tracker's Flask app, SQLAlchemy user model, Google and password registration, session checks, throttling, policy acceptance, CSRF, recovery, account settings, timers, journal and reports. Use its working tree throttling changes. Exclude the experimental family redirect layer.
- Weekly Rabbit supplies app.py goal workflows, manage.py, templates, schedule script, reports and backup. RabbitDot and Rabbit Reminder supply their respective routes, manage logic, templates, reports, backups and reminder worker.
- One SQLAlchemy engine and one users table replace host-to-host trust, four identity stores and four connection settings. Distinguish weekly logs, dot events and reminder events. Use separate module paths, one family menu, and app-specific tabs.
- New admin workflows need protected activity records, named interaction events, time estimates, diagnostic references and search. Use verified account access only. Preserve signed-out privacy and avoid collecting record contents.
- Check login, profile, navigation, local storage, all module entry points, admin access, diagnostics, time aggregation and deletion. Production, provider callbacks, backups of hosted data and migration are outside this local change.

2026-12-14. User requested weekly tile fit, neutral loading text with the moving clock retained, and distinct playful app images with brief instructions. Reviewed templates/base.html, home.html, module dashboards and weekly.css. Preserve logging, saved icons, routes and clock animation.

2026-12-14. User approved a wooden doorway sign-in, original expressive rabbit, maze and turtle artwork and slogan. Compared Timer Tracker account.html and local account.html, base navigation and style.css. Limit changes to sign-in presentation. Retain form actions, disclosures, Google and recovery.

2026-12-14. Full GitHub publication requested. Keep the designated email in private ADMIN_EMAIL settings so it stays out of Git. Preserve the verified identity and grant checks.

### Returning-user review and direct navigation
Production 6f67c73 renders the shared tracking paragraph, large mascot and duplicate links. Owner requested a compact branded review card, inline policy links, age check, agreement and sign out, plus the direct sidebar from 763d0bb. Preserve the U.S. dispute notice and both required fields. No changes to policy versions, account ownership, registration logic or storage. Reuse the existing protected workflow, audit, baseline marker and health revision from 763d0bb because main lacks the required production check. Test the rendered interface, form rejection, acceptance, logout, direct navigation and persistence. Keep commercial policy and storage changes on the original branch.

### Automated production checks
Owner requested replacing the eight manual report links in 775ef8f with the five Happi Rabbit safeguards. Preserve protected GitHub checks, staging verification and deployment through main. No runtime, database or policy changes in this workflow adjustment.

### Invalid form token on RabbitDot
The owner requested a fix for rejected submissions on /dots/. Compare production 63333cc with 1049750. Restore the shared csrf_token field, matching standalone forms and weekly handler, including the correct weekly endpoint needed to render the create form. Preserve the global CSRF check, account isolation and event deduplication. Test submitted HTML fields, rejection and persisted journal counts.

### 2026-12-15 Rabbit family interactions (cd3763e)
User requested all five recommendations. Reuse the Weekly Goals dialog on the empty dashboard, RabbitDot notice pattern and Weekly Journal owner-scoped Undo in modules/weekly/routes.py and templates/weekly. Show the recorded amount. Update Timer prompt in templates/index.html and static/js/app.js and use Journal for record views in navigation and headings. Keep routes, storage, authentication and deployment unchanged. Check rendered forms, totals and navigation locally.

### Google account setup and localhost
The user requested a single Google setup form and returning access to existing profiles. At cd3763e the signup callback in frontend/google-signin.js revealed templates/neon_signup_preview.html before checking for a linked account. Reuse the verified signin route in auth.py, show setup only for google_signup_available, and group the existing disclosures with the two required checks. Preserve server validation, identity matching, profile, navigation and deployment. Use the approved local PostgreSQL snapshot workflow. Check both callback outcomes, rendered controls, responsive layout and local storage.

### RabbitFood - local implementation, 2026-12-15
User requested a reusable food dashboard with optional nutrition and price, one-tap logging, Undo, editing, weekly Journal and Patterns. Reference cd3763e plus current local work. Reuse modules/dots/routes.py logging and time helpers, templates/base.html, _family.html, dots.css, shared auth, storage lock, CSRF and diagnostics. Add a separate food catalog and per-entry snapshots for historical accuracy. Keep account ownership and deletion, add the food category to disclosures, and check interface, history, retries and isolation. Apply the additive schema only to local working storage. No provider or deployment change.

### RabbitFood fluids, 2026-12-15
User requested optional liquid intake in liters. Extend the existing per-serving fields, snapshots and totals with nullable integer milliliters. Preserve blank values, historical entries, ownership, navigation and authentication. Verify logging, quantity, editing, Undo, summaries and mobile layout.

2026-12-15 RabbitFood Journal. User requested visible daily and weekly nutrient totals. Reuse routes.py daily and weekly sums and the existing metrics cards outside collapsed entries. Test both periods. No storage or login changes.

2026-12-15 Forgetful Rabbit. User approved the proposed dashboard, saved items, archive, search, favorites, recent use and quick actions. Compared cd3763e plus local RabbitFood in app.py, modules/storage.py, modules/schema.py and templates/base.html. Reuse platform login, CSRF, sidebar, deletion and module conventions. Add one owner-scoped table, a dedicated browser asset in the container and corresponding privacy copy. Check sidebar, isolation and item lifecycle locally. No provider or login changes.

2026-12-15 DB-043 through DB-045. User requests automatic creation of missing new tables. Compared cd3763e and local modules/schema.py, pending food and forgetful definitions, Dockerfile, .dockerignore and scripts/production_audit.py. Keep baseline and authentication checks. Use pending SQL definitions as numbered migrations, preserve the uncommitted guides in docs, serialize setup and verify local PostgreSQL. External setup requires owner authorization. No external changes.

2026-12-15 Gym Rabbit. User approved exercise management, individual and bulk weight/reps/sets, duration, distance, repeat, undo, journal and records. Compared local RabbitFood routes, shared entry_time, base navigation, account deletion and numbered SQL setup. Reuse platform authentication, forms, database and sidebar. Add gym-owned records, pages and related copy only. Verify local migration, history, isolation and mobile layout.

2026-12-15 Gym screen separation requested by user. Compared RabbitDot and RabbitFood dashboard cards and Gym templates/routes. Keep one exercise card with log and repeat. Put setup in Exercises, set history in Journal and comparisons in Progress. Test visible controls, route boundaries and unchanged totals.

2026-12-15 User requested the same separation in RabbitFood. Compared local food dashboard, Foods, Journal and patterns with simplified Gym Rabbit. Keep tap, confirmation and Undo on Dashboard. Restrict food creation to Foods and entry editing to Journal. Verify rendered forms, totals and isolation.

2026-12-15 User selected RabbitFood tile styling and approved removing Gym Rabbit repeat. Share the tile CSS and palette from templates/food/home.html and static/css/food.css. Keep food tap-to-log. Gym opens the existing editor and requires Save workout. Verify both dashboards, save, undo and rejection of repeat.

2026-12-15 User requested visible Archive and Delete in every app and motivational Gym reports. Reviewed all seven management views, ownership checks, reminder scheduling, timer locks, weekly history, gym totals and food patterns. Reuse RabbitDot confirmation, preserve archive history, and add only an activity archive association. Compare Journal and Progress with disposable logs. Test role boundaries, confirmation, restore and automatic migration locally.

## 2026-12-18 Resource use
User approved audit items 1-7 against 4770e4f. Replace constant reminder checks with due-time scheduling, reduce timer and admin polling, batch activity, consolidate queries and bound catalog reads. Preserve session and admin authorization, immediate errors, per-user history, reminder claims and retry behavior. Exclude backups. Verify through isolated resource and workflow tests in the existing release suite.
Local verification on 2026-12-18 covered 10 targeted Python tests and 2 browser-script tests. The simulated idle timer stopped after two requests and admin after one in ten minutes. Ten routine clicks used one insert operation. A due reminder sent once through a mock, and the empty schedule waited indefinitely. Checked both food page links visually with 41 disposable entries. Hosted usage and real email delivery remain unverified.

### Resource budgets and concurrent delivery
User approved six scalability requirements for the local candidate. Review against 4770e4f and the current efficiency edits covers timer and analytics request budgets, reminder claim ownership and retries, indexed gym records and release tests. Keep account scoping, deleted exercise snapshots, deadlines and existing integration credentials. No external writes, new services or backup changes.

2026-12-18 revision 9 verification. Seven Python tests and three simulated browser tests passed. With ten minutes of keys every ten seconds, one tab issued 21 timer requests without a running timer, 20 administrator refreshes or 10 routine activity uploads. In a disposable PostgreSQL 18 cluster the prior-record query used gym_best and took 2.732 ms in one EXPLAIN ANALYZE run with 50,000 sets across 20 exercises. Four independent connections and Flask contexts raced for one deadline and recorded one mock send. Earlier weeks now compare only that week against prior records. No provider request, live migration, production load test or cost measurement. These results do not set a concurrent-user capacity.

### 2026-12-18 Direct Google login
User requests a single Google action to reach the timer and independent email/password access to the same account. Reuse auth.py, account.html, the Google callback and signed sessions. Start Google sessions in User mode, keep Switch mode and admin authorization. Keep email admin choice, policy checks, registration, recovery, verified issuer and subject checks. Test callbacks with isolated identities, outage fallback and returning sessions. No database or credential changes.
Direct login verification on 2026-12-18. Rebuilt the Google bundle. Four targeted account tests passed, including simulated Google identity verification, same-account password access before and after reset, rejected unlinked identity and admin checks. An isolated browser test with an unreachable provider kept the sign-in form available after one click. Live callback and customer password untested.

### 2026-12-18 Session continuity
User requested direct timer access on valid browser return, idle renewal fixes and permanent regression checks. Compare auth.py, timer routes, sidebar and admin selection against 4770e4f and the local Google launcher. Preserve five-minute access, 30-day server expiry, revocation, policy checks, CSRF protection, explicit admin selection and Home navigation. Reproduce concurrent renewal with identical cookies and test replay rejection, interruption, sleep and restored tabs.

Session return verification on 2026-12-18. Seven targeted tests passed. With a disposable account and a four-second access lifetime only in the test server, browser navigation to /login returned to /timer with the activity selector visible. Home opened /home. No Railway changes or live idle verification.

### Platform reliability and consent lifecycle
The user approved the seven audit priorities, GitHub workflow notifications and a four-year post-closure consent receipt with identifying, network and device evidence. Reference 6fd0052 includes auth.py, modules/schema.py, the seven modules, tests and .github/workflows/production.yml. Preserve login choices, session checks, user isolation, backup format and one-click navigation. Add isolated PostgreSQL recovery tests, cross-account and failure tests, operational signals, versioned policy and encrypted consent evidence. Keep user content out of receipts. Do not contact real customers, change hosted data, alter the nightly snapshot or deploy as part of this work.

### 2026-12-18 Engineering rules
User requested enforcement of the PostgreSQL-only application and single release suite. The previous fixture, migration test, Docker smoke test and config allowed SQLite. Preserve portable SQLite file transfers, use disposable PostgreSQL for checks, retain resource and approval checks, and reject duplicate full discovery. Check all workflow files for duplicate runs and preserve the existing same-repository, non-draft PR restriction. No hosted changes.

### Sign-in presentation
User approved replacing the maze and door with one rabbit, a dashboard and a concise description. Keep the account.html controls, Google handoff, recovery, legal links and registration intact. Check test_interface_account_copy and both layout widths.

### Consistent sign-in destination
The user reported password sign-in forcing the mode picker. Match the Google session in auth.py for both methods. Open Timer with user privileges after policy checks. Preserve explicit Switch mode and server-side grants in modules/admin/diagnostics.py. Check password fallback, reset, Google and admin denial before selection.

### Staging migration 007
Staging has a legacy consent_receipts table with linked records. User authorized staging backup, migration 007 and grants only. Preserve the old table and select a distinct encrypted table on this layout. Verify both layouts and existing counts. No production changes.

### Pause optional analytics
User requested pausing analytics. Compared 4d57d30 with the deployed tree b918828. Disable routine activity collection on the browser and server by default, keeping error reporting, security actions, existing records and retention. Verify both configurations on disposable data.

### Measured release budgets
User requested baseline versus candidate tests for 1, 10 and 50 users, security parity, PostgreSQL resource budgets and a GitHub report. Compare the PR base with candidate code using the same simulation and isolated database settings. Reuse the protected production-audit job and existing browser clock, fixture and backup tests. Live Google and customer workflows remain separate release checks.

### Concurrent timer ID allocation
The approved multi-user test reproduced IntegrityError at timer start. Use existing PostgreSQL sequence defaults for starts and imports instead of competing MAX(id)+1 reads. Preserve existing timer rows, per-account locks and default IDs already occupied by legacy data. No schema changes.

### Local timer performance
User requested a local fix for the ten-user slowdown. Compare against bebdffb and b918828. Keep the per-account lock, conflict handling, transaction boundaries and response fields. Combine start checks and use the inserted values before commit to avoid a second checkout. Verify timer behavior and the unchanged PostgreSQL budgets locally.

### Change-based GitHub Actions
User requested test selection for general changes. At bebdffb the release job always runs the benchmark and full suite. Keep staging verification, source checks, the mandatory production-audit job, container checks and deployed verification. Select focused tests from the complete base-to-head diff. Shared, unrecognized or structural changes require full coverage. Test scope selection and fail-closed behavior locally.

### Forgetful Rabbit People
User requested People under Add item, searchable by name and remembered details, then local startup. Compare 862b016 saved items, filters and dialogs. Reuse account ownership, receipts, notes, editing and lifecycle actions. Add a one-to-one table through local setup because migration 003 restricts item kinds. Leave existing rows and authentication unchanged. Check search, isolation, retries and deletion on disposable PostgreSQL. No external deployment.

### Forgetful Rabbit faces and Notes
User requested five original rabbit faces for People and removal of AI prompts. Reuse the SVG and radio picker pattern from templates/_activity_icon.html. Keep previous person icons on existing records and show legacy prompts under Notes without rewriting stored data. Verify the picker, save, edit, filtering and archive locally.

## 2026-12-19 · Scope safeguard

WORK-016 through WORK-019 referred to a missing script. The new scope checks use Git staged trees, local hooks and the existing production PR workflow. Exercise enforcement with tests/test_scope.py. No customer workflows change.

## Rabbit Reminder · 2026-12-19

Rabbit Reminder previously used one ordered active list and a seven-day interval. Reuse its owner checks, reminder rows, schedule calculation, backups, scheduler and history. Check weekday completion, time zones, calendar, email pause and existing controls locally.

### Rabbit Reminder icons

Reuse the existing rabbit sprite for matching artwork and the local dialog pattern. Preserve titles, recurrence, ownership and signed backups. Default to the bell rabbit for existing reminders.

## 0.2.2 final review

The user approved the following changes to the main branch workflows.

- Weekly Rabbit keeps hour targets and existing entries. Log whole minutes and show hours and minutes. Support three optional plan actions per goal and save the chosen actions with each entry. Verify totals, edits and undo in tests/test_weekly.py.
- RabbitDot replaces the empty daily count with the last occurrence or Never logged. Verify recency and undo in tests/test_platform.py.
- Forgetful Rabbit supersedes the five rabbit face picker with 20 human faces in a dialog. Preserve older selections and meeting details. Verify in tests/test_forgetful.py.
- Rabbit Reminder keeps idle scheduling and retry protection alongside the new calendar tests in tests/test_reminders.py. The user authorized final release of the staged application through the protected pull request.

### Weekly Rabbit minute targets

Replace hour input on goal creation and editing with whole minutes. Reuse duration formatting and the existing storage conversion. Check daily and weekly targets, edits, and dashboard progress without migrating data.

### RabbitDot checklists and linked timers

Reuse the existing timer session, owner lock, interval validation, dot receipt, dashboard and journal. Add optional checklist state, timer links and event details. Verify account isolation, retries, saved progress, backup compatibility and both journals on disposable PostgreSQL.

User requested the original one-tap Timer by default, with a persistent Advanced switch. Reuse RabbitDot tap completion on explicit Timer Stop so linked checklists open after time is saved.

Approved local Timer change: move the existing switch into Activities, retain one stop dot, and list multiple recorded dots under their actual timer in Journal. Reuse the owner lock and dot event transaction.

Rabbit Insights: approved one-tap sidebar dashboard with rabbit artwork, daily reminders and goals, timed accomplishments, weekly pacing and matched week comparisons. Reuse the signed-in module context, weekly targets and timer links. Read only, no change to sign-in or Timer landing.

Rabbit Insights revision requested by user: move after Gym Rabbit and replace the four cards with only Time & dots, grouped by activity for the local day. Keep existing journals, timer state and login unchanged.

Release integrity check for the approved timer workflow: preserve same-account event links across RabbitDot restore and use the same dot completion on background countdown expiry. No new controls.

### 0.2.3 release comparison

Production 280e01b and its second parent ba931a0 have identical trees. Independent review approved b0924f4 against 280e01b after timer restore, countdown and empty-write corrections. Run 50572059425 passed performance comparison. Staging verified email delivery, recovery, timer and linked dot persistence across sign-out, deployment and returning login. The merge brings the production parent into the release branch. Repeat protected verification on the merge revision.

RabbitDot hourly rates. Compared the tap and timer stop paths at f9c13df. Both use complete_dot and the existing pending checklist transaction. Ordinary taps retain their original behavior.

Local 0.2.4 preview of the requested earnings feature from a04e148. Preserve the existing checklist form and draft handler. Read the action attribute explicitly for autosave and close because the hidden action input shadows the DOM property. Verify draft reopening and earnings in the journal.

Year in Dots: user approved a second Rabbit Insights tab. Keep Today and the timer landing intact. Read existing owner-scoped dots, events, linked timers, checklist details and earnings by local calendar year. Verify leap days, filters, privacy, totals and mobile layout.

Rabbit discovered: user requested seven descriptive patterns for Year in Dots. Reuse its daily totals, local dates and selected dot. Test sparse years, comparisons, attribution and gaps. No new storage or polling.

Activity History — User approved the supplied GitHub calendar reference in place of Year in Dots. Reuse /insights/year, browser dates and existing dot details. Show distinct daily timer activities and dots, per-activity duration or count and selectable day details. Limit each view to three months as requested. Verify year boundaries, permissions, mobile and desktop locally. Today, authentication, deployment and storage remain unchanged.

Activity History comparison — User approved tap-to-add and tap-to-remove aligned three-month heatmaps in selection order. Reuse Insights daily aggregation, date links and single-dot detail view. Check mixed selections, account isolation, toggle links and layouts locally. No deployment or database schema changes.

Sign-in design — User approved the rabbit phone and hooded green turtle mockup and requested the local login form change. Replace only the sign-in illustration, heading, slogan and styling. Preserve account.html form actions, CSRF, Google launch, recovery, registration and policy links. Compare the rendered login with the mockup on desktop and mobile and run interface checks.

Login follow-up: user requested "Life is short. Get organized.", 11:11 on the illustrated phone and a small John 3:16 quotation below sign-in. Preserve form actions and policy links. Check mobile and desktop.

Login garden concept: user approved the scarf-sharing garden mockup, love slogan and Psalm 90:12. Reuse the working login and footer, with a centered card and responsive illustration. Verify locally with interface tests and desktop/mobile rendering. No auth or storage changes.

Login footer — User approved an illustrated soil cross-section with grass and roots confined to the edges. Keep Psalm 90:12 and both existing links readable as HTML. Check desktop and mobile. No changes to authentication.

Garden scene: user requested a comforting turtle, distracted rabbit, distant birds and a subtle butterfly. Preserve sign-in controls, soil footer and verse. Use decorative CSS motion only with motion preferences and check both layouts.

Garden theme — User approved the Timer preview, distinct landscape illustrations for each app and a turtle holding the moving navigation clock. Replace the shared Reaper art in Timer, Journal, Activities and account screens. Preserve the base sidebar, activity icon picker, data colors, controls, clock pivot and reduced motion. Verify local interface tests and desktop and mobile screens. No new scripts, authentication changes or deployment.

Home — User approved the flower-giving banner, kindness message and corrected eight descriptions. Preserve the seven existing card destinations and add the existing Insights Today and Activity History routes. Scope styles to Home. Verify local desktop and mobile links.

## 2026-12-20 Activity History navigation

Compared with 2d8ad1d, Earlier and Later now carry the same activity selections as the day links. Changing periods clears day and pagination. No account or storage changes.

PR #9 follow-up. Empty windows excluded selected timers and caused a 404. Check missing timer names against the signed-in account’s logs. Test navigation in both directions and rejection for another account.

Reviewed the Forgetful Rabbit create and edit forms, saved items and note validation. Preserve ownership, search, CSRF and receipt handling.
