# OpenKundi CBO Governance Architecture and Workflow Design

**Status:** Implementation-ready product and technical design; not implemented

## Purpose

This document defines the first CBO governance experience for OpenKundi. It connects configurable governance structures, leadership, meetings, motions, voting, resolutions, actions and audit history.

The design preserves:

- Governance positions are separate from administrative RBAC roles.
- A user may hold administrative and governance responsibilities independently.
- Governance decisions must not grant application permissions automatically.
- Auditors receive explicitly scoped, separately controlled access.
- Organization membership and CBO member records remain distinct.
- Every operation is organization-scoped and protected by authentication, authorization and PostgreSQL RLS.

No universal Kenyan CBO legal, quorum, term or voting rule is assumed. Applicable requirements must be validated against adopted organization constitutions and Kenyan CBO requirements before implementation.

## 1. Governance architecture

### 1.1 Core concepts

| Concept | Purpose |
|---|---|
| Governance structure | Organization-defined configuration for a governance model |
| Governance body | Board, committee, subcommittee, assembly or general membership forum |
| Governance position | Named office or responsibility, such as Chairperson or Secretary |
| Governance term | Scheduled or active period for a position |
| Governance assignment | A membership or CBO member assigned to a position or body |
| Meeting | A scheduled or completed instance of organizational decision-making |
| Motion | A proposed decision submitted for discussion and a vote |
| Vote | An individual recorded ballot for a motion |
| Resolution | The approved or rejected official decision record |
| Action item | Accountability record created from a resolution or meeting |

Account membership and CBO member records are participants in governance only when explicitly linked. This allows organizations to record office holders and meeting attendance even where a person does not have a login account.

### 1.2 Flexible governance structures

An organization may configure:

- General membership.
- Executive or management committees.
- Boards or committees.
- Subcommittees.
- Custom positions.
- Multiple governance bodies.
- Person-to-position and person-to-body assignments.
- Terms with configurable start and end dates.
- Organization-approved leadership and meeting policies.

Suggested initial CBO templates may include General Assembly, Executive Committee and Management Committee. These are templates, not universal requirements. Organizations may rename, omit or add bodies and positions.

```mermaid
flowchart TD
    O[Organization] --> GS[Governance structure]
    GS --> GB[Governance body]
    GS --> GP[Governance position]
    GP --> GT[Governance term]
    GP --> GA[Governance assignment]
    GB --> BM[Governance body membership]
    M[Membership or CBO member] --> GA
    M --> BM
    GB --> MT[Meeting]
    MT --> A[Agenda]
    MT --> AT[Attendance]
    MT --> MN[Minutes]
    MN --> R[Resolution]
    R --> AI[Action item]
```

### 1.3 Administrative and governance authority

Administrative authority comes only from organization RBAC permissions. Governance authority comes from a governance assignment or body membership. The system must not infer permissions from:

- Chairperson or Secretary titles.
- Committee membership.
- A governance structure name.
- A historical appointment.
- A meeting organizer field.

An administrator may hold a governance office. An office holder may also hold RBAC roles. One assignment does not imply the other.

## 2. Leadership lifecycle

### 2.1 Establishing structures

Organization administrators or designated governance administrators may:

1. Create a governance structure as draft.
2. Add bodies, positions and terms.
3. Configure the body and position rules where supported.
4. Review and activate the structure.
5. Record the governing decision that authorized the configuration.

Activation should require explicit approval according to the organization's rules. It must not be inferred solely from saving a draft.

### 2.2 Appointment workflow

An appointment record contains:

- Organization.
- Position or body.
- Membership or CBO member identity.
- Term.
- Requested and effective start dates.
- Appointing decision or resolution, where applicable.
- Reason or evidence.
- Initiator and approver.

```mermaid
stateDiagram-v2
    [*] --> Proposed
    Proposed --> Approved: Governance approval
    Proposed --> Rejected: Governance rejection
    Approved --> Active: Effective date reached
    Active --> Ended: Term end or removal
    Active --> Replaced: Replacement approved
    Active --> Expired: Term expires
    Replaced --> [*]
    Ended --> [*]
    Expired --> [*]
    Rejected --> [*]
```

Appointment, removal and replacement should require a recorded governance decision. A direct administrator action may be permitted only if the organization explicitly approves that rule.

### 2.3 Removal and succession

Supported change reasons include:

- Term expiry.
- Resignation.
- Removal by governance decision.
- Disqualification, if legally and organizationally confirmed.
- Death or incapacity.
- Position or body closure.
- Correction through a superseding recorded decision.

