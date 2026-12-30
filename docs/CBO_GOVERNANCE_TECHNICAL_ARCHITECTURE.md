# OpenKundi CBO Governance Technical Architecture

**Status:** Design implemented incrementally through Blocks 18–19; remaining API and policy gaps are listed below.

**Related documents:**

- [CBO Governance Architecture](CBO_GOVERNANCE_DESIGN.md)
- [CBO Governance Policies](CBO_GOVERNANCE_POLICIES.md)
- [Authorization](AUTHORIZATION.md)
- [Database Design](DATABASE_DESIGN.md)
- [API Architecture](API_ARCHITECTURE.md)

This document translates approved CBO governance requirements into one technical architecture. It does not activate proposed permissions, create database objects or implement API routes.

## 1. Design principles

1. Use existing tenant, governance, meeting and audit foundations before adding entities.
2. Keep governance authority separate from administrative RBAC.
3. Every tenant-owned governance record includes `organization_id`.
4. Every tenant relationship uses composite organization/record foreign keys where parent and child are organization-owned.
5. Use PostgreSQL transactions and row locks for state transitions and concurrent voting.
6. Capture immutable eligibility and policy snapshots before quorum or voting.
7. Preserve approved history through append-only records and supersession references.
8. Keep individual choices confidential for secret ballots.
9. Emit governance audit events transactionally with state changes.
10. Implement proposed governance permissions only after the permission contract is approved.

## 2. Architecture boundaries

### 2.1 Backend module boundaries

The implementation should use distinct services:

| Service | Responsibility |
|---|---|
| Governance structure service | Structures, bodies, positions, terms and governance configuration |
| Leadership service | Elections, proposals, appointments, removals, succession and vacancies |
| Meeting service | Meeting lifecycle, agenda, publication and minutes |
| Attendance and quorum service | Participants, attendance snapshots and quorum evaluation |
| Motion and discussion service | Motions, amendments, discussion and deferral |
| Voting service | Eligibility, ballot opening, casts, closure and result evaluation |
| Resolution service | Resolution numbering, approval, supersession and reversal |
| Action service | Assignment, progress, evidence, verification and closure |
| Governance notification adapter | Governance notification creation and delivery |
| Governance audit adapter | Existing audit event and change recording |

Route handlers must remain thin. They should validate request shape, establish organization context and delegate state transitions to services.

### 2.2 Shared dependencies

- Existing authentication session dependencies.
- Existing active organization context dependency.
- Existing organization RLS context functions.
- Existing `require_permission()` dependency.
- Existing audit event model and append-only infrastructure.
- Existing notification model and delivery infrastructure.
- Existing member and member-account models.
- Existing document references for supporting records.

## 3. Existing database mapping

### 3.1 Reusable table mapping

| Existing table | Governance use | Required treatment |
|---|---|---|
| `organizations` | Tenant root | Reuse unchanged |
| `organization_memberships` | Account membership and governance participant identity | Reuse with active-status checks |
| `members` | CBO member record without login account | Reuse for office holders, attendance and voting eligibility |
| `member_accounts` | Optional account-to-member link | Reuse to resolve user identity |
| `member_status_history` | Member lifecycle evidence | Reuse without changing membership status for term expiry |
| `governance_structures` | Configurable governance model | Add composite relationship integrity and policy references |
| `governance_bodies` | Boards, committees and assemblies | Extend only through approved fields or policy links |
| `governance_positions` | Configurable office names | Reuse without granting permissions |
| `governance_terms` | Term start/end and lifecycle | Add approval, source decision and appointment references if approved |
| `governance_assignments` | Office-holder assignment | Extend status and decision references; keep membership/member alternatives explicit |
| `governance_assignment_history` | Appointment/removal history | Extend to retain complete reason and source evidence |
| `governance_body_memberships` | Committee or assembly membership | Reuse for body eligibility and attendance |
| `meetings` | Meeting lifecycle | Add body, type, purpose, location/method and organizer references |
| `meeting_agenda_items` | Ordered agenda | Add lifecycle, presenter, intended outcome and revision support |
| `meeting_participants` | Invitations and participation identity | Extend states and add response/apology metadata where needed |
| `meeting_attendance` | Attendance record | Replace boolean-only semantics with explicit state plus correction history |
| `meeting_minutes` | Draft and approved minutes | Add approval, publication and supersession relationships |
| `meeting_resolutions` | Resolution record | Add motion, vote, quorum, numbering and supersession references |
| `meeting_action_items` | Action accountability | Add assignee member/account support, progress, evidence and verification |
| `audit_events` | Governance audit records | Reuse; no free-form secret or ballot choices |
| `audit_event_changes` | Field-level governance corrections | Reuse for supersession and corrections |
| `notifications` | In-app governance notifications | Reuse |
| `notification_deliveries` | Notification delivery status | Reuse |
| `notification_preferences` | Organization/channel settings | Reuse |
| `documents` / `document_versions` | Supporting documents and approved evidence | Reuse rather than storing governance binaries in PostgreSQL |
| `policies` / `policy_versions` | Governance rules and constitution-derived configuration | Reuse only for versioned governance policy content |

### 3.2 Missing entities

The following entities are required to implement the approved workflows and are absent or incomplete from the current governance and meeting models:

