# OpenKundi CBO Governance Policies

**Status:** Implementation-ready policy specification; not implemented

**Related design:** [CBO Governance Architecture and Workflow Design](CBO_GOVERNANCE_DESIGN.md)

This document converts the Block 15 governance architecture into configurable policies. It does not replace an organization's constitution or applicable law.

An organization's constitution and approved internal rules remain the primary source for internal governance. OpenKundi provides configurable capabilities and should never claim that software configuration proves legal compliance.

## 1. Policy principles

Every rule below is classified as:

| Classification | Meaning |
|---|---|
| **Platform rule** | Required for system integrity or security. It should not depend on an organization's choice. |
| **Recommended default** | Sensible initial behavior, configurable where appropriate. |
| **Organization-configurable** | Determined by the CBO constitution or an approved internal rule. |
| **Pending legal validation** | Requires confirmation against applicable Kenyan law, the constitution and professional legal guidance. |

Platform principles:

1. Governance positions do not automatically grant administrative permissions.
2. Administrative, governance and auditor authority remain separate.
3. Every state-changing governance operation is tenant-scoped.
4. Organization-supplied rules are evaluated by the server, never trusted from a client.
5. Approved records and historical changes must remain traceable.
6. Silent deletion or overwrite of approved governance records is prohibited.
7. The organization constitution is the source of its internal rules.
8. Software controls support, but do not guarantee, legal compliance.

## 2. Leadership appointment

### 2.1 Elections

**Classification:** Organization-configurable; nomination and election requirements are pending legal validation.

An election record must capture:

- Election or appointment authority.
- Position or body.
- Nomination opening and closing dates.
- Candidate eligibility rule.
- Nomination and candidate records.
- Eligible voter snapshot.
- Poll opening and closing times.
- Voting rule and quorum rule.
- Election result.
- Appeal or recount period, if configured.
- Approving authority and timestamp.

Nomination and candidate eligibility must be derived from the organization's constitution and approved membership policy. OpenKundi must not infer eligibility solely from a governance title or login account.

### 2.2 Appointment where election is not required

**Classification:** Organization-configurable.

Examples of permitted configuration include appointment by:

- A general meeting resolution.
- A committee resolution.
- A board or general assembly decision.
- An approved selection panel.
- Constitutionally specified succession.

Direct administrative assignment remains prohibited unless the organization has approved a rule permitting it and the resulting governance decision is recorded.

### 2.3 Appointment workflow

**Preconditions**

- The position or body exists and is active.
- The proposed term is valid.
- The person is eligible under configured rules.
- The source decision or evidence is available.
- Required quorum and approval conditions are satisfied.

**Actors**

- Initiator: a member or official with proposed governance appointment permission.
- Participant: a candidate or proposed appointee, where applicable.
- Approver: a person or body authorized by the governance policy.
- Auditor: read-only access only.

**State transitions**

```mermaid
stateDiagram-v2
    [*] --> Draft
    Draft --> Proposed: Submitted
    Proposed --> Rejected: Approval rejected
    Proposed --> Approved: Approval granted
    Approved --> Scheduled: Effective date in future
    Scheduled --> Active: Effective date reached
    Approved --> Active: Effective date reached immediately
    Active --> Replaced: Replacement approved
    Active --> Removed: Removal approved
    Active --> Resigned: Resignation accepted
    Active --> Suspended: Suspension approved
    Active --> Expired: Term ends
    Suspended --> Active: Suspension lifted
    Suspended --> Removed
    Replaced --> [*]
    Removed --> [*]
    Resigned --> [*]
    Expired --> [*]
    Rejected --> [*]
```

**Required supporting records**

- Resolution or election outcome.
- Candidate eligibility evidence.
- Term and effective dates.
- Appointing authority.
- Approval evidence.
- Conflict or objection record, if applicable.

**Failure conditions**

- Position not found or archived.
- Person is ineligible.
- Term overlaps a conflicting assignment when overlap is prohibited.
- Governance approval is missing.
- Source decision cannot be verified.
- The target membership or CBO member belongs to another tenant.

**Audit events**