The workflow must preserve an append-only history with:

- Previous holder.
- New holder or vacancy.
- Effective date.
- Change reason.
- Source resolution or appointment document.
- Actor and approver.
- Audit timestamp.

Expired terms may:

- Automatically place an assignment in `expired`.
- Create a vacancy.
- Leave an office vacant pending appointment.
- Support a reappointment workflow.

The policy must be organization-configurable. The platform must not assume automatic succession.

## 3. Meeting lifecycle

### 3.1 Meeting types

Meeting types should be configurable by the organization. Proposed reusable types are:

- General membership meeting.
- Executive committee meeting.
- Management committee meeting.
- Board or committee meeting.
- Subcommittee meeting.
- Emergency meeting.
- Special or extraordinary meeting.

Types may differ in invitation rules, quorum rules, voting eligibility and publication requirements. The platform should use configuration and policy records rather than hardcoding a separate workflow for each CBO.

### 3.2 Complete lifecycle

```mermaid
stateDiagram-v2
    [*] --> Draft
    Draft --> Scheduled: Publish schedule
    Scheduled --> InProgress: Convene
    InProgress --> Closed: Close meeting
    Closed --> MinutesSubmitted: Submit minutes
    MinutesSubmitted --> MinutesApproved: Approve minutes
    MinutesApproved --> Published: Publish permitted records
    Scheduled --> Cancelled: Cancel
    InProgress --> Cancelled: Cancel with approval
    Published --> [*]
```

Meeting details include:

- Title and purpose.
- Meeting type.
- Governance body, if applicable.
- Start and end date/time.
- Organization timezone.
- Physical location or meeting method.
- Virtual meeting details.
- Organizer.
- Expected participants.
- Chair, secretary and observer roles.
- Agenda status.
- Publication status.
- Minutes status.
- Cancellation reason.

### 3.3 Agenda

The agenda stores ordered items and:

- Title.
- Presenter.
- Agenda type.
- Supporting documents.
- Intended outcome.
- Time allowance.
- Parent agenda item, if needed.

Draft agenda items may be changed until finalization. After the agenda is finalized, material changes require a correction event or a new agenda revision. The meeting chair may add urgent items only under the organization's rules.

### 3.4 Invitations and notifications

Participants may be:

- CBO members.
- Account holders.
- Guests.
- Existing governance body members.

Participant states are `invited`, `accepted`, `declined`, `pending`, `attended`, `apologized` or `absent`, with organization-appropriate usage.

Notifications should use existing notification infrastructure and user preferences. A member without a login account may receive external communication if an approved channel is configured; that channel must not itself grant platform access.

## 4. Attendance and quorum

### 4.1 Attendance

Attendance is recorded separately from invitation status:

- Present.
- Present with time in/out.
- Absent.
- Apology accepted or pending.
- Excused.
- Proxy, if configured and legally/organizationally approved.

Attendance corrections require the actor, reason and timestamp. Corrections must not erase the original recorded state.

### 4.2 Quorum

Quorum rules must be configurable and versioned. A rule may include:

- Qualifying participant population.
- Minimum present count.
- Minimum percentage.
- Minimum body membership count.
- Minimum general-member count.
- Presence of required offices.
- Whether proxies count.
- Whether apologies count.
- Counted participation at a specific meeting time.
- Quorum start and recheck behavior.

The system should evaluate quorum after recording attendance and show:

- Rule used.
- Required count or percentage.
- Eligible population.
- Current qualifying attendance.
- Result.
- Evaluation time.
- Actor or automated evaluator.

Quorum rules must not silently switch between meeting, body or general-membership eligibility.

Example model:

```text
QuorumRule = minimum of count/percentage, required offices,
              participation type, proxy treatment,
              evaluated_at policy
```

An organization may select one approved rule per meeting type. Changing a rule does not rewrite previous meetings.

## 5. Motions, voting and resolutions

### 5.1 Record distinctions

| Record | Meaning |
|---|---|
| Discussion | Recorded deliberation or question; it is not a decision |
| Motion | Proposed text submitted for consideration |
| Vote | Individual eligible ballot and result |
| Resolution | Official adopted or rejected decision record |
| Follow-up action | Responsibility created from an adopted resolution |

### 5.2 Motion lifecycle