| Proposed entity | Purpose | Relationship |
|---|---|---|
| `governance_policy_rules` | Versioned quorum, voting, proxy and leadership rules | Organization-owned |
| `governance_appointment_requests` | Proposed/approved leadership/election requests | Links position, term, person and source decision |
| `governance_appointment_history` | Complete appointment event details | Links assignment and source decision |
| `governance_vacancies` | Vacancy and acting-office state | Links position/body and optional predecessor |
| `meeting_revisions` | Meeting amendments and finalization history | Links meeting |
| `agenda_revisions` | Agenda revisions and approval history | Links agenda items or meeting |
| `meeting_attendance_history` | Original and corrected attendance states | Links attendance and participant |
| `quorum_rules` | Organization meeting quorum configuration | Links organization and optional meeting type/body |
| `quorum_evaluations` | Eligibility snapshot and quorum result | Links meeting and rule version |
| `motion_records` | Separate motion identity and lifecycle | Links meeting and agenda item |
| `motion_amendments` | Amendment history | Links motion |
| `motion_discussions` | Discussion records | Links motion and participant |
| `eligible_voter_snapshots` | Frozen eligibility population | Links vote or meeting |
| `vote_sessions` | A configured ballot instance | Links motion and voting rule |
| `vote_rule_versions` | Frozen voting configuration | Links vote session and organization |
| `ballot_records` | Individual cast record | Links vote session and eligible voter, with secret choice separation |
| `vote_results` | Closure, counts and result explanation | Links vote session |
| `vote_corrections` | Auditable vote and re-vote history | Links ballot or vote session |
| `resolution_history` | Approved, amended, reversed and superseded resolution versions | Links resolution |
| `resolution_approvals` | Approver, evidence and timestamp | Links resolution |
| `action_progress_updates` | Progress history | Links action item |
| `action_evidence` | Completion evidence references | Links action item and document or text |
| `action_verifications` | Completion approval or rejection | Links action and reviewer |

These are design entities only. None is approved for implementation until its contract and migration are separately authorized.

## 4. Data architecture

### 4.1 Common conventions

All organization-owned entities use:

- Application-generated UUID primary key.
- Mandatory `organization_id` with a foreign key to `organizations(id)`.
- Unique `(organization_id, id)` constraint.
- Composite foreign keys from tenant children to tenant parents.
- `TIMESTAMPTZ` for absolute timestamps.
- `DATE` for office-term and due dates.
- `created_at` and `updated_at` timestamps.
- Explicit lifecycle status.
- Immutable or append-only history for approved records.

Never accept `organization_id`, parent IDs, actor IDs or permission lists as authorization authority. Validate all path IDs against the transaction organization context.

### 4.2 Governance structures

**Reused entities**

- `governance_structures`
- `governance_bodies`
- `governance_positions`
- `governance_terms`
- `governance_body_memberships`

**Required fields**

| Entity | Key fields |
|---|---|
| Governance structure | `organization_id`, `name`, `description`, `status`, `constitution_reference_id`, `active_version_id` |
| Governance body | `organization_id`, `structure_id`, `name`, `body_type`, `status`, `meeting_type_defaults` |
| Governance position | `organization_id`, `structure_id`, `name`, `position_type`, `status`, `appointment_rule_id` |
| Governance term | `organization_id`, `position_id`, `term_number`, `starts_on`, `ends_on`, `status`, `source_decision_id` |
| Body membership | `organization_id`, `body_id`, `membership_id`, `member_id`, `status`, `started_at`, `ended_at` |

**Relationships**

- `structure -> body`, one-to-many.
- `structure -> position`, one-to-many.
- `position -> term`, one-to-many.
- `position -> assignment`, one-to-many.
- `body -> body member`, one-to-many.
- `body -> meeting`, one-to-many.

**Constraints**

- Body, position and structure names unique within `(organization_id, parent)`.
- Term end must be on or after term start.
- A body membership must refer to one of `membership_id` or `member_id`, with the chosen relation matching the tenant.
- An assignment must refer to the same organization as its position and person.
- A person may hold multiple governance assignments only if overlapping terms are permitted.

**Retention**

Structures and terms remain historical. Archiving changes future eligibility and does not rewrite previous meetings or assignments.

### 4.3 Leadership and term lifecycle

**Reused entities**

- `governance_assignments`
- `governance_assignment_history`
- `governance_terms`

**Required missing fields**

Leadership state models need:

- `assignment_type`: elected, appointed, acting, interim or reappointed.
- `state`: draft, proposed, approved, scheduled, active, suspended, resigned, removed, expired or replaced.
- `effective_at` and `ended_at`.
- `reason_code` and optional structured reason.
- `source_type` and `source_decision_id`.
- `initiated_by`, `approved_by`.
- `approval_event_id`.
- `acting_scope` and `acting_expires_at`.

`governance_assignment_history` must remain append-only and include previous and next state, source decision, actor and timestamp.

**Indexes**

- `(organization_id, position_id, status, effective_at)`.
- `(organization_id, member_id, status)`.
- `(organization_id, membership_id, status)`.
- `(organization_id, ends_at)` for scheduled expiry.
- `(organization_id, source_decision_id)`.

**Constraints**

- Exactly one account membership or CBO member identity is required for each assignment type.
- If a membership exists, the member/account relation must belong to the same tenant.
- Approved assignments cannot be overwritten directly.
- Acting assignments require an expiry.
- Term expiry must not change `organization_memberships.status` or `members.status`.

### 4.4 Meeting data

**Reused**

- `meetings`
- `meeting_agenda_items`
- `meeting_participants`
- `meeting_attendance`
- `meeting_minutes`
- `meeting_resolutions`
- `meeting_action_items`

**Required fields**