At minimum: proposal, candidate eligibility evaluation, approval, rejection, scheduling, activation, replacement and removal.

## 3. Leadership removal

### 3.1 Permitted removal reasons

**Classification:** Organization-configurable.

Supported reasons:

- Term expiry.
- Voluntary resignation.
- Removal by authorized governance decision.
- Disqualification confirmed under approved rules.
- Suspension or incapacity.
- Position or body closure.
- Material correction of an erroneous record.
- Other constitutionally approved reason.

The platform must require a reason and supporting evidence for removal while the office holder is active. Term expiry does not require a removal reason beyond expiry.

### 3.2 Resignation

**Classification:** Organization-configurable.

The resignation workflow records:

- Resigning person.
- Position.
- Submission date.
- Effective date.
- Acceptance authority.
- Acceptance or rejection decision.
- Supporting statement.

A resignation can be scheduled for a future effective date. The position remains active until the effective date unless the organization's rules require immediate vacancy.

### 3.3 Suspension

Suspension is supported only where the CBO constitution or approved governance policy authorizes it.

**Classification:** Organization-configurable; legal and due-process requirements are pending legal validation.

Suspension may:

- Mark the office holder as suspended.
- Prevent the holder from exercising governance authority.
- Preserve the existing governance assignment.
- Start a review or appeal period.
- End through reinstatement or removal.

Suspension must not silently alter login permissions, remove RBAC roles or change membership status. Administrative access remains governed independently.

### 3.4 Removal state transitions

```mermaid
stateDiagram-v2
    [*] --> Active
    Active --> ProposedRemoval: Initiated
    ProposedRemoval --> Active: Rejected or withdrawn
    ProposedRemoval --> RemovalApproved: Governance approval
    RemovalApproved --> Removed: Effective date reached
    Active --> ResignationReceived: Voluntary resignation
    ResignationReceived --> Removed: Accepted and effective
    Active --> Suspended: Authorized suspension
    Suspended --> Active: Reinstated
    Suspended --> Removed: Removal approved
    Removed --> [*]
```

The initiator and approver must be distinct where the organization's policy requires segregation or the action is prohibited for self-approval.

## 4. Succession and vacancies

**Classification:** Recommended default, organization-configurable.

OpenKundi recommends:

- A vacancy is created when an active office ends and no approved successor is effective.
- No automatic succession unless the constitution defines it.
- An acting appointment is temporary and separately recorded.
- Acting authority has a limited scope and expiry.
- Reappointments and acting assignments have separate approval paths.
- Expired terms create vacancies or reappointment candidates according to organization policy.

```mermaid
flowchart TD
    E[Office ends] --> R{Successor effective?}
    R -->|Yes| N[Replace assignment]
    R -->|No| V[Record vacancy]
    V --> P{Acting appointment allowed?}
    P -->|Yes| A[Create time-limited acting assignment]
    P -->|No| W[Remain vacant]
    A --> E2{Permanent appointment?}
    E2 -->|Yes| N
    E2 -->|No| V
```

An acting office holder must not inherit administrative permissions or permanent governance tenure merely through a title. Acting authority is limited by:

- Position.
- Start and end date.
- Constitutionally approved powers.
- Notification and audit records.

Expired terms are not membership removals. Ending a term must not automatically suspend or revoke an organization account or CBO membership.

## 5. Terms and term limits

**Classification:** Term details are organization-configurable. The absence of a universal limit is a platform rule.

### 5.1 Supported term configuration

- Duration in months or days.
- Exact start and end dates.
- Renewal or re-election rule.
- Maximum consecutive terms.
- Maximum lifetime terms, only if validated and configured.
- Immediate or future effectiveness.
- Interim term duration.
- Automatic expiry or vacancy creation.
- Term expiry notification.

No universal term length or term limit is imposed.

### 5.2 Term lifecycle

```mermaid
stateDiagram-v2
    [*] --> Draft
    Draft --> Scheduled: Term approved
    Scheduled --> Active: Start date reached
    Active --> Renewed: Reappointment approved
    Active --> Expired: End date reached
    Active --> EarlyEnded: Removal or resignation
    Renewed --> Active
    Expired --> [*]
    EarlyEnded --> [*]
```