```mermaid
stateDiagram-v2
    [*] --> Draft
    Draft --> Submitted: Submit
    Submitted --> Withdrawn: Withdrawal accepted
    Submitted --> UnderDiscussion: Open discussion
    UnderDiscussion --> Votable: Ballot opens
    UnderDiscussion --> Deferred: Defer
    UnderDiscussion --> Withdrawn: Withdrawal accepted
    Votable --> Closed: Voting closed
    Closed --> Adopted: Resolution approved
    Closed --> Rejected: Resolution rejected
    Deferred --> Submitted: Resubmit or revive
    Adopted --> [*]
    Rejected --> [*]
    Withdrawn --> [*]
```

A motion should capture:

- Meeting and agenda item.
- Title and exact wording.
- Background or supporting information.
- Proposer.
- Seconder, if required.
- Submission time.
- Required voting rule.
- Discussion notes.
- Documents.
- Amendment history.
- Withdrawal or deferral reason.

### 5.3 Voting configuration

Voting rules must be organization-configurable. A rule may define:

- Voting method: show of hands, roll call, secret, electronic, or approved other method.
- Eligibility source: meeting attendees, body membership, general membership or a specific eligible set.
- Quorum or meeting state prerequisite.
- Majority type: simple majority, two-thirds, absolute count or approved custom threshold.
- Whether abstentions count toward quorum.
- Whether abstentions count toward the denominator.
- Casting deadline.
- Whether proxy votes are allowed.
- Whether votes may be changed before closure.
- Tie handling.
- Chairperson tie-break, if approved.
- Required approver or chair confirmation.

The platform must preserve vote eligibility and audit events, while protecting secret votes from exposing ballot choices to unauthorized users.

### 5.4 Recording outcomes

A vote is not a resolution until the applicable voting rule is evaluated and the outcome is recorded. Outcome states include `adopted`, `rejected`, `tied`, `deferred`, `invalid` or `not_voted`, subject to organization policy.

The vote record must include:

- Motion.
- Voting rule version.
- Eligible voter set.
- Opening and closing times.
- Count of for, against and abstaining votes.
- Invalid or excluded vote count.
- Outcome and calculation explanation.
- Ballot secrecy classification.
- Closure actor.

### 5.5 Resolution protection

Approved resolutions are immutable operational records except by an approved correction workflow. Corrections create a superseding resolution or a recorded amendment and preserve:

- Original approved text.
- Corrected text.
- Reason.
- Approval or ratification.
- Timestamp and actor.
- Previous resolution status.

Deletion or silent text replacement is prohibited. Rejected motions should remain for historical record.

## 6. Action tracking and accountability

### 6.1 Action records

Action items may originate from a resolution or approved meeting outcome. An action includes:

- Organization.
- Source meeting.
- Source resolution or agenda item.
- Description.
- Responsible person or team.
- Creator.
- Due date.
- Status.
- Priority.
- Supporting record references.
- Completion evidence.
- Progress updates.
- Overdue state.
- Completion approver, if required.

Supported states:

- `open`
- `accepted`
- `in_progress`
- `blocked`
- `completed`
- `cancelled`
- `overdue`

```mermaid
stateDiagram-v2
    [*] --> Open
    Open --> Accepted
    Accepted --> InProgress
    InProgress --> Blocked
    Blocked --> InProgress
    InProgress --> Completed
    InProgress --> Overdue: Deadline passed
    Overdue --> InProgress
    Open --> Cancelled
    Accepted --> Cancelled
    InProgress --> Cancelled
    Completed --> [*]
    Cancelled --> [*]
```

An action may have comments and progress updates but should not allow silent completion. Completion evidence and an authorized approver may be required according to organization policy.

Overdue actions should be calculated from server state and timezone, not by changing historical status on the first due-date pass.

## 7. Governance authorization matrix

The active Block 14 catalogue remains the starting point:

| Identifier | Existing use |
|---|---|
| `memberships:read` | Resolve linked memberships where needed |
| `memberships:update` | Governance-related membership status only where approved |
| `roles:read` | Review administrative roles without exposing governance authority |
| `roles:update` | Manage administrative custom roles |
| `roles:assign` | Assign administrative roles |
| `audit:read` | Read organization audit events |

The following identifiers are proposed for a future approved contract. They are not active permissions.

