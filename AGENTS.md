# Happi Rabbit engineering rules

## Avoid overengineering

- Use the simplest solution that meets the current request. Reuse working code and tools. Do not build for hypothetical future needs.
- Keep unrelated changes out of the same deployment. A menu or wording fix should not carry a database migration or a release workflow redesign.
- Match verification to the risk of the change. Automate repeatable checks and reuse passing results for the same revision. Do not ask the user to prepare reports that existing tools can generate.
- Before adding a new mandatory report, approval, deployment blocker, dependency or service, identify the specific failure it prevents, explain why existing safeguards are insufficient and obtain explicit user approval. Never turn a recommendation into a requirement on your own.
- Preserve data integrity, security, startup checks and rollback capability. If an existing safeguard blocks routine work unnecessarily, identify the exact rule and propose the smallest correction. Do not silently bypass it.

## Commercial product requirements

Happi Rabbit is a commercial service for real customers. Apply these rules to every module, future application and change, including prototypes intended for production.

- Before implementation, identify affected customer workflows, existing reference behavior, failure and recovery paths, and data ownership. Preserve one shared account and direct, always-visible left sidebar navigation at all screen sizes. Obtain approval before adding steps, customer-facing text, providers or features outside the request.
- Design for keyboard and touch access, mobile layouts, readable errors, retry safety and predictable outcomes. Protect customer records across concurrent edits, imports, upgrades and rollback. Keep diagnostics useful without recording private content. Verify access isolation and customer recovery using disposable data.
- For affected services, account for cost, availability, growth, timeouts, duplicate delivery, monitoring, alerts and human support. Check commercial rights and attribution requirements for new dependencies, illustrations, fonts and other assets before shipping.
- For every change affecting collection, use, access, sharing, storage, retention, deletion, account rights or service commitments, compare the implementation with the Terms, Privacy Policy and docs/privacy-operations.md. Update disclosures together with the affected behavior. Keep a versioned copy of published policies. Increment the affected policy versions for material changes and verify acceptance through password and Google setup and returning-user review.
- Keep personal addresses and credentials out of public policy settings. Before commercial launch or publication of revised legal policies confirm the operator, jurisdiction, working domain, actual retention and provider settings and privacy-request handling. Track inbox verification and legal review as advisory follow-ups. Neither blocks deployment. Record evidence and unresolved items in the release decision. A placeholder address, a template or a passing test cannot establish legal compliance.
- Commercial use alone does not authorize billing. Before offering paid plans, obtain explicit approval for pricing, renewal, cancellation, refunds and tax handling. Verify disclosures, consent, payment failure and cancellation behavior against the actual checkout before enabling it.
- Keep iteration checks focused on affected paths. Follow the existing final release gate. Do not claim readiness from successful startup alone.

## Architecture before implementation

- Apply senior engineering judgment. Identify the product goal, existing code, costs, data risks and operational requirements before implementing. Compare the simplest viable architecture against alternatives. Explain material choices, challenge unnecessary complexity and document user-authorized changes.
- One product with one account uses a modular monolith by default. Keep one repository, one Flask application, one database, one deployment, one authentication engine, one navigation component, one email integration and one diagnostic system. Add capabilities as modules. Existing separate repositories are historical references and do not determine architecture. Do not add distributed sign-in, separate deployments or synchronized code copies without a concrete need and explicit user approval.
- Preserve working workflows. Never merge records by matching email alone. Rehearse migration on isolated copies, verify ownership, backups and rollback, and obtain explicit authorization before changing production.
- Build for diagnosis. Every failure must be traceable to the request, route, time, release and failure location. Validate admin authorization on every admin request. Log only defined interaction metadata. Exclude credentials, cookies, tokens, query strings, form contents and private user records. Disclose telemetry, restrict retention and test redaction and access denial.
- Preserve the timer, weekly goals, event tracking and reminder workflows. Follow the project comparison and approved scope before editing. A local change does not authorize a push or deployment.

## Consumer product design standards