### 5.3 Recommended onboarding defaults

OpenKundi may offer but must not enforce:

- No predefined term limit.
- Organization-configurable duration.
- Notification 30 days before expiry.
- Vacancy creation on expiry.
- Historical term retention.

The organization must approve its onboarding values. Legal validation is required before presenting these values as statutory requirements.

### 5.4 Reappointment

Reappointment requires a new approval and source decision according to the organization's rules. It must not merely extend an assignment without an appointment record.

## 6. Quorum

**Classification:** Quorum calculation is a platform rule where integrity is concerned; the actual rule is organization-configurable and subject to pending legal validation.

### 6.1 Eligibility snapshot

The eligible population must be recorded at meeting opening or another policy-defined time. The snapshot should identify:

- Rule version.
- Meeting type.
- Governance body.
- Eligibility source.
- Member or attendee population.
- Excluded member categories.
- Snapshot timestamp.

Eligible populations may be based on:

- Total registered members.
- Active CBO members.
- Members eligible as of a cutoff date.
- Current governance body membership.
- Members present and in good standing.
- Another constitutionally defined population.

The organization must choose and record the population. OpenKundi must not silently combine populations.

### 6.2 Quorum rule

A quorum rule may contain:

- Minimum present count.
- Minimum percentage.
- Minimum body membership count.
- Minimum required offices.
- Whether proxies count.
- Whether apologies count.
- Whether remote participation counts.
- Evaluation timing.
- Quorum-loss procedure.

No universal quorum percentage is imposed.

### 6.3 Attendance verification

Attendance is verified by:

- Authorized attendance recorder.
- Unique participant record.
- Duplicate attendance prevention.
- Timestamped change history.
- Proxy authorization record where applicable.

Attendance corrections require a reason and create a new audit event.

### 6.4 Quorum evaluation

```mermaid
stateDiagram-v2
    [*] --> NotAssessed
    NotAssessed --> Satisfied: Snapshot + attendance meet rule
    NotAssessed --> NotSatisfied: Snapshot + attendance do not meet rule
    Satisfied --> Lost: Attendance or eligibility changes below threshold
    Lost --> Satisfied: Valid attendance restored
    Lost --> MeetingAdjourned: Configured adjournment procedure
    Satisfied --> MeetingAdjourned: Meeting ends or adjourns
    MeetingAdjourned --> [*]
```

At each evaluation, preserve:

- Rule used.
- Eligible population count.
- Qualifying attendance count.
- Proxy count.
- Required threshold.
- Result.
- Evaluation timestamp.
- Evaluator or actor.

### 6.5 Quorum loss

**Recommended default:** If quorum is lost during a meeting:

- Further quorum-dependent votes cannot open.
- Existing open votes are suspended or closed according to the organization's rule.
- The chair or authorized official records adjournment or continuation of non-decision business.
- The system prevents resolution approval until quorum is restored and required by policy.

The organization may permit different handling for committee and general meetings.

## 7. Proxy participation

**Classification:** Recommended default to disable; organization-configurable when enabled.

Proxy participation is disabled by default. An organization may enable it only by recording:

- Proxy eligibility.
- Proxy appointment method.
- Principal and proxy identity.
- Authorization document or resolution.
- Maximum proxies per member.
- Maximum proxies per meeting.
- Signature or verification method.
- Revocation method.
- Whether proxies count for quorum.
- Whether proxies may vote.

Proxy records must include an immutable authorization reference. Proxy revocation is append-only and effective for the current and future meetings only if permitted by policy.

Unverified or duplicate proxy credentials must not count for quorum or voting.

## 8. Voting

**Classification:** Organization-configurable; vote integrity and secret-ballot privacy are platform rules.

### 8.1 Voting populations

The system distinguishes:

- Eligible members.
- Eligible but not present.
- Present members.
- Cast valid votes.
- Abstentions.
- Invalid votes.
- No-participation members.

One eligible member receives one vote unless the organization's constitution explicitly permits another policy.

### 8.2 Voting methods