| Entity | Key fields |
|---|---|
| Meeting | `body_id`, `meeting_type`, `purpose`, `starts_at`, `ends_at`, `timezone`, `location`, `meeting_method`, `organizer_user_id`, `chair_participant_id`, `secretary_participant_id`, `status`, `published_at`, `cancel_reason` |
| Agenda item | `revision_id`, `position`, `title`, `description`, `presenter`, `item_type`, `intended_outcome`, `supporting_document_ids`, `status` |
| Participant | `member_id`, `membership_id`, `user_id`, `participant_type`, `invitation_status`, `response_at`, `apology_text` |
| Attendance | `participant_id`, `attendance_state`, `present`, `proxy_id`, `check_in_at`, `check_out_at`, `recorded_by`, `recorded_at` |
| Minutes | `revision_id`, `content_ref`, `status`, `submitted_by`, `submitted_at`, `approved_by`, `approved_at`, `published_at`, `supersedes_id` |
| Resolution | `motion_id`, `vote_result_id`, `quorum_evaluation_id`, `title`, `content`, `resolution_number`, `status`, `approved_by`, `approved_at`, `supersedes_id` |
| Action item | `meeting_id`, `resolution_id`, `assignee_user_id`, `assignee_member_id`, `status`, `due_date`, `evidence_requirement`, `completed_at`, `verified_by` |

**Indexes**

- `(organization_id, body_id, starts_at)`.
- `(organization_id, status, starts_at)`.
- `(organization_id, meeting_id, position)`.
- `(organization_id, participant_id, status)`.
- `(organization_id, motion_id, status)`.
- `(organization_id, resolution_number)` unique only if numbering is enabled.
- `(organization_id, assignee_user_id, status, due_date)`.
- `(organization_id, assignee_member_id, status, due_date)`.

**Retention**

- Meetings, agendas and attendance remain historical after closure.
- Draft records may be deleted only while explicitly disposable.
- Approved minutes and resolutions remain retrievable through supersession.
- Action evidence is retained according to organization retention policy.

### 4.5 Quorum and eligibility

`quorum_rules` stores versioned, organization-owned configuration.

Required fields:

- Rule name and meeting type/body applicability.
- Eligibility source.
- Cutoff or snapshot behavior.
- Minimum count and/or percentage.
- Required offices.
- Proxy inclusion.
- Apology inclusion.
- Remote participation inclusion.
- Quorum loss behavior.
- Status and effective period.

`quorum_evaluations` stores:

- Meeting ID.
- Rule ID and rule version.
- Eligibility population count.
- Present or qualifying count.
- Proxy count.
- Required count/percentage.
- Outcome.
- Evaluation timestamp.
- Evaluator actor.

Every evaluation and attendance change is append-only enough to explain historical quorum results. An attendance correction creates a new evaluation or superseding correction record.

### 4.6 Motions, discussions and amendments

`motion_records` and supporting entities should store:

- Meeting, agenda item and proposer.
- Exact motion text.
- Supporting documents.
- Proposer and seconder, if configured.
- Submission and withdrawal timestamps.
- Amendment and deferral state.
- Discussion state.
- Required vote rule.

Motion text may be revised before closure by an amendment record. Adoption requires the exact finalized text used for voting.

### 4.7 Voting

**Separation of ballot confidentiality**

Use separate tables or projections:

- `vote_sessions` stores public ballot configuration and lifecycle.
- `eligible_voter_snapshots` stores server-derived eligibility.
- `ballot_records` stores the identity and private choice in a restricted storage model.
- `vote_results` stores aggregate counts and outcome.
- `vote_corrections` stores changes and re-votes.

For secret ballots:

- The public API must not return individual voter/choice joins.
- Auditor access must not expose individual choices.
- Audit events must record ballot submission and correction without choice data.
- Database access must use a restricted database role or application service that can aggregate ballots while regular governance queries cannot read individual secret choices.
- The choice column or storage representation must use application-approved encryption or database protections if the approved security design requires it.

For open or recorded votes:

- Individual choices may be visible only to roles permitted by the voting rule.
- API output must omit restricted choices until vote closure or publication if configured.

**Vote session fields**

- Motion.
- Rule and rule version.
- Eligibility snapshot.
- Quorum evaluation.
- Method.
- Secrecy mode.
- Open and close timestamps.
- Deadline.
- State.
- Closure actor.
- Outcome.

**Concurrent casting**

- One eligible vote record per `(organization_id, vote_session_id, voter_id)`.
- Use a PostgreSQL advisory or row lock on the vote session before casting.
- Check session state and deadline inside the transaction.
- Insert or update one ballot according to the correction policy.
- Aggregate and close under one transaction with an atomic state change.
- Reject duplicate vote casts with a conflict response.

**Vote results**

Store:

- For, against and abstain counts.
- Invalid and excluded counts.
- Eligible population count.
- Denominator and threshold formula.
- Rule version.
- Outcome.
- Tie flag.
- Closure time.
- Result explanation.

### 4.8 Resolutions

Required fields:

- Meeting.
- Motion.
- Vote result.
- Quorum evaluation.
- Title and exact text.
- Resolution number.
- Status.
- Approval authority.
- Approver.
- Approval timestamp.
- Publication state.
- Supersedes and reversal references.

Resolution approval and supersession must be transactionally linked to the source vote and quorum evidence. Direct edits or deletes are not allowed after approval.

### 4.9 Actions

The existing `meeting_action_items.assignee_user_id` is insufficient for CBO members without accounts. Future data should support both:

- `assignee_user_id`.
- `assignee_member_id`.
- Optional team or committee identifier.

