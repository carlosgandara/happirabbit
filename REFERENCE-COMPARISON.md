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
