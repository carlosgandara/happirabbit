# Happi Rabbit engineering rules

## Avoid overengineering

- Use the simplest solution that meets the current request. Reuse working code and tools. Do not build for hypothetical future needs.
- Keep unrelated changes out of the same deployment. A menu or wording fix should not carry a database migration or a release workflow redesign.
- Match verification to the risk of the change. Automate repeatable checks and reuse passing results for the same revision. Do not ask the user to prepare reports that existing tools can generate.
- Before adding a new mandatory report, approval, deployment blocker, dependency or service, identify the specific failure it prevents, explain why existing safeguards are insufficient and obtain explicit user approval. Never turn a recommendation into a requirement on your own.
- Preserve data integrity, security, startup checks and rollback capability. If an existing safeguard blocks routine work unnecessarily, identify the exact rule and propose the smallest correction. Do not silently bypass it.

## Commercial product requirements

Happi Rabbit is a commercial service for real customers. Apply these rules to all four Happi Rabbit modules, including prototypes intended for production.

- Before implementation, identify affected customer workflows, existing reference behavior, failure and recovery paths, and data ownership. Preserve one shared account and direct, always-visible left sidebar navigation at all screen sizes. Obtain approval before adding steps, customer-facing text, providers or features outside the request.
- Design for keyboard and touch access, mobile layouts, readable errors, retry safety and predictable outcomes. Protect customer records across concurrent edits, imports, upgrades and rollback. Keep diagnostics useful without recording private content. Verify access isolation and customer recovery using disposable data.
- For affected services, account for cost, availability, growth, timeouts, duplicate delivery, monitoring, alerts and human support. Check commercial rights and attribution requirements for new dependencies, illustrations, fonts and other assets before shipping.
- For every change affecting collection, use, access, sharing, storage, retention, deletion, account rights or service commitments, compare the implementation with the Terms, Privacy Policy and the privacy checklist in [the release guide](docs/releases.md). Update disclosures together with the affected behavior. Keep a versioned copy of published policies. Increment the affected policy versions for material changes and verify acceptance through password and Google setup and returning-user review.
- Keep personal addresses and credentials out of public policy settings. Before commercial launch or publication of revised legal policies confirm the operator, jurisdiction, working domain, actual retention and provider settings and privacy-request handling. Track inbox verification and legal review as advisory follow-ups. Neither blocks deployment. Record evidence and unresolved items in the release decision. A placeholder address, a template or a passing test cannot establish legal compliance.
- Commercial use alone does not authorize billing. Before offering paid plans, obtain explicit approval for pricing, renewal, cancellation, refunds and tax handling. Verify disclosures, consent, payment failure and cancellation behavior against the actual checkout before enabling it.
- Follow the verification scope below. Successful startup alone cannot establish customer readiness.

## Architecture before implementation

- Apply senior engineering judgment. Identify the product goal, existing code, costs, data risks and operational requirements before implementing. Compare the simplest viable architecture against alternatives. Explain material choices, challenge unnecessary complexity and document user-authorized changes.
- One product with one account uses a modular monolith by default. Keep one repository, one Flask application, one database per environment, one deployment per environment, one authentication engine, one navigation component, one email integration and one diagnostic system. Add capabilities as modules. Existing separate repositories are historical references and do not determine architecture. Do not add distributed sign-in, separate per-module deployments or synchronized code copies without a concrete need and explicit user approval.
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
- On signed-in app screens, keep the app links permanently visible in one left sidebar, including narrow and short screens. Each app must open directly. No menu opener, expandable drawer or intermediate app chooser. Preserve the separate role selection for authorized administrators.
- For interface changes, run the affected checks with `python -B -m unittest discover -s tests -p test_platform.py -k interface`. Review desktop and mobile views. Treat an unexpected copy, field or navigation difference as a defect. Correct the implementation first. Never update the expected output just to pass a test.
- Only change the interface expectations for a specifically approved change. Record the owner's instruction in APPROVED-DIFFERENCES.md and inspect the before and after diff. Do not weaken checks or automatically regenerate the expectations.

## Production engineering and repository structure

- Keep every change as simple and secure as possible. Reuse existing code and patterns when they meet the requirement. Give each business rule one clear home and avoid duplicate implementations, unnecessary abstractions, and dependencies that add little value. Preserve server-side validation, authorization, privacy, and safe defaults when simplifying.
- Before proposing, adding, or changing activity icons, review the full picker, including all existing rabbit artwork and emojis. Compare what each choice represents. Different labels or artwork can still represent the same activity, as with Rabbit driving and the Car emoji. Reuse the existing choice when it already serves the purpose. Review the full resulting picker again before release.
- Report existing overlaps with the exact choices and the proposed resolution. Get the user's approval before removing, replacing, or hiding an existing choice or changing saved selections.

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
- A question asking why authorizes investigation and explanation only. When a requested change is already authorized, correct omissions within that scope. A question alone does not authorize a new edit or deployment. Skip self-blame, repeated summaries, and explanations of the assistant's process. Before replying, check that all parts are addressed and the user can act without another chat. Keep simple answers short.

## Error and solution log