Supported methods should be configurable rather than universal:

- Open show-of-hands or roll call.
- Recorded individual vote.
- Secret ballot.
- Electronic ballot.
- Another method approved by the organization.

Secret ballots must prevent unauthorized users, including meeting administrators and auditors, from seeing an individual ballot choice. Audit events may record ballot cast, eligibility and closure but must not expose a secret choice.

### 8.3 Voting deadlines

A vote is not open outside the meeting's approved state or deadline. A deadline may be:

- End of meeting.
- A configured closing timestamp.
- Closure by an authorized officer.
- Closure by a timed ballot rule.

The organization must define which event closes a vote.

### 8.4 Re-voting

Re-voting requires an explicit approved action and preserves:

- Original vote.
- Reason.
- Authority.
- New vote schedule.
- Previous result.

The original result must remain visible unless policy requires it to remain internal history only.

### 8.5 Vote corrections

Corrections before closure may be permitted by organization policy. Corrections after closure require a superseding correction or re-vote process and must preserve the original ballot event.

Secret ballot correction must not expose unauthorized individual choices.

## 9. Tie-breaking and majority rules

**Classification:** Organization-configurable and pending legal/constitutional validation.

Supported majority definitions:

- Simple majority of valid participating votes.
- Absolute majority of the eligible population.
- Supermajority or two-thirds threshold.
- Unanimous approval.
- Another approved threshold.

The system must store the threshold formula and denominator used for a result. It must not calculate one majority style and label it as another.

Recommended defaults:

- Abstentions are separate and do not count as votes for or against.
- Abstentions are not automatically included in approval of a motion.
- A tie does not automatically approve a resolution.
- A tie requires re-vote, adjournment or another constitutionally approved procedure.
- A chairperson tie-break is disabled unless explicitly configured and lawful.
- No vote result is adopted without a recorded closure and outcome evaluation.

## 10. Minutes integrity

**Classification:** Platform rule for immutability and auditability; final approval authority is organization-configurable and pending legal validation.

### 10.1 Draft minutes

Draft minutes are editable. Every material change should create a revision record.

Required fields:

- Meeting.
- Drafting officer.
- Content or document reference.
- Submission timestamp.
- Correction history.
- Review comments.

### 10.2 Minute approval

Approval requires:

- Approved minutes submitter.
- Separate approver or approving authority if configured.
- Approval timestamp.
- Meeting or resolution reference.
- Voting or ratification evidence if required.

### 10.3 Corrections

Approved minutes cannot be silently edited. A correction must create:

- An amendment or correction event.
- Original approved content.
- Corrected content.
- Correction reason.
- Approver or ratification evidence.
- Effective timestamp.

Historical versions remain available to authorized readers.

## 11. Resolution integrity

**Classification:** Platform rule.

Resolution approval and adoption require:

- Meeting and motion references.
- Final resolution text.
- Voting outcome.
- Quorum result.
- Approval authority.
- Approval timestamp.
- Resolution number, if configured.
- Publication state.

Resolution numbering should be organization-configurable and deterministic. The system must prevent duplicate or out-of-sequence numbering if numbering is enforced.

An adopted resolution cannot be silently edited or deleted. An authorized later decision may:

- Amend a resolution.
- Supersede a resolution.
- Reverse a resolution.
- Retain the original for historical access.

Every correction must identify the original resolution and the approval authority.

## 12. Action completion evidence

**Classification:** Organization-configurable proportionate to action type.

### 12.1 Assignment

An action record includes:

- Source meeting or resolution.
- Responsible person or team.
- Due date.
- Status.
- Progress updates.
- Evidence requirement.
- Verification requirement.

Actions can be assigned to CBO members who do not have login accounts if the future member-action model supports it. Assignment must not imply account access.

### 12.2 Progress and completion

Action states:

- `open`
- `accepted`
- `in_progress`
- `blocked`
- `completed_pending_verification`
- `completed_verified`
- `closed`
- `cancelled`
- `reopened`