Exactly one accountable assignee is recommended for routine actions. Teams may be a separate future relationship.

Required missing records:

- `action_progress_updates`.
- `action_evidence`.
- `action_verifications`.

Evidence requirements are organization-configurable and can be one of:

- Text statement.
- Document reference.
- External reference.
- Reviewer confirmation.
- None.

No formal evidence or attachment should be required for ordinary actions unless the organization's policy requires it.

## 5. API architecture

The API remains REST, JSON and organization-scoped under `/api/v1`.

All mutating browser operations require:

- Active authenticated session.
- Active organization membership where required.
- Session-bound CSRF token.
- Organization-scoped permission dependency.
- Server-derived actor and organization context.
- Idempotency for retry-sensitive operations.

Standard error responses must use the existing envelope:

- `400 BadRequest`: invalid state transition or malformed relation.
- `401 Unauthenticated`: missing or inactive session.
- `403 Forbidden`: missing permission or prohibited governance authority.
- `404 NotFound`: scoped resource not found.
- `409 Conflict`: duplicate state, overlap or concurrent action conflict.
- `422 Validation`: schema or policy validation failure.
- `429 RateLimited`: abuse-sensitive operation.

### 5.1 Governance structures

| Method | Path | Purpose | Proposed permission |
|---|---|---|---|
| `GET` | `/organizations/{organizationId}/governance/structures` | List structures | `governance:read` |
| `POST` | `/organizations/{organizationId}/governance/structures` | Create draft structure | `governance:update` |
| `GET` | `/organizations/{organizationId}/governance/structures/{structureId}` | Get structure | `governance:read` |
| `PATCH` | `/organizations/{organizationId}/governance/structures/{structureId}` | Revise draft or organization-approved structure | `governance:update` |
| `POST` | `/.../structures/{structureId}/activate` | Activate structure | `governance:update` |
| `POST` | `/.../structures/{structureId}/archive` | Archive structure | `governance:update` |
| `GET` | `/.../structures/{structureId}/bodies` | List governance bodies | `governance:read` |
| `POST` | `/.../structures/{structureId}/bodies` | Create body | `governance:update` |
| `PATCH` | `/.../bodies/{bodyId}` | Update body | `governance:update` |
| `GET` | `/.../bodies/{bodyId}/members` | List body members | `governance:read` |
| `PUT` | `/.../bodies/{bodyId}/members` | Replace active body members | `governance:update` |
| `GET` | `/.../structures/{structureId}/positions` | List positions | `governance:read` |
| `POST` | `/.../structures/{structureId}/positions` | Create position | `governance:update` |
| `PATCH` | `/.../positions/{positionId}` | Update position | `governance:update` |

All proposed paths require contract approval before OpenAPI or implementation changes.

### 5.2 Leadership

| Method | Path | Purpose | Proposed permission |
|---|---|---|---|
| `GET` | `/governance/positions/{positionId}/terms` | List historical and future terms | `governance:read` |
| `POST` | `/governance/positions/{positionId}/terms` | Schedule term | `governance:terms:manage` |
| `GET` | `/governance/positions/{positionId}/assignments` | List leadership assignments | `governance:read` |
| `POST` | `/governance/positions/{positionId}/assignments` | Propose appointment | `governance:leadership:propose` |
| `POST` | `/.../assignments/{assignmentId}/approve` | Approve or reject | `governance:leadership:approve` |
| `POST` | `/.../assignments/{assignmentId}/activate` | Activate approved assignment | `governance:leadership:approve` |
| `POST` | `/.../assignments/{assignmentId}/resign` | Submit resignation | `governance:leadership:propose` or assignee action |
| `POST` | `/.../assignments/{assignmentId}/suspend` | Suspend under policy | `governance:leadership:approve` |
| `POST` | `/.../assignments/{assignmentId}/reinstate` | Reinstate suspended holder | `governance:leadership:approve` |
| `POST` | `/.../assignments/{assignmentId}/remove` | Request removal | `governance:leadership:propose` |
| `POST` | `/.../removal-requests/{requestId}/approve` | Approve or reject removal | `governance:leadership:approve` |
| `POST` | `/governance/positions/{positionId}/acting` | Create acting assignment | `governance:leadership:approve` |

Appointment and removal requests must not expose pending private evidence to unauthorized users.

### 5.3 Meetings

| Method | Path | Proposed permission |
|---|---|---|
| `GET /organizations/{organizationId}/meetings` | `meetings:read` |
| `POST /organizations/{organizationId}/meetings` | `meetings:create` |
| `GET /.../meetings/{meetingId}` | `meetings:read` |
| `PATCH /.../meetings/{meetingId}` | `meetings:update` |
| `POST /.../meetings/{meetingId}/convene` | `meetings:update` |
| `POST /.../meetings/{meetingId}/close` | `meetings:update` |
| `POST /.../meetings/{meetingId}/cancel` | `meetings:update` |
| `PUT /.../meetings/{meetingId}/agenda` | `meetings:update` |
| `POST /.../meetings/{meetingId}/agenda/finalize` | `meetings:update` |
| `PUT /.../meetings/{meetingId}/participants` | `meetings:update` |
| `PUT /.../meetings/{meetingId}/attendance` | `meetings:attendance:update` |
| `POST /.../meetings/{meetingId}/attendance-corrections` | `meetings:attendance:update` |
| `POST /.../meetings/{meetingId}/quorum/evaluate` | `meetings:quorum:assess` |
| `PUT /.../meetings/{meetingId}/minutes` | `meetings:minutes:update` |
| `POST /.../meetings/{meetingId}/minutes/{revisionId}/submit` | `meetings:minutes:update` |
| `POST /.../minutes/{revisionId}/approve` | `meetings:minutes:approve` |
| `POST /.../minutes/{revisionId}/publish` | `meetings:minutes:approve` |