| Proposed identifier | Proposed authority | Rationale |
|---|---|---|
| `governance:read` | View governance structures and leadership history | Organizational transparency |
| `governance:update` | Configure structures, bodies and positions | Administrative governance configuration |
| `governance:leadership:appoint` | Initiate or record appointments | Leadership lifecycle |
| `governance:leadership:remove` | Initiate or record removals | Controlled leadership change |
| `governance:leadership:approve` | Approve appointments or removals | Separates initiation from approval |
| `governance:terms:manage` | Configure governance terms | Term lifecycle |
| `meetings:read` | View meetings, agenda and permitted minutes | Existing API proposal |
| `meetings:create` | Schedule meetings | Existing API proposal |
| `meetings:update` | Amend meeting details and agenda | Existing API proposal |
| `meetings:attendance:update` | Record attendance and apologies | Meeting administration |
| `meetings:minutes:update` | Submit, revise or record meeting outputs | Existing API proposal |
| `meetings:minutes:approve` | Approve and publish minutes | Approval separation |
| `meetings:motions:create` | Submit motions | Motion workflow |
| `meetings:votes:open` | Open voting | Meeting administration |
| `meetings:votes:cast` | Cast an eligible vote | Requires voter eligibility |
| `meetings:votes:close` | Close voting and evaluate the outcome | Prevents voter self-closure |
| `meetings:resolutions:approve` | Approve or reject resolutions | Governance approval |
| `actions:read` | View action items | Accountability reporting |
| `actions:assign` | Assign responsibility | Action administration |
| `actions:update` | Update progress or supporting evidence | Responsible actor workflow |
| `actions:complete` | Mark completion evidence | May require approval |

### 7.1 Authority layers

| Operation | System administration | Governance authority | Meeting administration | Participation | Voting | Audit |
|---|---|---|---|---|---|---|
| Configure governance structures | Roles may authorize | Usually approved separately | No | No | No | Audit |
| Appoint leader | Not by title alone | Required | No | No | Possibly by resolution | Audit |
| Remove leader | Not by title alone | Required | No | No | Possibly by resolution | Audit |
| Schedule meeting | No | May authorize | Required | No | No | Audit |
| Record attendance | No | No | Required | Participation data only | No | Audit |
| Submit minutes | No | No | Required | May draft in permitted role | No | Audit |
| Approve minutes | No | May require approval | Separate approval role | No | No | Audit |
| Submit motion | No | No | No | Eligible member | No | Audit |
| Cast vote | No | No | No | No | Required and eligible | Ballot event, not ballot content where secret |
| Adopt resolution | No | Required or configured | May record | No | May close only where separate role permits | Audit |
| Assign action | No | May authorize | Meeting role may do so | No | No | Audit |
| Update action | No | No | No | Responsible assignee | No | Audit |
| Read all audit events | No | No | No | No | No | `audit:read` |

The matrix is not a permission implementation. Final identifiers and approval combinations require owner approval.

### 7.2 Segregation principles

- Governance office does not grant administrative permissions.
- Appointment initiation and approval should be separable.
- Voting closure and vote casting should be separable.
- Minutes submission and approval should be separable.
- Resolution recording and resolution approval should be separable where policy requires.
- A user should not approve their own appointment or resolution where prohibited.
- Governance participation does not create data access beyond meeting or member permissions.

## 8. Main user workflows

### 8.1 Configure governance

1. Authorized official opens Governance Setup.
2. Creates or selects a structure.
3. Configures bodies and positions.
4. Defines terms and quorum or voting rules.
5. Reviews the configuration.
6. Submits or activates according to approved workflow.
7. Receives an audit event and notification.

### 8.2 Appoint a leader

1. Authorized initiator selects a vacancy or position.
2. Searches or creates the CBO member.
3. Optionally links an existing account.
4. Selects term and effective dates.
5. Records the governing resolution or supporting decision.
6. Sends for approval if required.
7. Activates on approval and effective date.
8. Updates body membership and historical records.

### 8.3 Hold a meeting

1. Meeting administrator creates a meeting.
2. Selects meeting type and governance body.
3. Configures quorum.
4. Adds agenda and supporting records.
5. Finalizes participant list.
6. Sends invitations.
7. Records attendance and apologies.
8. Evaluates quorum.
9. Records discussion and motions.
10. Opens and closes voting.
11. Records resolution results.
12. Drafts and approves minutes.
13. Publishes permitted records.
14. Creates action items.

### 8.4 Record a motion and resolution

1. Eligible official submits or records a motion.
2. System validates meeting state and eligibility.
3. Proposer and seconder are recorded where required.
4. Discussion and amendments are added.
5. Authorized user opens voting.
6. Eligible voters receive or access the ballot.
7. Individual votes are recorded or audited according to voting method.
8. Authorized closure evaluates the configured rule.
9. System creates adopted or rejected resolution state.
10. Resolution approval is applied if separate approval is required.
11. Follow-up actions are assigned.