```mermaid
stateDiagram-v2
    [*] --> Open
    Open --> Accepted
    Accepted --> InProgress
    InProgress --> Blocked
    Blocked --> InProgress
    InProgress --> CompletedPendingVerification: Evidence submitted
    CompletedPendingVerification --> CompletedVerified: Verified
    CompletedVerified --> Closed
    CompletedPendingVerification --> InProgress: Evidence rejected
    Open --> Cancelled
    Accepted --> Cancelled
    InProgress --> Cancelled
    CompletedVerified --> Reopened: Authorized reopening
    Reopened --> InProgress
    Closed --> [*]
    Cancelled --> [*]
```

Ordinary actions should not require attachments or formal approval by default. Evidence requirements may include:

- Text statement.
- Reference to a document.
- Photograph or file.
- Financial reference.
- Meeting or resolution reference.
- Reviewer confirmation.

The organization may require verification for sensitive or high-impact actions.

## 13. Proposed governance permission catalogue

These identifiers are proposals only. They must not be added to the active Block 14 catalogue until approved.

| Proposed identifier | Description | Scope | Allowed actions | Restrictions | Expected actor | Policy status |
|---|---|---|---|---|---|---|
| `governance:read` | View governance structures and records | Organization | Read structures, bodies, positions and history | No approval authority | Governance officials or authorized readers | Proposed; approval pending |
| `governance:update` | Configure governance structures | Organization | Create, activate or amend structures, bodies and positions | Cannot grant RBAC permissions | Governance administrator | Configurable |
| `governance:leadership:propose` | Initiate leadership changes | Organization | Propose appointment, removal or succession | Cannot approve own proposal | Governance official | Proposed |
| `governance:leadership:approve` | Approve leadership changes | Organization | Approve or reject appointment/removal | Segregation and constitution rules apply | Governance authority | Proposed |
| `governance:terms:manage` | Manage governance terms | Organization | Create, renew or end terms | Cannot bypass governance approval | Governance administrator | Proposed |
| `meetings:read` | Read meetings | Organization | Read permitted meeting data | Respects publication and privacy | Active member or official | Proposed |
| `meetings:create` | Schedule meetings | Organization | Create or cancel meetings | Meeting type rules apply | Meeting administrator | Proposed |
| `meetings:update` | Update meetings | Organization | Amend meeting details and agenda | Approved agenda cannot be overwritten silently | Meeting administrator | Proposed |
| `meetings:attendance:update` | Record attendance | Organization | Record and correct attendance | Corrections are append-only | Attendance recorder | Proposed |
| `meetings:quorum:assess` | Evaluate quorum | Organization | Evaluate or re-evaluate quorum | Eligible snapshot is server-derived | Meeting administrator or chair | Proposed |
| `meetings:motions:create` | Submit motions | Organization + meeting | Create, amend or withdraw motions | Eligible participant required | Eligible member or secretary | Proposed |
| `meetings:votes:open` | Open voting | Organization + meeting | Open a vote | Quorum and motion state required | Authorized meeting official | Proposed |
| `meetings:votes:cast` | Cast a vote | Organization + meeting | Cast or withdraw according to rule | Eligibility and deadline required | Eligible voter | Proposed |
| `meetings:votes:close` | Close voting | Organization + meeting | Close and evaluate a vote | Self-closing may be prohibited | Authorized meeting official | Proposed |
| `meetings:minutes:update` | Draft and amend minutes | Organization + meeting | Submit or revise draft minutes | Cannot edit approved minutes directly | Secretary or minutes official | Proposed |
| `meetings:minutes:approve` | Approve minutes | Organization + meeting | Approve, amend or publish minutes | Separate approval authority may apply | Meeting approver | Proposed |
| `meetings:resolutions:approve` | Approve resolutions | Organization + meeting | Adopt, reject or supersede resolutions | Quorum and vote evidence required | Resolution authority | Proposed |
| `actions:read` | View actions | Organization | View action and evidence records | Responsible/officer scope may apply | Action participant or official | Proposed |
| `actions:assign` | Assign actions | Organization + meeting | Create action responsibility | Source record required | Meeting official | Proposed |
| `actions:update` | Update actions | Organization + action | Submit progress or evidence | Cannot verify own completion if prohibited | Responsible person | Proposed |
| `actions:verify` | Verify completion | Organization + action | Approve or reject completion evidence | Verifier cannot be sole assignee where prohibited | Authorized reviewer | Proposed |
| `governance:record:amend` | Amend governance records | Organization | Create superseding governance records | Original retained; approval evidence required | Authorized governance official | Proposed |

