# Privacy requests and administrator access

## Release checklist for happirabbit.com

Review each item before publishing a policy change. Store evidence in restricted records. Mark an item complete only for the scope verified.

- [ ] Confirm the legal operator. The owner identified CG Group. Match its exact name and jurisdiction to current registration or trade-name records and confirm its authority to operate the service.
- [ ] Advisory follow-up — verify the monitored support address. The temporary address has no confirmed delivery. Confirm domain control, mail routing and a round trip with the designated responder.
- [ ] Advisory follow-up — obtain qualified counsel’s written arbitration review for the actual terms and sign-up screens. Record any required revisions and registry steps.
- [ ] Verify retention and deletion end to end. On 2026-12-14 isolated SQLite and PostgreSQL tests confirmed removal of expired diagnostics and linked failures, preservation of recent activity, assisted account closure, session invalidation and preservation of a second account. Verify hosted retention, provider records and backup expiry separately.
- [x] Document administrator access and privacy controls. See Controls and retention below.
- [x] Establish the privacy request process. See Handling a request below. A live mailbox exercise remains pending.

## Responsibility and contact

CG Group is the operator identified by the owner. The intended domain is happirabbit.com. Domain registration, legal entity records and trademark ownership have not been verified. Keep links on the working application origin until HTTPS and DNS are confirmed. POLICY_CONTACT is a public mailbox, separate from the administrator permission. Never grant access based on a support address.

The temporary address happirabit@happirabbit.com is unverified. Do not publish it as a monitored inbox. Keep personal and administrator addresses out of public policy settings. Before release, use an unrelated mailbox to send a test request from the rendered Privacy Policy link. Verify receipt, reply and return delivery, and record the date and result privately. Repeat after contact changes. A published address alone cannot demonstrate monitoring.

## Handling a request

1. The operator checks the inbox each working day. Create a restricted case reference and record receipt time, requested action, relevant jurisdiction, owner, due date and status. Never store cases in Git, public issues or the analytics dashboard.
2. Acknowledge receipt within two working days as an internal target. Identify applicable deadlines with counsel starting from receipt. Follow earlier legal deadlines. Track separately the published target for verified closure requests and the terms' opt-out period. Escalate immediately when a deadline is at risk or missed, record the reason and notify the requester of any lawful delay.
3. For private data access, correction or deletion, verify control of the account through a signed-in session or a fresh challenge to the verified inbox. Check authority for an agent. Do not rely on the sender name alone or request passwords, login codes or reset links. Pause disclosure if ownership is uncertain. A complaint or arbitration opt-out does not require access to the user's records.
4. Identify all applicable records across the four modules, account and identity mappings, diagnostics, email provider and support history. Exports cover module data only. Provide a secure, scoped copy to the verified requester and exclude third-party information. For correction, confirm the affected record before editing. Escalate restrictions, objections, legal holds and contested decisions to the operator and counsel.
5. Prefer self-service account deletion with current password and explicit confirmation. For an assisted closure, document the request, verified identity, scope and authorization, verify the deployment and backup, then use the existing close-account command only for the confirmed account. Check the deleted user's rows and sessions are gone and other accounts are intact. Handle external provider erasure separately and prevent restored backups from reactivating closed accounts.
6. Send the outcome, any lawful limits and review instructions to the verified requester. Record completion, responsible person and proof of delivery. Log appeals separately for reconsideration. Retain the minimum evidence needed under a counsel-approved schedule and remove unnecessary attachments.

## Controls and retention

- App dashboard access requires a verified account matching ADMIN_EMAIL, a database grant and administrator mode for that login. User mode and ordinary accounts must not access either admin endpoint. Revoke grants and review active sessions when access changes. Review hosting, email, database and GitHub permissions separately.
- Dashboard events include named interactions, estimated foreground time, status, route and error location. Limit access to support and reliability work. Do not place form contents, message bodies, credentials or tokenized URLs in support logs. Record privileged investigations privately with purpose and case ID.
- The dashboard queries a 30-day window. Each recorded event has a 1-in-64 chance to trigger removal of up to 500 older events. Linked failures cascade. Low traffic can delay removal. Check the oldest record regularly and escalate a backlog. Account deletion also removes linked activity. Anonymous records are not linked to that deletion.
- Authentication expiry is distinct from physical erasure. Confirm actual backup expiration, provider retention, support record retention and deletion after recovery separately. No universal 30-day erasure guarantee is established.

## Arbitration and legal review

Accept arbitration opt-outs through the published contact. Keep the original receipt time, exact terms version, acceptance date and opt-out decision in restricted records. Confirm receipt and review later disputes against this register. Escalate disputed timing or mail failures to counsel.

For an optional legal review, give qualified counsel the exact proposed terms and privacy versions, all acceptance screens, provider list, retention behavior and opt-out process. Ask for written review of operator identity, applicable jurisdictions, notice, fees, small claims, non-waivable remedies, class waiver, opt-out timing and treatment of existing users. Review the [AAA consumer rules and fees](https://www.adr.org/rules-forms-and-fees/consumer/) and [clause registry](https://adr.org/industries/consumer/) with counsel. Keep the signed decision and any registry acknowledgment privately. This runbook does not certify legal compliance or counsel approval.

## Agreement evidence · candidate happi-6

Administrator mode → Consent history. Search by exact email and compare receipt IDs, times and closure dates. Never treat an email match, IP or fingerprint as proof of identity. Password submissions precede verification and may include abandoned, failed delivery or repeated requests. Legacy records show the account email at migration and original acceptance time. Earlier IP, method and device details cannot be reconstructed. Keep versioned policy text and deployment settings in restricted release records.

- Proposed local settings CONSENT_YEARS=4 for dispute evidence and CONSENT_DEVICE_YEARS=4 for disputed submission attribution. The latter can be shortened independently. Both periods run from closure and are fixed on closure. [California Courts](https://selfhelp.courts.ca.gov/civil-lawsuit/breach-contract) describes a general four-year written contract deadline running from breach. It does not prescribe these periods. Before deployment document owner review of necessity, unverified account cleanup, US state differences, pending disputes and earlier deletion requests. Preserve relevant evidence separately under authorized holds before expiry. Version policy changes with setting changes.
- TRUST_EDGE_IP=1 reads validated X-Real-IP only. Default disabled. On Railway, IP stays unavailable until explicitly enabled. Verify the [Railway edge](https://docs.railway.com/networking/public-networking/specs-and-limits) overwrites client input and prevents direct access before enabling. Else use direct peer mode only on direct connections. The fingerprint depends on a first-party cookie, account ID, browser and OS family and server signing key. Resets and key rotations can change it.
- Back up and verify storage, pause writes and run migrations/002_consent_receipts.sql once in a transaction before switching revisions. Compare counts with policy_acceptances before commit. In case of failure roll back before resuming writes. After commit keep the additive table on code rollback and reconcile missed acceptances and closure handling before reopening writes. Never drop live evidence. Local PostgreSQL 17 migration and transaction rollback verified with synthetic rows on December 14, 2026.
- Schedule flask --app app purge-consent daily and monitor its exit code and expired row counts. Retry failures immediately. Activity cleanup also purges in batches. Expired fields are excluded from the admin view even before physical cleanup. Verify hosted scheduling, backups and purge separately. No hosted migration or schedule configured by this edit.