### 8.5 Resolve an action

1. Responsible person receives an action and deadline.
2. Updates progress and supporting records.
3. Records completion evidence.
4. Authorized reviewer approves or rejects completion.
5. Approved action becomes completed.
6. Corrections create a new audit event and do not erase history.

## 9. Audit and immutable record requirements

The following governance events must be append-only:

- Governance structure created, activated or archived.
- Governance body added or changed.
- Position created or archived.
- Governance term scheduled, activated or ended.
- Leadership appointment proposed, approved, activated, replaced or ended.
- Governance body membership added or ended.
- Meeting created, amended, convened, closed or cancelled.
- Agenda finalized or revised.
- Participant invitation and attendance state changed.
- Apologies and quorum evaluation recorded.
- Minutes submitted, corrected, approved, superseded or published.
- Motion submitted, amended, withdrawn or deferred.
- Voting rule selected or changed.
- Vote event opened, cast, changed or closed.
- Resolution adopted, rejected or superseded.
- Action assigned, updated, completed, cancelled or overdue.

### 9.1 Immutable after approval

After approval, the following should not be directly overwritten:

- Approved leadership appointment and removal decisions.
- Finalized meeting attendance baseline.
- Approved minutes.
- Adopted or rejected resolutions.
- Closed vote outcome records.
- Completed action completion evidence.

Permitted corrections must create:

- A replacement or superseding record.
- A reason for correction.
- A reference to the original record.
- An approval event where applicable.
- An audit event and field-level change data.

## 10. API requirements

The following are implementation requirements for a future API contract, not additions to the current OpenAPI document:

### 10.1 Governance structures

- `GET /organizations/{organizationId}/governance/structures`
- `POST /organizations/{organizationId}/governance/structures`
- `GET /organizations/{organizationId}/governance/structures/{structureId}`
- `PATCH /organizations/{organizationId}/governance/structures/{structureId}`
- `GET .../bodies`
- `POST .../bodies`
- `GET .../positions`
- `POST .../positions`

Final HTTP paths require separate frontend/API contract approval.

### 10.2 Leadership

- List, propose, approve, activate, remove and replace assignments.
- List active and historical terms.
- Record a source resolution or documented decision.
- Reject cross-tenant member, membership or position references.
- Prevent direct API changes to append-only history.

### 10.3 Meetings

- Create and amend meetings.
- Replace or revise agenda drafts.
- Manage participant invitations.
- Record attendance and apologies.
- Evaluate and report quorum.
- Submit and approve minutes.
- Create, discuss and resolve motions.
- Open, cast and close votes.
- Create and approve resolutions.
- Create and update action items.

### 10.4 Common API requirements

- CSRF protection on browser state changes.
- Idempotency on retry-sensitive actions.
- Organization-scoped UUID references.
- Server-derived actor, organization and timestamps.
- Strict Pydantic validation.
- Explicit state-transition errors.
- Pagination and filtering.
- Consistent error envelopes.
- Permission checks before state changes.
- RLS context set before tenant queries.
- Audit events emitted transactionally with governance changes.

## 11. Data model requirements

Existing models provide foundations:

- `governance_structures`
- `governance_bodies`
- `governance_positions`
- `governance_assignments`
- `governance_assignment_history`
- `governance_body_memberships`
- `governance_terms`
- `meetings`
- `meeting_agenda_items`
- `meeting_participants`
- `meeting_attendance`
- `meeting_minutes`
- `meeting_resolutions`
- `meeting_action_items`

Future implementation must review and extend these foundations rather than duplicating them. Required additions or refinements must be justified by an approved contract.

Likely requirements include:

- Governance body-to-meeting relationships.
- Meeting type and purpose.
- Location and meeting method.
- Quorum policy and evaluation snapshot.
- Agenda finalization state and revisions.
- Minutes approval and publication.
- Motion, motion amendment and discussion records.
- Eligible voter snapshot.
- Secret or public vote method.
- Individual vote record with privacy controls.
- Resolution approval workflow and supersession reference.
- Action progress, evidence and completion approval.
- Composite foreign keys for every tenant-owned relationship.
- Append-only history tables or immutable database constraints.

The existing `meeting_action_items` assignee is currently a platform user. Future design may need CBO member assignees where a participant is not a login account.

## 12. State transitions