### 5.4 Motions and voting

| Method | Path | Proposed permission |
|---|---|---|
| `POST /meetings/{meetingId}/motions` | `meetings:motions:create` |
| `PATCH /motions/{motionId}` | `meetings:motions:create` |
| `POST /motions/{motionId}/withdraw` | `meetings:motions:create` |
| `POST /motions/{motionId}/discussion` | Meeting participant; no decision authority |
| `POST /motions/{motionId}/amendments` | `meetings:motions:create` |
| `POST /motions/{motionId}/vote-sessions` | `meetings:votes:open` |
| `GET /vote-sessions/{sessionId}` | Eligible participant or authorized reader |
| `POST /vote-sessions/{sessionId}/ballots` | `meetings:votes:cast` |
| `PATCH /ballots/{ballotId}` | Only before close according to voting rule |
| `POST /vote-sessions/{sessionId}/close` | `meetings:votes:close` |
| `GET /vote-sessions/{sessionId}/result` | Published or authorized result |

Opening and closing a vote must verify quorum and motion state in the same transaction. Ballot casting must verify the frozen eligibility snapshot and deadline.

### 5.5 Resolutions

| Method | Path | Proposed permission |
|---|---|---|
| `POST /meetings/{meetingId}/resolutions` | `meetings:resolutions:approve` |
| `GET /resolutions/{resolutionId}` | `governance:read` or publication authorization |
| `POST /resolutions/{resolutionId}/approve` | `meetings:resolutions:approve` |
| `POST /resolutions/{resolutionId}/reject` | `meetings:resolutions:approve` |
| `POST /resolutions/{resolutionId}/supersede` | `governance:record:amend` and resolution approval |
| `POST /resolutions/{resolutionId}/reverse` | `governance:record:amend` and resolution approval |

### 5.6 Actions

| Method | Path | Proposed permission |
|---|---|---|
| `GET /organizations/{organizationId}/actions` | `actions:read` |
| `POST /meetings/{meetingId}/actions` | `actions:assign` |
| `POST /resolutions/{resolutionId}/actions` | `actions:assign` |
| `GET /actions/{actionId}` | `actions:read` |
| `PATCH /actions/{actionId}` | `actions:update` |
| `POST /actions/{actionId}/progress` | `actions:update` |
| `POST /actions/{actionId}/evidence` | `actions:update` |
| `POST /actions/{actionId}/verify` | `actions:verify` |
| `POST /actions/{actionId}/reopen` | `actions:verify` |
| `POST /actions/{actionId}/cancel` | `actions:assign` or `actions:verify` |

## 6. Request and response schemas

The OpenAPI contract must add explicit schemas instead of generic data objects. Proposed schema families:

### Governance

- `GovernanceStructureCreateRequest`
- `GovernanceStructureUpdateRequest`
- `GovernanceBodyRequest`
- `GovernanceBodyMembershipRequest`
- `GovernancePositionRequest`
- `GovernanceTermRequest`
- `GovernanceStructureResponse`
- `GovernanceAssignmentRequest`
- `GovernanceAssignmentDecisionRequest`
- `GovernanceAssignmentResponse`
- `GovernanceHistoryResponse`

### Meetings

- `MeetingCreateRequest`
- `MeetingUpdateRequest`
- `AgendaReplaceRequest`
- `ParticipantReplaceRequest`
- `AttendanceCorrectionRequest`
- `QuorumEvaluationRequest`
- `MinutesSubmitRequest`
- `MinutesApprovalRequest`
- `MeetingResponse`
- `AttendanceResponse`
- `QuorumEvaluationResponse`

### Motions and voting

- `MotionCreateRequest`
- `MotionAmendmentRequest`
- `MotionDiscussionRequest`
- `VoteSessionCreateRequest`
- `BallotRequest`
- `BallotCorrectionRequest`
- `VoteSessionResponse`
- `VoteResultResponse`

For secret ballots, `VoteSessionResponse` must never include the voter/choice join. Individual ballot responses must show only the current authenticated voter's choice when permitted, or only submission status.

### Resolutions and actions

- `ResolutionCreateRequest`
- `ResolutionDecisionRequest`
- `ResolutionSupersessionRequest`
- `ActionCreateRequest`
- `ActionProgressRequest`
- `ActionEvidenceRequest`
- `ActionVerificationRequest`
- `ActionResponse`

## 7. Permission-to-operation mapping

The following proposed permissions remain outside the active catalogue.

| Operation | Proposed permission(s) |
|---|---|
| Read governance structures and history | `governance:read` |
| Configure structures, bodies or positions | `governance:update` |
| Propose leadership appointment/removal | `governance:leadership:propose` |
| Approve leadership appointment/removal | `governance:leadership:approve` |
| Schedule or renew terms | `governance:terms:manage` |
| Amend approved governance record | `governance:record:amend` |
| Read meetings and approved outputs | `meetings:read` |
| Schedule or cancel meetings | `meetings:create` |
| Amend meeting or agenda | `meetings:update` |
| Record attendance and corrections | `meetings:attendance:update` |
| Evaluate or reassess quorum | `meetings:quorum:assess` |
| Submit or amend motions | `meetings:motions:create` |
| Open ballots | `meetings:votes:open` |
| Cast eligible ballots | `meetings:votes:cast` |
| Close and evaluate ballots | `meetings:votes:close` |
| Submit draft minutes | `meetings:minutes:update` |
| Approve/publish minutes | `meetings:minutes:approve` |
| Approve/adopt/supersede resolutions | `meetings:resolutions:approve` |
| Read actions | `actions:read` |
| Assign actions | `actions:assign` |
| Update progress/evidence | `actions:update` |
| Verify or reopen completion | `actions:verify` |