- Use Apple, Google and Facebook as benchmarks for clarity, consistency, accessibility and attention to detail across every screen. Follow Happi Rabbit's approved design and established workflows. Never assume another company's practices justify a change.
- Before adding text, controls or steps, identify the user's immediate task and what they need to complete it. Omit unnecessary explanations and implementation details. A request for an administrator feature does not authorize new customer-facing copy. Obtain approval for additions outside the agreed scope.
- Keep sign-in focused on credentials, Google sign-in, registration, recovery and policy links. Explain data collection, administrator access and retention in the Privacy Policy. Preserve required notices, timely disclosures and consent. Verify retention claims against actual enforcement.
- Before handing off a UI change, compare the rendered result with the approved design on desktop and mobile. Check wording, hierarchy, readability, keyboard access and overflow. Correct unrequested additions within the changed scope and flag unresolved differences.

## Prevent unrequested interface changes

- Before editing shared templates, trace every page that includes them. Record the exact requested difference. Do not turn internal logging, admin controls or implementation details into customer-facing messages.
- Keep detailed analytics disclosures in the Privacy Policy. Do not add analytics paragraphs to sign-in, registration, Google setup or returning policy review. If a separate notice is required, document its basis and obtain the owner's wording approval before changing those screens. Keep any required disclosures and confirmations in place.
- Keep the app links permanently visible in one left sidebar, including narrow and short screens. Each app must open directly. No menu opener, expandable drawer or intermediate chooser.
- Run the affected interface checks with `python -B -m unittest discover -s tests -p test_platform.py -k interface`. Review desktop and mobile views. Treat an unexpected copy, field or navigation difference as a defect. Correct the implementation first. Never update the expected output just to pass a test.
- Only change the interface expectations for a specifically approved change. Record the owner's instruction in APPROVED-DIFFERENCES.md and inspect the before and after diff. Do not weaken checks or automatically regenerate the expectations.

## Production engineering and repository structure

- Keep every change as simple and secure as possible. Reuse existing code and patterns when they meet the requirement. Give each business rule one clear home and avoid duplicate implementations, unnecessary abstractions, and dependencies that add little value. Preserve server-side validation, authorization, privacy, and safe defaults when simplifying.
- Before proposing, adding, or changing activity icons, review the full picker, including all existing rabbit artwork and emojis. Compare what each choice represents. Different labels or artwork can still represent the same activity, as with Rabbit driving and the Car emoji. Reuse the existing choice when it already serves the purpose. Review the full resulting picker again before release.
- Report existing overlaps with the exact choices and the proposed resolution. Get the user's approval before removing, replacing, or hiding an existing choice or changing saved selections. When the user asks why something happened, answer the question. Treat an explanation request as permission to investigate only.

- Keep the application entry point small. Separate authentication, timers, dashboard and reporting, imports and exports, and external provider integrations by responsibility. Keep routes focused on request validation, authorization, and responses. Put reusable business rules in the module that owns them.
- Keep browser source in `frontend/`, templates in `templates/`, static assets in `static/`, tests in `tests/`, and technical or operational documentation in `docs/`. Keep provider deployment settings outside application logic. Move code in small, reviewable changes and update imports, build configuration, and documentation together.
- Track source, dependency manifests and lockfiles, and reproducible build configuration. Keep virtual environments, caches, generated bundles, temporary output, local databases, backups, and secret files out of Git. Remove legacy tracked build artifacts from the index in a focused cleanup while preserving local copies and Git history.
- Enforce authorization and validation on the server. Design writes and migrations to preserve existing records, handle concurrent use, and recover cleanly from failure. Keep credentials and private account data out of logs, diagnostics, and test fixtures.
- Design for growth and multiple application workers. Keep request handling stateless across instances, persist shared state in the configured database, and use transactions and database constraints for invariants. Avoid cross-account locks, unbounded reads, and synchronous work that grows with all users. Use pagination, bounded requests, indexes, and background jobs where workloads justify them. Measure query and request behavior before adding infrastructure or claiming a change scales.
- Before release, test the affected user flows, including access checks, failure and retry cases, and preservation of existing data. Use disposable accounts and non-production data for tests. Verify that the deployed revision starts and serves the critical flows. Report any checks that remain unverified.
- Use the [Authentication runbook](docs/authentication.md) for email/password and Google flows, test commands, expected errors, and release checks. Update it and the relevant automated checks when authentication behavior changes. Keep user errors short and actionable. Record sanitized diagnostics by failure stage rather than asking for full logs, tokens, or callback URLs.
- Use small, reviewable commits. Keep a clear deployment and rollback path. Avoid production data changes as a side effect of a file move, refactor, build, or routine deployment.

