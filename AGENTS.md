# Happi Rabbit engineering rules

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
Before release, have a second agent independently inspect the actual candidate against the reference and approved list. The implementer cannot sign for that reviewer. Require a recorded decision tied to the reviewed source, evidence and findings. Re-review changed candidates. Block release on missing review, unresolved findings or unapproved differences. No agent may approve an exception on the user's behalf.

## Development edits and final release

- Treat ordinary edits as local development. Test only affected components and visually inspect rendered changes when applicable. Report blocked visual checks. Keep working within the approved scope.
- Start the final release process only when the user explicitly commands “final release” for the current work, case-insensitively. Questions, quotations, examples, prior instructions for another release, completed tasks and agent judgment never trigger it.
- “Push to Railway” and “deploy” authorize routine deployment only. A Git push request authorizes the requested push. Neither starts final release. Reuse prior comparisons within scope and skip full local suites, independent reviews and release fingerprints during iteration.
- For routine deployments, retain required storage checks and automatic safeguards, verify the deployed revision and startup, and report the result. If a mandatory gate requires final release work, report that specific blocker without bypassing it or automatically starting final release.
- At final release, verify reference compliance for the combined changes, obtain one independent review, run full automated checks through the required release pipeline, deploy and verify the production revision and critical workflows. Reuse passing results for the same revision. Do not duplicate full suites locally or through the reviewer.
- Keep mandatory release gates enabled. If the candidate changes after review, refresh affected evidence and rerun required checks before deployment. For cosmetic-only releases, limit independent review to changed files.

## Production safeguards

Before changing an application, verify the existing architecture, linked environments, security, storage, migrations, monitoring and recovery. Run python scripts/production_audit.py for a read-only readiness report. Record gaps. An incomplete release does not stop isolated development. Never infer a passing check from a document or the existence of a file.

Keep development on feature branches and isolated storage. Do not push directly to main or upload production builds using the Railway CLI. Keep local checks scoped. Only after the user explicitly commands final release may you prepare final evidence and request the owner's release-approval decision. Never approve your own work, fabricate evidence, disable protection or use a different deployment path to bypass a failure. Follow docs/releases.md and check the deployed revision after merge.