Governance positions must never automatically satisfy these permissions. Membership in a committee must not substitute for a server-side governance permission unless a separately approved policy and role mapping adds it explicitly.

## 8. Workflow architecture

### 8.1 Leadership appointment

```mermaid
sequenceDiagram
    actor Initiator
    participant API
    participant LeaderService
    participant DB
    actor Approver
    actor Appointee

    Initiator->>API: Propose appointment
    API->>LeaderService: Validate member and position
    LeaderService->>DB: Create proposal and audit event transaction
    Approver->>API: Approve appointment
    API->>LeaderService: Validate approver and source decision
    LeaderService->>DB: Lock position/assignment; approve and schedule
    DB->>LeaderService: Effective assignment
    LeaderService-->>Appointee: Notification
```

Transaction boundaries:

1. Validate active position and member identity.
2. Lock the position or existing active assignments.
3. Create proposal and audit event.
4. Approve or reject only when the configured authority passes.
5. On activation, insert assignment and append history.
6. Commit notification creation with the state change.

Concurrent replacement requests must lock the position or assignment to prevent two simultaneous active holders when overlap is prohibited.

### 8.2 Leadership removal and succession

One transaction should validate the removal request, source decision and approver, then:

- Lock the active assignment.
- End or suspend the assignment.
- Append history.
- Create or link the vacancy.
- Schedule acting or successor assignment only if separately approved.
- Emit audit and notification events.

Term expiry can be processed through a scheduled idempotent job. The job must re-check the current term and assignment before changing state, because multiple job executions must not create duplicate vacancies or history.

### 8.3 Meeting lifecycle

Meeting mutations use a service transaction:

- Lock meeting or no-op if state has not changed.
- Validate transition.
- Update meeting and agenda revisions.
- Append audit event.
- Create notifications for changed invitations or lifecycle state.

Meeting closure must freeze the agenda and eligibility snapshot where policy requires. Publishing minutes is a separate approval transaction.

### 8.4 Quorum

Quorum evaluation must:

1. Lock the meeting or quorum evaluation key.
2. Reuse or create the frozen eligibility snapshot.
3. Resolve the versioned quorum rule.
4. Read verified attendance and proxy records.
5. Record the evaluation and audit event atomically.

Quorum-dependent operations must re-check the latest quorum evaluation or re-evaluate inside the vote-opening transaction. Attendance correction must invalidate or supersede the prior quorum result and record the recalculation.

### 8.5 Motion and voting

The voting service is the only authorized component that may create ballot sessions or cast results.

For ballot opening:

1. Lock meeting and motion.
2. Verify meeting state and quorum.
3. Resolve voting rule version.
4. Freeze eligible voter snapshot.
5. Create vote session.
6. Append audit event.

For casting:

1. Lock vote session.
2. Verify open state and deadline.
3. Verify eligible voter snapshot.
4. Insert or update ballot according to policy.
5. Append a restricted audit event.

For closing:

1. Lock vote session and motion.
2. Verify operator permission and close state.
3. Aggregate valid ballots inside the transaction.
4. Evaluate result with the exact rule formula.
5. Record aggregate result.
6. Update motion state.
7. Append audit event.

Use database unique constraints and row locks to prevent duplicate or concurrent casts.

### 8.6 Resolution

Resolution approval requires:

- Closed motion.
- Closed vote session.
- Existing quorum evaluation.
- Exact vote result.
- Required resolution approver.

One transaction should:

- Lock motion and vote result.
- Validate that outcome and quorum satisfy policy.
- Generate or validate resolution number.
- Insert resolution.
- Approve or reject according to authority.
- Append audit and notification records.

Supersession creates a new resolution and sets the previous status to superseded. The original text is retained.

### 8.7 Actions

Action assignment should reference an existing meeting or resolution and validate the assignee's identity.

Progress updates append revisions. Completing evidence:

- Creates evidence or progress record.
- Sets `completed_pending_verification` if verification is required.
- Or closes according to the action policy.

Verification and reopening use separate transactions and require the action verifier permission. Overdue state is derived or updated by an idempotent scheduled job, not by direct UI edits.

## 9. Concurrency and integrity

The backend must use:

- PostgreSQL row locks for meeting, vote session, position and active assignment transitions.
- Unique constraints for one ballot per voter per session.
- State comparisons in update predicates.
- Idempotency keys for retry-sensitive mutations.
- Optimistic version checks for draft editing where row locking is impractical.
- Scheduled jobs that are safe to run multiple times.
- Transaction-scoped RLS context.
- Database constraints for same-tenant relationships.
- Immutable triggers or repository restrictions for approved records.

Conflict responses must not reveal a resource belonging to another organization.

## 10. Security and tenant isolation

### 10.1 RLS

Every governance query uses `SET LOCAL app.current_organization_id` and `SET LOCAL app.current_actor_id` for the transaction.

Tenant tables require RLS policies equivalent to:

```text
organization_id = current_setting('app.current_organization_id', true)::uuid
```

RLS must cover SELECT, INSERT, UPDATE and DELETE according to workflow policy. Normal application pools must not use an RLS-bypassing role.