No governance permission is assigned to the existing administrative roles automatically.

## 14. Kenyan legal and regulatory considerations

The following is a source-and-validation register, not legal advice or a compliance guarantee.

| Source | Applies to | Recorded implication | Validation needed |
|---|---|---|---|
| [Kenya Community Groups Registration Portal](https://www.socialprotection.go.ke/services-group-registration) | Community groups and CBO registration and oversight through the Directorate of Social Development | Use the organization registration type and constitution to determine which governance rules apply. Do not assume all CBOs are legally identical. | Confirm current procedures, regulations and requirements for the target CBO type. |
| [Community Groups Registration Act, 2022](https://new.kenyalaw.org/akn/ke/act/2022/30/eng@2022-12-31) | Community groups registered under the Act, subject to applicable commencement and regulations | The platform should store registration type and constitution evidence but must not infer statutory quorum or office terms. | Verify the effective text, commencement status, regulations and professional interpretation. |
| [Registrar of Societies](https://societies.ag.go.ke/) / [eCitizen Society portal](https://societies.ecitizen.go.ke/) | Organizations registered as societies under the Societies Act, Cap. 108 | Society constitution and Registrar requirements may govern office changes, annual returns and constitutional amendments. | Professional review of the organization's registration status and constitution. |
| [Societies Act, Cap. 108](https://new.kenyalaw.org/akn/ke/act/1968/4/eng@1968-02-16) | Registered societies under that framework | OpenKundi may support society office records, constitution versions and governance history. It must not apply society rules to every CBO. | Confirm current Act provisions and applicable regulations. |
| Organization constitution and registration documents | The specific CBO or society | Primary internal source for eligible voters, quorum, term length, appointment, removal and approval requirements. | Validate authenticity and currency with the organization and, where needed, legal counsel. |

OpenKundi must not claim that it guarantees compliance. It should identify registration type and constitutional rules as organization-configurable metadata, but the organization remains responsible for statutory interpretation and filing.

No hardcoded quorum percentage, term length, term limit, election deadline or filing deadline is included in this specification.

## 15. Policy decision matrix

| Decision | Proposed policy | Classification | Configurable? | Outstanding validation |
|---|---|---|---|---|
| Leadership appointment | Separate proposal and approval; require source decision | Organization-configurable; platform integrity rule | Yes | Constitution and applicable law |
| Election | Nomination, eligibility, ballot and result rules | Organization-configurable | Yes | Constitution and applicable law |
| Leadership removal | Authorized procedure; resignation and suspension separately modeled | Organization-configurable | Yes | Constitution and due-process requirements |
| Succession | No automatic succession | Recommended default | Yes | Constitution |
| Acting office holder | Time-limited, separately approved authority | Organization-configurable | Yes | Constitution |
| Term duration | Configurable start/end dates | Organization-configurable | Yes | Constitution |
| Term limit | No universal limit | Platform principle | Yes | Constitution and applicable law |
| Term expiry | End term and create vacancy or reappointment workflow | Recommended default | Yes | Constitution |
| Membership on term end | Do not automatically suspend membership | Platform rule | No | None, unless organization adds separate action |
| Quorum population | Explicit eligible-member snapshot | Platform rule | Yes | Constitution and legal validation |
| Quorum threshold | Constitution-based count or percentage | Organization-configurable | Yes | Constitution and legal validation |
| Quorum reassessment | Re-evaluate after attendance changes | Platform rule | Yes | Organization meeting policy |
| Quorum loss | Suspend quorum-dependent decisions | Recommended default | Yes | Constitution |
| Proxy participation | Disabled until explicitly enabled | Recommended default | Yes | Constitution and legal validation |
| Proxy authorization | Verified principal/proxy record | Platform rule when enabled | Yes | Constitution |
| Voting eligibility | Snapshot eligible voters | Platform rule | Yes | Constitution |
| One member, one vote | Default unless approved otherwise | Recommended default | Yes | Constitution |
| Abstentions | Recorded separately | Recommended default | Yes | Voting policy |
| Invalid votes | Recorded separately | Recommended default | Yes | Voting policy |
| Secret ballot | Configurable and choice privacy protected | Organization-configurable; platform privacy rule | Yes | Constitution and legal validation |
| Tie | No automatic approval | Recommended default | Yes | Constitution |
| Tie-breaking | Re-vote or approved procedure | Organization-configurable | Yes | Constitution |
| Re-voting | Explicit superseding vote event | Platform rule | Yes | Constitution |
| Vote correction | Corrections before close by rule; after close require correction/re-vote | Platform rule | Yes | Constitution |
| Minutes draft | Editable with revision history | Platform rule | Controlled | Organization policy |
| Approved minutes | Immutable; correction by amendment | Platform rule | Controlled | Legal validation |
| Approval evidence | Approver, timestamp and authority retained | Platform rule | Yes | Constitution |
| Resolution text | Immutable after approval | Platform rule | Controlled | Constitution and legal validation |
| Resolution numbering | Configurable and uniqueness-controlled | Organization-configurable | Yes | Organization policy |
| Resolution supersession | Preserve original and link successor | Platform rule | Controlled | Constitution |
| Resolution publication | Configurable audience and publication state | Organization-configurable | Yes | Organization policy |
| Action assignment | Responsible actor and source record required | Platform rule | Yes | Organization policy |
| Action evidence | Proportionate to action type | Organization-configurable | Yes | Organization policy |
| Action completion | Evidence can be submitted, verified or rejected | Organization-configurable | Yes | Organization policy |
| Action reopening | Requires authorized reopening event | Organization-configurable | Controlled | Organization policy |
| Governance structure | Structure, bodies and positions configurable | Organization-configurable | Yes | Constitution |
| Governance record amendment | Use superseding or amendment record | Platform rule | Controlled | Constitution and legal validation |
| Governance permissions | Proposed only; do not alter active catalogue | Platform rule | Yes | Owner approval |
| Auditor access | Existing `audit:read` assignment only | Platform rule | No until separately approved | Privacy and access policy |

## 16. Implementation-ready workflow definitions

### 16.1 Leadership appointment

**Actors**

- Initiator.
- Candidate or appointee.
- Approving governance authority.
- Authorized meeting or election recorder.

**Preconditions**

- Active position or body.
- Candidate/member is in the correct tenant.
- Candidate eligibility evaluation passes.
- Required quorum and voting evidence exist if applicable.
- Term is valid and no conflict exists.

**Inputs**

- Position.
- Person.
- Term.
- Source resolution or election.
- Effective date.
- Reason or supporting evidence.

**Approval**

- Configured constitution or policy.
- Initiator/approver segregation if required.

**Failure conditions**

- Invalid position.
- Ineligible person.
- Missing approval evidence.
- Cross-tenant reference.
- Conflicting assignment if policy prohibits overlap.

**Audit**

- Proposal.
- Eligibility.
- Approval/rejection.
- Activation.
- Term expiry.

**History**

- Append-only assignment and term history.

**Notification**

- Candidate.
- Initiator.
- Approver.
- Position holder or body, subject to policy.

### 16.2 Leadership removal

**Actors**

- Initiator.
- Holder.
- Approving authority.
- Acting successor, if applicable.

**Preconditions**

- Active or suspended assignment.
- Source decision or resignation record.
- Required approval.
- Effective date.

**Failure conditions**

- Missing authority.
- Self-approval when prohibited.
- Unsupported removal reason.
- Position already vacant.
- No evidence for non-expiry removal.

**Audit**

- Proposed removal.
- Suspension or resignation.
- Approval/rejection.
- Effective removal.
- Successor or vacancy.

**Notifications**

- Holder.
- Approver.
- Governance body.
- Relevant member population, subject to constitution and privacy.

### 16.3 Meeting lifecycle

**Preconditions**

- Valid meeting type.
- Governance body and organizer.
- Time, location or method.
- Participant and invitation rules.

**State transition**

`draft -> scheduled -> in_progress -> closed -> minutes_submitted -> minutes_approved -> published`

`scheduled` or `in_progress` may enter `cancelled` under approved rules.

**Audit**

- Creation.
- Amendment.
- Agenda finalization.
- Convening.
- Cancellation.
- Closure.
- Minutes submission and approval.
- Publication.

### 16.4 Quorum assessment

**Preconditions**

- Meeting state permits assessment.
- Eligibility snapshot exists.
- Quorum rule version is available.
- Attendance records are verified.

**Inputs**

- Eligible population.
- Attendance records.
- Proxy records.
- Quorum rule.

**Outputs**

- Satisfied or not satisfied.
- Required and actual counts.
- Rule version.
- Evaluation timestamp.

**Failure conditions**

- Missing or stale eligibility snapshot.
- Unsupported proxy.
- Duplicate attendance.
- Unauthorized reassessment.

**Audit**

- Snapshot creation.
- Evaluation.
- Attendance changes affecting quorum.
- Quorum loss or restoration.

### 16.5 Motion and vote

**Preconditions**

- Meeting is in progress.
- Agenda item is active.
- Motion can be submitted under meeting policy.
- Eligibility and quorum conditions pass before voting.

**State transition**

`draft -> submitted -> under_discussion -> votable -> open -> closed -> adopted/rejected/tied/deferred/withdrawn`

**Vote failure conditions**

- Motion not votable.
- Voter not eligible.
- Deadline passed.
- Quorum not satisfied.
- Duplicate vote.
- Unauthorized vote operator.
- Closed or withdrawn vote.

**Audit**

- Motion submit/amend/withdraw.
- Vote open/cast/close.
- Eligibility snapshot.
- Result evaluation.
- Resolution approval.

Ballot privacy must be enforced by server responses and audit metadata.

### 16.6 Resolution

**Preconditions**

- Closed motion or approved equivalent.
- Quorum result.
- Configured approval authority.
- Exact resolution text.

**State transition**

`draft -> recorded -> approved -> superseded/reversed`

or

`draft -> recorded -> rejected`

**Approval**

- Requires resolution authority according to constitution or configured policy.
- Must retain approver, timestamp and source evidence.

**Failure conditions**

- Missing or stale quorum evidence.
- Missing vote result.
- Unauthorized approver.
- Duplicate resolution number.
- Attempted direct edit.

**Audit and history**

- Resolution record.
- Approval or rejection.
- Amendment or supersession.
- Original retained.

### 16.7 Action

**Preconditions**

- Source meeting or resolution.
- Responsible person or team.
- Due date and evidence policy.

**State transition**

`open -> accepted -> in_progress -> completed_pending_verification -> completed_verified -> closed`

Cancellation and reopening are separate approved transitions.

**Notifications**

- Assignment.
- Due-date reminder.
- Overdue notice.
- Evidence rejection.
- Completion verification.

**Audit**

- Assignment.
- Progress update.
- Evidence submission.
- Verification or rejection.
- Reopening.
- Cancellation.

## 17. Outstanding decisions

1. Final governance permission names and approval combinations.
2. Constitution-specific quorum methods and thresholds.
3. Proxy participation eligibility and verification in target CBOs.
4. Secret ballot implementation and authorized audit visibility.
5. Vote-change, re-vote and appeal procedures.
6. Tie-breaking and chairperson casting rules.
7. Leadership term lengths and term limits.
8. Appointment, removal and acting-office approval authorities.
9. Appointment initiation versus approval segregation.
10. Whether administrator-only governance setup is permitted.
11. Minutes approval authority and publication audience.
12. Resolution numbering and amendment procedures.
13. Action evidence and verification policy by action type.
14. Legal framework applicable to a specific CBO or society.
15. CBO notice, filing and office-change deadlines.
16. Retention periods for leadership, meeting and vote records.

These decisions must be resolved by the organization constitution and, where needed, Kenyan legal or professional review. They must not be silently converted into universal defaults.