### Governance structure

`draft -> active -> archived`

Material changes to an active structure require a new version or a superseding structure. The platform should not silently rewrite historical meetings or terms.

### Governance assignment

`proposed -> approved -> active -> ended/expired/replaced/rejected`

### Meeting

`draft -> scheduled -> in_progress -> closed -> minutes_submitted -> minutes_approved -> published`

`scheduled` or `in_progress` may transition to `cancelled` under approved rules.

### Motion

`draft -> submitted -> under_discussion -> votable -> closed -> adopted/rejected/deferred/withdrawn`

### Vote

`configured -> open -> cast -> closed -> evaluated -> adopted/rejected/tied`

Individual cast ballots may be `valid`, `invalid`, `changed-before-close` or `withdrawn-before-close`.

### Resolution

`recorded -> approved/rejected/superseded`

### Action

`open -> accepted -> in_progress -> completed/cancelled`

`overdue` is a derived or status-managed state driven by deadlines and configuration.

## 13. Security and tenant isolation

All governance records are organization-owned. Future implementation must:

- Set `SET LOCAL app.current_organization_id` and actor context.
- Validate the authenticated membership and permission.
- Verify composite organization/record relationships.
- Prevent cross-organization structure, body, position, meeting or member references.
- Prevent governance assignments from granting RBAC permissions.
- Restrict eligible voter lists to the organization and current meeting rules.
- Protect secret vote choices from meeting participants and auditors unless explicitly authorized.
- Keep audit metadata free of unnecessary personal or secret information.
- Protect approved resolutions and minutes from direct edit/delete operations.
- Use append-only history and audit records for approved governance changes.
- Require CSRF validation for browser state changes.
- Use server-derived actor and effective eligibility sets.
- Test cross-organization access, inactive membership, expired terms, quorum, vote eligibility and resolution immutability.

Auditor access remains organization-scoped and limited to `audit:read` until broader governance permissions are approved.

## 14. Kenyan CBO policy validation

The following areas require validation before defining universal behavior:

- Constitutions, bylaws and election procedures.
- Required leadership offices and committee arrangements.
- Term lengths and term limits.
- Appointment, nomination and removal procedures.
- Quorum formulas for general and committee meetings.
- Proxy voting and remote participation.
- Majority thresholds.
- Notice periods for meetings and elections.
- Minutes approval and publication requirements.
- Record-retention requirements.
- Statutory reporting or external filing obligations.
- Required identification and privacy controls.

The platform must support policy configuration rather than representing a validated legal rule as a universal default.

## 15. Outstanding decisions

- Final governance permission identifiers and approval matrix.
- Whether a governance structure may span committees and general membership in one configurable model.
- Term limits and re-election eligibility.
- Automatic vacancy and succession behavior.
- Allowed appointment initiator and required approver roles.
- Whether administrators may initiate appointments without a governance resolution.
- Quorum default and whether organizations may configure a default.
- Whether proxies and online/remote participation are supported initially.
- Secret voting implementation and audit visibility.
- Vote-change rules and tie-breaking.
- Resolution publication workflow and audience.
- Minutes correction approval and whether corrections create superseding versions.
- Action completion evidence and approval requirements.
- Notification and external communication channels for non-account members.
- Kenyan CBO legal requirements and constitution validation.
- Final API schema and path naming.
- Final frontend workflow and visual design.

The authoritative policy decisions and implementation workflow finalization are recorded in `CBO_GOVERNANCE_POLICIES.md`. That document classifies platform rules, recommended defaults, organization-configurable rules and pending legal validation.
The implementation mapping is documented in `CBO_GOVERNANCE_TECHNICAL_ARCHITECTURE.md`. That document is design-only and does not activate proposed permissions or create data structures.

## 16. Frontend requirements for future governance implementation

The future interface must use clear, operational language:

- Lead with the next required action rather than generic dashboards.
- Show meeting, motion, resolution and action states clearly.
- Explain quorum and voting calculations in plain language.
- Separate governance responsibility from administrative permissions visually and semantically.
- Support mobile and low-bandwidth use.
- Use accessible forms, tables and status indicators.
- Preserve keyboard and screen-reader workflows.
- Show permission-denied and expired-term states without revealing unauthorized records.

The custom animated OpenKundi loader remains required. It must indicate loading without pretending that an operation succeeded.

The full-height right-side notification drawer remains required. It should expose meeting invitations, governance decisions, action deadlines and progress notifications without becoming a duplicate dashboard.
