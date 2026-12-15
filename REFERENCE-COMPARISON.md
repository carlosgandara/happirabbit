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

2026-12-14. User requested automated production safeguards. Baseline 6f67c73 had a single unprotected main branch, automatic production deployment, startup schema guards and isolated tests. Add release checks and owner approval before merge. Preserve storage, authentication and tooling. Require evidence before promoting any candidate.

2026-12-14. Owner explicitly authorized the same Brevo sending credential for staging and production. Compare database, session keys and Neon Auth independently. Require mail configuration when enabled. Preserve all other release checks.

2026-12-14. Release verification uncovered rejected form posts. Restore the shared auth.py csrf_token field in all module forms. Keep server protection and compare rendered submissions with Timer Tracker.

2026-12-14. User confirmed the Neon reference. Keep the permanent left icon sidebar and direct links at every width and height. Remove the alternate menu from _family.html and family.css.

2026-12-14. Owner identified CG Group, happirabbit.com and a temporary domain address instead of a personal policy contact. Keep the address in deployment settings. Update the shared policy templates and versioned consent. Check admin event expiry, account closure and cross-account preservation against auth.py, models and schema. The CLI operates without a signed-in request and must lock only the verified target row.

2026-12-14. Commercial product requirement. The owner requested commercial Terms, Privacy Policy and permanent engineering rules. Reviewed current policy templates, consent forms, auth version checks, provider integration, session storage, account deletion, diagnostics and module exports. Preserve the current dispute terms and consent workflow. Limit presentation changes to the policy pages. No new billing, tracking or deployment.

2026-12-14. User requested prevention of recurring intrusive account copy and navigation changes. Compare rendered sign-in, registration, Google setup and returning policy review with the existing forms minus the repeated analytics paragraph. Preserve existing legal links, dispute notice and required confirmations. Check direct sidebar routes in pull requests.

## Consent evidence, 2026-12-14
Baseline aae0a92 records versions and UTC in auth.py, removes them on both closure paths in modules/timer/routes.py and gates admin access in modules/admin. Owner requested durable evidence including IP, device fingerprint and timestamp, with separate justification for technical retention. Preserve the two confirmations, account flows and sidebar. Add transactional receipts, restricted history and expiry. Verify denial, closure, retries, legacy data and expiry locally. Review proposed California-based periods before deployment. No hosted changes authorized here.

### Final review of 400d127
The requested release requires safe rollback and reliable IP attribution. Keep 6f67c73 closure compatible with migration 002 via a rollback-only PostgreSQL script. Do not trust proxy headers by default or store the Railway edge as the visitor. No new UI or permissions.

### Routine production updates
Owner approved separating routine updates from commercial launch checks. At 400d127 all candidates needed identical evidence and public contact checks. Keep branch protections, staging, owner approval, storage, rollback, security and startup checks. Scope registration evidence to account-affecting work and commercial review to launch or material commercial changes. Test mixed changes and missing evidence. No customer-facing changes in this adjustment.

### Release evidence revision
Owner explicitly removed the public mailbox and legal documentation gates from 1c79b59. Keep these as operational follow-ups. Preserve operator configuration, technical checks, GitHub environment approval and the eight remaining commercial reports. No changes to published text, user workflows or data.

### Automatic GitHub environment
Owner requested removal of the separate GitHub deployment approval click. Replace the required reviewer check from 6894c11 with verification of automatic execution and disabled administrator bypass. Keep the protected environment, branch rules, evidence checks and independent release review.