Composite foreign keys must prevent:

- A meeting from using another organization's body.
- An agenda from using another organization's meeting.
- A motion or resolution from crossing tenants.
- A governance assignment from linking to another organization's member or membership.
- A vote or ballot from referencing another organization's voter or meeting.

### 10.2 Authorization

Every route must combine:

1. Authentication.
2. Active organization membership if the operation requires it.
3. Proposed or existing permission check.
4. Record-state validation.
5. Governance-specific approver eligibility.
6. RLS context.

Governance office titles must not be translated into RBAC permissions. Eligibility for voting or appointment comes from the server-calculated organization policy, not the request payload.

### 10.3 Audit

The existing `audit_events` and `audit_event_changes` models are reusable.

Required minimum audit events:

- Governance structure created, activated or archived.
- Body or position created or changed.
- Term created or ended.
- Appointment proposed, approved, activated, suspended, reinstated or removed.
- Meeting created, amended, convened, closed or cancelled.
- Agenda and attendance revised.
- Quorum snapshot or reassessment.
- Motion submitted or amended.
- Vote session opened or closed.
- Individual ballot event, with no secret choice in metadata.
- Resolution approved, rejected, superseded or reversed.
- Action assigned, progressed, completed, verified or reopened.

Audit events are append-only. No raw credentials, session secrets or secret ballot choices are stored in metadata.

### 10.4 Immutable records

Direct editing or deletion is prohibited for:

- Approved leadership decisions.
- Finalized attendance baseline.
- Approved minutes.
- Closed vote sessions and aggregate results.
- Approved resolutions.
- Approved action completion evidence.

Corrections use a superseding or amendment record, reason, original reference and approval evidence.

## 11. Notifications

Reuse `notifications`, `notification_deliveries` and `notification_preferences`.

### 11.1 Governance events

| Event | Recipient | Required payload |
|---|---|---|
| `governance.appointment.proposed` | Required approvers | Position, effective date, source decision |
| `governance.appointment.approved` | Appointee and governance body | Assignment and term |
| `governance.assignment.suspended` | Holder and approvers | Reason and effective date |
| `governance.assignment.ended` | Holder and governance body | Reason and vacancy status |
| `governance.vacancy.created` | Governance administrators | Position, body and vacancy |
| `meeting.invitation.created` | Participants | Date, meeting, body and response link |
| `meeting.reminder` | Accepted and pending participants | Meeting time and method |
| `meeting.cancelled` | Participants | Reason and replacement status |
| `meeting.agenda.finalized` | Participants | Agenda reference |
| `meeting.quorum.lost` | Chair and meeting administrators | Reassessment and required attendance |
| `meeting.minutes.approved` | Participants and governance readers | Minutes reference |
| `motion.submitted` | Eligible meeting participants | Motion summary |
| `vote.opened` | Eligible voters | Deadline and secrecy mode |
| `vote.closed` | Meeting participants | Published aggregate result |
| `resolution.approved` | Governance body and action owners | Resolution number and text |
| `resolution.superseded` | Interested governance readers | Old/new resolution reference |
| `action.assigned` | Responsible person or team | Due date and source |
| `action.due_soon` | Responsible person | Due date and progress status |
| `action.overdue` | Responsible person and manager | Due date and escalation rule |
| `action.evidence.rejected` | Responsible person | Rejection reason |
| `action.completed_verified` | Meeting owner and governance reader | Completion evidence |

No notification should expose:

- Individual secret ballot choices.
- Unauthorized governance history.
- Another organization's resource ID.
- Raw evidence or private document content.

Notification creation must be transactionally consistent with the state change. Delivery retries may be asynchronous and must be idempotent.

## 12. Frontend requirements

### 12.1 Screens

Future implementation must include:

- Governance overview with current structures and vacancies.
- Governance structure builder.
- Governance body and committee list/detail.
- Position and term list/detail.
- Leadership history and appointment/removal workflow.
- Meeting list and calendar.
- Meeting creation and detail.
- Agenda editor and finalization.
- Participant and invitation manager.
- Attendance and quorum status.
- Draft and approved minutes.
- Motion submission and discussion.
- Ballot casting and open/closed vote result views.
- Resolution register and supersession history.
- Action list and detail.
- Action progress and evidence workflow.
- Governance audit history, subject to `audit:read`.

No generic AI-generated dashboard is required.

### 12.2 Required interactions

- Clear loading, success, empty, permission-denied and failure states.
- Confirm destructive or irreversible lifecycle actions.
- Explain quorum counts and voting calculations in plain language.
- Show secret voting as a separate privacy-safe ballot interaction.
- Prevent direct editing of approved minutes and resolutions.
- Show superseding/amended records instead of silently replacing history.
- Display state transitions and responsible actors.
- Use organization timezone for meeting dates and deadlines.
- Support mobile-first agenda, attendance and action workflows.

### 12.3 Responsive behavior

- Desktop: wide structured tables, timeline and side-detail views.
- Tablet: collapsible sections and compact data tables.
- Mobile: focused step flows, large touch targets and readable long motion text.
- Avoid horizontal scrolling for voting, quorum and action records.

### 12.4 Visual identity

The interface should use OpenKundi's professional, accessible visual language:

- Clear content hierarchy.
- Light mode as the default.
- Visible keyboard focus.
- WCAG 2.2 AA contrast targets.
- Accessible names and error associations.
- Reduced-motion support.

The custom animated OpenKundi loader remains required. It must communicate loading and not imply successful submission.