## Communication

- Reply with facts, without apologies or emotional validation. Lead with the answer or immediate next action in plain language. Define unfamiliar terms when they first matter.
- For a process, give the full workflow from the user's current stage to a verified result. Include steps that depend on something the user cannot do yet. For each relevant step, identify who acts, what they prepare, who receives each copy, where and how it is submitted, deadlines, proof to keep, how to confirm success, and what to do if a deadline is missed or a submission fails. Use verified official links or exact addresses when available.
- When evaluating a decision, explain the facts that matter, why they matter, what can go wrong, what evidence would change the answer, and what to do in each likely case. Give a concrete example when needed. Use facts and documents already provided. Distinguish verified facts from assumptions and ask only for information that materially changes the work.
- When the user points out an omission, supply the missing detail or fix it. Skip self-blame, repeated summaries, and explanations of the assistant's process. Before replying, check that all parts are addressed and the user can act without another chat. Keep simple answers short.

## Error and solution log

- Before debugging, building or deploying, check [Errors and solutions](docs/error-solutions.md) for matching symptoms. Follow the evidence for the current revision.
- Add or update an entry for each failure. Record the first useful error, impact, cause, fix, verification and regression check. Leave unresolved causes explicitly open. Promote verified reusable lessons to the local shared log when available. Exclude secrets, account data and full logs.

## Customer registration and release verification

- When asked to reuse a working authentication system, inspect and reuse its registration, sign-in, verification and recovery flows. Disclose any required differences before changing the workflow. Keep each app's credentials, accounts and data separate.
- For apps offering self-registration, test every intended entry point on the deployed revision from a fresh signed-out browser with disposable accounts. Verify actual email delivery, verification links and password recovery. Test Google registration, the provider callback, the app session and returning-user sign-in separately when offered.
- Complete a core task, sign out, confirm private pages are protected, sign back in and verify the saved data. Direct database inserts, pre-existing accounts, mocks, provider login screens and health checks cannot establish successful customer registration.
- If a required method is disabled, broken or unverified, report the release as incomplete. Record which steps passed, the blocker and the next corrective action. Never claim customer readiness while new users cannot register or sign in.
- Document failures, causes, fixes, verification and prevention in the project error log. Keep unknown causes open and share verified, sanitized lessons in the cross-project troubleshooting log.
- For Happi Rabbit, preserve Timer Tracker’s registration workflow. Test email signup, Sign up with Google and Continue with Google for a new user. Verify age and policy confirmations, account creation, goal creation, logging and Journal persistence after signing out and back in. Record the deployed revision and separate outcomes for each path.

## Reuse the existing application across all features

When creating an application based on an existing working application, reuse its established architecture, components, infrastructure patterns, security controls, account management, navigation, validation, recovery procedures and deployment conventions wherever applicable.

Review the original implementation before writing replacement code. Identify which features genuinely require new implementations. Document material deviations and obtain approval before introducing unnecessary architectural changes.

Preserve existing working functionality unless the user explicitly requests a change. Test the resulting application against the original application's relevant workflows.

## Mandatory reference comparison and release checks

When the user designates a working reference, treat it as the implementation baseline for every applicable feature. Preserve existing behavior. The user's explicit requests define the scope of changes.