- Before debugging, building or deploying, check [Errors and solutions](docs/error-solutions.md) and the shared log at `~/.codex/app-error-solutions.md` when present for matching symptoms. Follow the evidence for the current revision.
- Add or update an entry for each failure. Record the date, symptom, affected revision, first useful error, impact, evidence, cause, fix, verification and regression test. Keep ERROR-SOLUTIONS.md as a pointer to the project log. Leave unresolved causes explicitly open. Promote verified reusable lessons to the local shared log when available. Exclude secrets, account data and full logs.

## Prevent repeat production bugs

- Every confirmed production bug requires a permanent regression test. Reproduce the customer’s failure on the broken revision, verify the test fails for the intended reason, then verify it passes with the fix. If reproduction is blocked, report the gap and keep the incident open.
- Exercise the actual customer workflow. For forms, load the rendered page and submit the fields it supplies with the same session and clicked action. Never inject a missing field, rename a submitted field or add a second token name to make a test pass. Keep tests for missing or invalid security tokens.
- For example, tap a rendered RabbitDot button, confirm one event is saved, reload and check the journal. A direct server request with hand-built fields cannot establish that a browser submission works.
- Keep the fix and regression test together across branches, merges and backports. Before promotion, compare the candidate with current main and relevant fixes in the incident log and other branches. Check for omitted fixes, deleted tests and weakened assertions. Reproduce an omission on the candidate and restore the affected fix with its test. Do not import unrelated changes.
- Run regression tests in the existing automated pipeline. A failing test blocks promotion. Reuse verified results for the same revision and record the test name in the incident log. No separate report or approval step.

## Reuse and approved differences

- Start from current main for a production fix. When the user designates a working reference, inspect the relevant revision, implementation, dependencies, screens, security controls and workflows before editing. Reuse working behavior across all applicable features.
- For reference-based changes, maintain REFERENCE-COMPARISON.md and APPROVED-DIFFERENCES.md. Record the reference, affected workflows, intended differences, authorization, rationale and equivalent checks. Cover authentication, profile, navigation, storage and deployment where applicable. Reuse valid comparisons and record gaps. Keep changes dependent on an unavailable reference pending.
- Preserve functionality unless the user requests a change. Obtain explicit approval for extra features, settings, steps, dependencies or architectural changes. Prior drift, silence and agent recommendations do not authorize exceptions.
- Compare shared implementations and test behavior automatically where possible. Check for missing or stale comparisons, unapproved differences and failed tests on the candidate revision. Correct unrequested changes within scope and report unresolved differences and unprotected paths. Keep evidence in the existing project documents and test results.

## Accounts and registration

- Preserve Timer Tracker’s registration, sign-in, verification and recovery workflows. Disclose required differences before changing them. All four Happi Rabbit modules share one account. Isolate staging from production and keep standalone applications separate. Never link accounts by matching email alone.
- During development, test affected paths with disposable data. For deployments that change account workflows and for final releases, verify the relevant deployed flows in a fresh signed-out browser. At final release cover every offered entry point.
- Verify email delivery, verification links, password recovery, Google registration from both sign-up and sign-in, provider callback, authenticated session and returning sign-in. Check age and policy confirmations. Create a goal, log progress, sign out, confirm private pages are protected, sign back in and verify journal persistence.
- Record separate outcomes against the deployed revision. Mocks, direct inserts, provider screens and health checks cannot prove customer registration. Report incomplete or blocked checks and the next corrective action. Distinguish deployment success from customer readiness.

## Development, deployment and final release

- **Local edits.** Work on a feature branch with isolated data. Inspect the affected code and risks. Run focused tests and visually inspect changed screens on desktop and mobile. Report unavailable checks. Local edits do not require a live production audit or authorize a push.
- **Git push.** Push only the requested branch. Check its Railway connection first. Tell the user which environment an automatic deployment will update.
- **Staging.** A routine Railway request without a production target uses staging unless the user already specified production for this work. Verify the exact deployed revision, startup and affected workflows. Never report staging as production.
- **Production.** An explicit production request authorizes the complete routine deployment through the protected pull request. Follow [the release guide](docs/releases.md). Verify storage and ownership, security, automated functionality tests, application startup and rollback capability. Run `python scripts/production_audit.py` on the committed candidate after staging serves it. Merge through GitHub only after required checks pass. Verify the live revision, affected flows and existing user data, including active timers. No direct pushes to main or production uploads via the Railway CLI.
- **Final release.** Only an explicit “final release” command for the current work starts this process, case-insensitively. Examples, questions, earlier releases and routine deployment commands do not trigger it. Include production deployment, reference comparison, full automated checks and deployed critical workflows. For non-cosmetic final releases, obtain one independent review against the approved scope. Record the decision and findings against the exact revision. Re-review changed candidates. The implementer cannot approve their own work.
- **All deployments.** Keep unrelated work separate. Use the existing automated pipeline. Do not require manual report links, a GitHub approval click or independent review for cosmetic changes. Never bypass mandatory checks or fabricate evidence. If a check fails, fix the cause within scope or identify the exact blocker. Report the environment, revision, verified results and outstanding issues.