The full-height right-side notification drawer remains required. It must show governance invitations, approvals, meeting updates, resolutions and action deadlines, support keyboard dismissal and close on outside interaction or Escape.

## 13. Testing architecture

Design validation must include:

- Cross-tenant governance structure access.
- Inactive membership blocking governance operations.
- Governance position not granting RBAC permissions.
- Appointment/removal self-approval prevention.
- Term expiry and vacancy creation.
- Acting-term expiry.
- Quorum snapshot immutability.
- Duplicate attendance rejection.
- Quorum loss after attendance correction.
- Proxy authorization and duplicate proxy rejection.
- Eligibility snapshot correctness.
- Duplicate ballot prevention.
- Ballot deadline and session-state enforcement.
- Secret ballot privacy.
- Concurrent vote closure and casting.
- Tie and re-vote behavior.
- Resolution supersession and original-history preservation.
- Minutes supersession and correction.
- Action evidence rejection and reopening.
- Notification idempotency.
- PostgreSQL RLS and composite foreign-key behavior.

## 14. Recommended implementation sequence

Because the workflow is design-only, the future implementation sequence should be frontend-first as required by the project:

1. **Frontend workflow design**
   - Governance overview.
   - Structure, leadership and meeting screens.
   - Motion, voting, resolution and action states.
2. **API contract**
   - Define exact schemas and proposed permission activation in a separate approval.
   - Update OpenAPI and API architecture.
3. **Backend design**
   - Add structure, leadership, meeting, attendance, motion, vote and action services.
   - Use existing session and organization dependencies.
4. **Database design and migration**
   - Review missing entities and composite constraints.
   - Add migrations only after contract approval.
5. **Frontend/backend integration**
   - Wire real API operations with no mock success state.
6. **Testing**
   - PostgreSQL RLS, state transitions, concurrency and confidentiality tests.
7. **Documentation**
   - Update API, database, authorization, UI and release documentation.

## 15. Outstanding decisions

1. Owner approval of the proposed governance permission identifiers.
2. Final governance data entity names and relationships.
3. Constitution and legal-specific approval authorities.
4. Whether proxy participation is enabled in the initial implementation.
5. Secret ballot storage and key or database access model.
6. Voting tie-breaking, re-voting and appeal procedures.
7. Final quorum snapshot timing and quorum-loss behavior.
8. Resolution numbering format and publication audience.
9. Minutes correction approval and supersession behavior.
10. Action evidence requirements by action type.
11. Expiry notification timing and scheduled-job ownership.
12. Legal retention period for meeting, vote and governance evidence.
13. Whether acting appointments create a separate body membership.
14. Final API paths and schema names.
15. Frontend implementation priority among structures, leadership, meetings and actions.

These decisions require explicit owner or domain-appropriate approval before implementation.

## 16. Block 18 implementation decisions

- Governance-specific permission identifiers remain proposed and inactive. Implemented routes use the existing active catalogue conservatively:
  - structure, meeting, motion, resolution and action administration uses `roles:update`;
  - governance and action reading uses `memberships:read`;
  - ballot casting requires an active organization membership and frozen voter snapshot.
- Proxy participation is disabled in the implemented core. No proxy ballot or proxy quorum treatment is enabled.
- Secret ballot mode prevents aggregate/public routes from exposing individual choices, but the initial implementation stores ballot choices in PostgreSQL and is not yet backed by a dedicated restricted secret-ballot database role or encrypted value store. This remains a security approval item.
- Quorum evaluation uses explicit minimum counts or percentages. The implemented core records one frozen eligible population and qualifying attendance count.
- Vote tie handling does not approve a resolution. Tie results remain `tied`; re-voting requires a separate approved correction workflow.
- Resolution numbering is optional and organization-configurable. The initial API does not enforce a global numbering format.
- Minutes and resolutions require supersession or correction events rather than silent edit/delete operations.
- Action evidence is configurable by evidence type and proportionate to action policy. Completion verification is separate from evidence submission.

## 17. Block 19 frontend integration status

The initial frontend integration uses the actual routes in
`backend/app/modules/governance/routes.py` and the current Pydantic request
schemas. It includes structure and position setup, term and appointment
proposals, meetings, agenda replacement, participant/attendance entry, quorum
evaluation, motion submission, voting setup and ballot participation, resolution
recording, action assignment and evidence submission. Server-returned vote
results are aggregate-only in the frontend. The frontend does not persist
authentication tokens; browser session cookies remain HTTP-only and mutating
requests send the CSRF cookie in `X-CSRF-Token`.

The notification drawer calls `GET /api/v1/me/notifications`. That endpoint is
account-scoped, paginated and filters organization notifications to active
memberships. Mark-read/archive endpoints are not implemented, so the interface
does not offer those actions or claim to update read state. Governance-specific
notifications beyond the existing action-assignment event are not yet emitted.

The initial backend does not provide several read or lifecycle operations
required for complete management screens. In particular, it does not expose
governance-body listing, appointment-request listing/decision UI, meeting detail
and minute history/correction, persisted participant/attendance retrieval,
motion retrieval/amendment history, resolution history, or action-evidence
retrieval and review history. Those screens must not fabricate these records;
the frontend uses only supported operations and displays request results as
returned. Governance-specific permissions remain pending approval and have not
been activated.

Secret-ballot database confidentiality remains unresolved as stated above:
aggregate-only API presentation is not a substitute for restricted storage and
access controls. Before production use of secret ballots, implement and validate
the approved storage/role controls and independent PostgreSQL security tests.