1. Before editing application code, inspect the reference revision, relevant files, screens, settings, dependencies, security controls and workflows. Record the comparison and intended changes in REFERENCE-COMPARISON.md. If the reference is unavailable, record the gap and keep affected changes pending.
2. Reuse established implementations wherever applicable. Only introduce differences needed for the requested objective. Obtain explicit user approval before adding extra features, settings, screens, dependencies, workflows or architectural changes. An agent cannot approve its own differences. Record the request or approval and rationale for each material difference.
3. Maintain a checklist for registration, login and recovery, profile, navigation, database, deployment and every other affected feature. Record reference files and behavior, reused implementation, differences, approval evidence and equivalent tests. Explain any inapplicable row. Compare the result again before release. Correct unrequested changes within scope and flag unresolved differences as release blockers.
4. Maintain ERROR-SOLUTIONS.md. When an existing project incident log is canonical, link it there and keep one detailed history. Consult the shared and project logs before troubleshooting or release. Record date, symptom, impact, first failure, evidence, cause, correction, verification and prevention. Keep unresolved issues open.
5. For reference-based applications, require automated release checks for missing or stale comparison evidence, detected unapproved differences, and failed tests. Configure the deployment path to require passing checks for the candidate revision. Test failure cases. Never bypass checks or mark pending work approved to turn a check green. Report any unprotected paths.
6. Before reporting a release complete, verify the candidate and deployed workflows against the reference. Record the revision, specific results and open issues. Distinguish local, container and deployed results. Human review remains necessary for differences automation cannot detect.

## Approved differences and independent review

Default to reuse. Before changing a reference-based application, maintain APPROVED-DIFFERENCES.md with the user's specific authorization for each exception. Silence, prior drift and agent recommendations do not grant approval. Block changes outside the list. Compare shared components, settings, routes, authentication, dependencies, navigation and workflows automatically. Keep source-based comparisons for shared implementations and regression tests for behavior.
For non-cosmetic final releases, have a second agent independently inspect the actual candidate against the reference and approved list. The implementer cannot sign for that reviewer. Require a recorded decision tied to the reviewed source, evidence and findings. Re-review changed candidates. Block release on missing review, unresolved findings or unapproved differences. No agent may approve an exception on the user's behalf.

## Development edits and final release

- Treat ordinary edits as local development. Test only affected components and visually inspect rendered changes when applicable. Report blocked visual checks. Keep working within the approved scope.
- Start the final release process only when the user explicitly commands “final release” for the current work, case-insensitively. Questions, quotations, examples, prior instructions for another release, completed tasks and agent judgment never trigger it.
- “Push to Railway” and “deploy” authorize routine deployment only. A Git push request authorizes the requested push. Neither starts final release. Reuse prior comparisons within scope and skip full local suites, independent reviews and release fingerprints during iteration.
- For routine deployments, retain required storage checks and automatic safeguards, verify the deployed revision and startup, and report the result. If a mandatory gate requires final release work, report that specific blocker without bypassing it or automatically starting final release.
- At final release, verify reference compliance for the combined changes, obtain one independent review for non-cosmetic changes, run full automated checks through the required release pipeline, deploy and verify the production revision and critical workflows. Reuse passing results for the same revision. Do not duplicate full suites locally or through the reviewer.
- Keep mandatory release gates enabled. If the candidate changes after review, refresh affected evidence and rerun required checks before deployment. Cosmetic changes require no independent review.

## Routine production updates and commercial launch

- Keep routine fixes separate from commercial changes. Compare the entire proposed revision with current main. Never bundle new policies, data collection or schema changes into a menu fix. Split mixed work before staging if the owner wants only the fix. Never remove a required disclosure or control to qualify.
- Apply the five Happi Rabbit safeguards in docs/releases.md. Preserve data, check security, automate functionality tests, verify startup and keep a rollback path. Use actual check results. Do not require manual report links, a GitHub approval click or independent review for cosmetic updates.
- Keep the explicit final release trigger for commercial launch work. Test registration and recovery when those flows change.

## Production safeguards

Before changing an application, verify the existing architecture, linked environments, security, storage, migrations, monitoring and recovery. Run python scripts/production_audit.py for a read-only readiness report. Record gaps. An incomplete release does not stop isolated development. Never infer a passing check from a document or the existence of a file.

Keep development on feature branches and isolated storage. Do not push directly to main or upload production builds using the Railway CLI. Keep local checks scoped. Only the explicit final release command starts commercial launch work. An explicit routine production deployment request permits running the automated checks and proceeding through the automated GitHub environment. Do not require a separate deployment approval click. Never approve your own work, fabricate evidence, disable protection or use a different deployment path to bypass a failure. Follow docs/releases.md and check the deployed revision after merge.
