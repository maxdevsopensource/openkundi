from datetime import UTC, datetime
from uuid import UUID

from fastapi import APIRouter, Depends, Request
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.authorization import require_permission
from app.core.dependencies import get_current_account, get_current_session
from app.core.exceptions import (
    AuthorizationDeniedException,
    ConflictException,
    ResourceNotFoundException,
)
from app.core.organization_dependencies import get_organization_context
from app.db.session import get_db
from app.models.audit import AuditEvent
from app.models.governance import (
    GovernanceAppointmentRequest,
    GovernanceAssignment,
    GovernanceAssignmentHistory,
    GovernanceBody,
    GovernancePosition,
    GovernanceStructure,
    GovernanceTerm,
)
from app.models.identity import User
from app.models.notifications import Notification
from app.models.operations import (
    GovernanceActionEvidence,
    GovernanceBallot,
    GovernanceEligibleVoter,
    GovernanceMotion,
    GovernanceMotionAmendment,
    GovernanceQuorumEvaluation,
    GovernanceVoteResult,
    GovernanceVoteSession,
    Meeting,
    MeetingActionItem,
    MeetingAgendaItem,
    MeetingAttendance,
    MeetingParticipant,
    MeetingResolution,
)
from app.models.organizations import Organization, OrganizationMembership
from app.schemas.governance import (
    ActionCreateRequest,
    ActionEvidenceRequest,
    ActionUpdateRequest,
    ActionVerificationRequest,
    AgendaReplaceRequest,
    AppointmentDecisionRequest,
    AppointmentRequest,
    AttendanceReplaceRequest,
    BallotRequest,
    BodyRequest,
    MeetingCreateRequest,
    MeetingUpdateRequest,
    MotionAmendRequest,
    MotionCreateRequest,
    ParticipantsReplaceRequest,
    PositionRequest,
    QuorumEvaluateRequest,
    ResolutionCreateRequest,
    ResolutionDecisionRequest,
    StructureCreateRequest,
    StructureUpdateRequest,
    TermRequest,
    VoteSessionCreateRequest,
)

router = APIRouter(tags=["Governance"])


def _get_request_id(request: Request) -> str:
    return getattr(request.state, "request_id", "unknown")


async def _audit(
    db: AsyncSession,
    organization_id: UUID,
    actor_id: UUID,
    request: Request,
    action: str,
    resource_type: str,
    resource_id: UUID,
    metadata: dict | None = None,
) -> None:
    db.add(
        AuditEvent(
            organization_id=organization_id,
            actor_user_id=actor_id,
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            outcome="success",
            request_id=_get_request_id(request),
            metadata=metadata,
        )
    )


async def _notify(
    db: AsyncSession,
    organization_id: UUID,
    user_id: UUID,
    title: str,
    body: str,
    payload: dict,
) -> None:
    db.add(
        Notification(
            organization_id=organization_id,
            user_id=user_id,
            title=title,
            body=body,
            payload=payload,
        )
    )


async def _active_membership(db: AsyncSession, organization_id: UUID, account_id: UUID) -> OrganizationMembership:
    membership = await db.scalar(
        select(OrganizationMembership).where(
            OrganizationMembership.organization_id == organization_id,
            OrganizationMembership.user_id == account_id,
            OrganizationMembership.status == "active",
        )
    )
    if membership is None:
        raise AuthorizationDeniedException()
    return membership


@router.get("/organizations/{organization_id}/governance/structures")
async def list_governance_structures(
    organization_id: UUID,
    organization: Organization = Depends(require_permission("memberships:read")),
    db: AsyncSession = Depends(get_db),
) -> dict:
    del organization_id
    rows = (await db.scalars(select(GovernanceStructure).where(GovernanceStructure.organization_id == organization.id))).all()
    return {"data": [{"id": str(row.id), "name": row.name, "description": row.description, "status": row.status} for row in rows]}


@router.post(
    "/organizations/{organization_id}/governance/structures",
    status_code=201,
    dependencies=[Depends(get_current_session)],
)
async def create_governance_structure(
    organization_id: UUID,
    payload: StructureCreateRequest,
    request: Request,
    organization: Organization = Depends(require_permission("roles:update")),
    account: User = Depends(get_current_account),
    db: AsyncSession = Depends(get_db),
) -> dict:
    del organization_id
    row = GovernanceStructure(organization_id=organization.id, name=payload.name.strip(), description=payload.description, status="draft")
    db.add(row)
    await db.flush()
    await _audit(db, organization.id, account.id, request, "governance.structure.create", "governance_structure", row.id)
    await db.commit()
    return {"data": {"id": str(row.id), "name": row.name, "status": row.status}}


@router.patch(
    "/organizations/{organization_id}/governance/structures/{structure_id}",
    dependencies=[Depends(get_current_session)],
)
async def update_governance_structure(
    organization_id: UUID,
    structure_id: UUID,
    payload: StructureUpdateRequest,
    request: Request,
    organization: Organization = Depends(require_permission("roles:update")),
    account: User = Depends(get_current_account),
    db: AsyncSession = Depends(get_db),
) -> dict:
    del organization_id
    row = await db.scalar(
        select(GovernanceStructure)
        .where(GovernanceStructure.organization_id == organization.id, GovernanceStructure.id == structure_id)
        .with_for_update()
    )
    if row is None:
        raise ResourceNotFoundException()
    if payload.name is not None:
        row.name = payload.name.strip()
    if payload.description is not None:
        row.description = payload.description
    if payload.status is not None:
        if row.status == "active" and payload.status not in ("active", "archived"):
            raise ConflictException("Approved structures must be corrected through a superseding governance decision.")
        row.status = payload.status
    await _audit(db, organization.id, account.id, request, "governance.structure.update", "governance_structure", row.id)
    await db.commit()
    return {"data": {"id": str(row.id), "name": row.name, "status": row.status}}


@router.post(
    "/organizations/{organization_id}/governance/structures/{structure_id}/bodies",
    status_code=201,
    dependencies=[Depends(get_current_session)],
)
async def create_governance_body(
    organization_id: UUID,
    structure_id: UUID,
    payload: BodyRequest,
    request: Request,
    organization: Organization = Depends(require_permission("roles:update")),
    account: User = Depends(get_current_account),
    db: AsyncSession = Depends(get_db),
) -> dict:
    del organization_id
    structure = await db.scalar(select(GovernanceStructure).where(GovernanceStructure.organization_id == organization.id, GovernanceStructure.id == structure_id))
    if structure is None:
        raise ResourceNotFoundException()
    row = GovernanceBody(organization_id=organization.id, structure_id=structure.id, name=payload.name.strip(), body_type=payload.body_type)
    db.add(row)
    await db.flush()
    await _audit(db, organization.id, account.id, request, "governance.body.create", "governance_body", row.id)
    await db.commit()
    return {"data": {"id": str(row.id), "name": row.name, "body_type": row.body_type}}


@router.get("/organizations/{organization_id}/governance/structures/{structure_id}/positions")
async def list_governance_positions(
    organization_id: UUID,
    structure_id: UUID,
    organization: Organization = Depends(require_permission("memberships:read")),
    db: AsyncSession = Depends(get_db),
) -> dict:
    del organization_id
    rows = (await db.scalars(select(GovernancePosition).where(GovernancePosition.organization_id == organization.id, GovernancePosition.structure_id == structure_id))).all()
    return {"data": [{"id": str(row.id), "name": row.name, "position_type": row.position_type, "status": row.status} for row in rows]}


@router.post(
    "/organizations/{organization_id}/governance/structures/{structure_id}/positions",
    status_code=201,
    dependencies=[Depends(get_current_session)],
)
async def create_governance_position(
    organization_id: UUID,
    structure_id: UUID,
    payload: PositionRequest,
    request: Request,
    organization: Organization = Depends(require_permission("roles:update")),
    account: User = Depends(get_current_account),
    db: AsyncSession = Depends(get_db),
) -> dict:
    del organization_id
    structure = await db.scalar(select(GovernanceStructure).where(GovernanceStructure.organization_id == organization.id, GovernanceStructure.id == structure_id))
    if structure is None:
        raise ResourceNotFoundException()
    row = GovernancePosition(organization_id=organization.id, structure_id=structure.id, name=payload.name.strip(), position_type=payload.position_type)
    db.add(row)
    await db.flush()
    await _audit(db, organization.id, account.id, request, "governance.position.create", "governance_position", row.id)
    await db.commit()
    return {"data": {"id": str(row.id), "name": row.name, "position_type": row.position_type}}


@router.post(
    "/organizations/{organization_id}/governance/positions/{position_id}/terms",
    status_code=201,
    dependencies=[Depends(get_current_session)],
)
async def create_governance_term(
    organization_id: UUID,
    position_id: UUID,
    payload: TermRequest,
    request: Request,
    organization: Organization = Depends(require_permission("roles:update")),
    account: User = Depends(get_current_account),
    db: AsyncSession = Depends(get_db),
) -> dict:
    del organization_id
    position = await db.scalar(select(GovernancePosition).where(GovernancePosition.organization_id == organization.id, GovernancePosition.id == position_id))
    if position is None:
        raise ResourceNotFoundException()
    if payload.ends_on is not None and payload.ends_on < payload.starts_on:
        raise ConflictException("The term end date must not precede the start date.")
    row = GovernanceTerm(
        organization_id=organization.id,
        position_id=position.id,
        starts_on=payload.starts_on,
        ends_on=payload.ends_on,
        term_number=payload.term_number,
        source_decision_id=payload.source_decision_id,
        status="scheduled",
    )
    db.add(row)
    await db.flush()
    await _audit(db, organization.id, account.id, request, "governance.term.create", "governance_term", row.id)
    await db.commit()
    return {"data": {"id": str(row.id), "starts_on": row.starts_on.isoformat(), "ends_on": row.ends_on.isoformat() if row.ends_on else None}}


@router.post(
    "/organizations/{organization_id}/governance/positions/{position_id}/appointments",
    status_code=201,
    dependencies=[Depends(get_current_session)],
)
async def propose_governance_appointment(
    organization_id: UUID,
    position_id: UUID,
    payload: AppointmentRequest,
    request: Request,
    organization: Organization = Depends(require_permission("roles:update")),
    account: User = Depends(get_current_account),
    db: AsyncSession = Depends(get_db),
) -> dict:
    del organization_id
    position = await db.scalar(select(GovernancePosition).where(GovernancePosition.organization_id == organization.id, GovernancePosition.id == position_id))
    if position is None:
        raise ResourceNotFoundException()
    if (payload.member_id is None) == (payload.membership_id is None):
        raise ConflictException("Provide exactly one of member_id or membership_id.")
    row = GovernanceAppointmentRequest(
        organization_id=organization.id,
        position_id=position.id,
        term_id=payload.term_id,
        member_id=payload.member_id,
        membership_id=payload.membership_id,
        assignment_type=payload.assignment_type,
        state="proposed",
        effective_at=payload.effective_at,
        source_decision_id=payload.source_decision_id,
        initiated_by=account.id,
        reason=payload.reason,
    )
    db.add(row)
    await db.flush()
    await _audit(db, organization.id, account.id, request, "governance.appointment.propose", "governance_appointment_request", row.id)
    await db.commit()
    return {"data": {"id": str(row.id), "state": row.state}}


@router.post(
    "/organizations/{organization_id}/governance/appointments/{request_id}/decision",
    dependencies=[Depends(get_current_session)],
)
async def decide_governance_appointment(
    organization_id: UUID,
    request_id: UUID,
    payload: AppointmentDecisionRequest,
    request: Request,
    organization: Organization = Depends(require_permission("roles:update")),
    account: User = Depends(get_current_account),
    db: AsyncSession = Depends(get_db),
) -> dict:
    del organization_id
    proposal = await db.scalar(
        select(GovernanceAppointmentRequest)
        .where(GovernanceAppointmentRequest.organization_id == organization.id, GovernanceAppointmentRequest.id == request_id)
        .with_for_update()
    )
    if proposal is None:
        raise ResourceNotFoundException()
    if proposal.state != "proposed":
        raise ConflictException("The appointment request is no longer pending.")
    if proposal.initiated_by == account.id:
        raise AuthorizationDeniedException()

    proposal.state = "approved" if payload.decision == "approved" else "rejected"
    proposal.approved_by = account.id
    if payload.decision == "approved":
        active = await db.scalar(
            select(GovernanceAssignment)
            .where(
                GovernanceAssignment.organization_id == organization.id,
                GovernanceAssignment.position_id == proposal.position_id,
                GovernanceAssignment.state == "active",
            )
            .with_for_update()
        )
        if active is not None:
            raise ConflictException("The position is already assigned. Remove or replace the active holder first.")
        assignment = GovernanceAssignment(
            organization_id=organization.id,
            position_id=proposal.position_id,
            membership_id=proposal.membership_id,
            member_id=proposal.member_id,
            status="active",
            started_at=proposal.effective_at,
            assignment_type=proposal.assignment_type,
            state="active",
            reason=proposal.reason,
            source_decision_id=proposal.source_decision_id,
            initiated_by=proposal.initiated_by,
            approved_by=account.id,
        )
        db.add(assignment)
        await db.flush()
        db.add(GovernanceAssignmentHistory(organization_id=organization.id, assignment_id=assignment.id, action="appointed", changed_by=account.id))
        await _audit(db, organization.id, account.id, request, "governance.appointment.approve", "governance_assignment", assignment.id)
    else:
        await _audit(db, organization.id, account.id, request, "governance.appointment.reject", "governance_appointment_request", proposal.id)
    await db.commit()
    return {"data": {"id": str(proposal.id), "state": proposal.state}}


@router.get("/organizations/{organization_id}/governance/positions/{position_id}/assignments")
async def list_governance_assignments(
    organization_id: UUID,
    position_id: UUID,
    organization: Organization = Depends(require_permission("memberships:read")),
    db: AsyncSession = Depends(get_db),
) -> dict:
    del organization_id
    rows = (await db.scalars(select(GovernanceAssignment).where(GovernanceAssignment.organization_id == organization.id, GovernanceAssignment.position_id == position_id))).all()
    return {"data": [{"id": str(row.id), "state": row.state, "status": row.status, "started_at": row.started_at.isoformat(), "ended_at": row.ended_at.isoformat() if row.ended_at else None} for row in rows]}


@router.get("/organizations/{organization_id}/meetings")
async def list_meetings(
    organization_id: UUID,
    organization: Organization = Depends(require_permission("memberships:read")),
    db: AsyncSession = Depends(get_db),
) -> dict:
    del organization_id
    rows = (await db.scalars(select(Meeting).where(Meeting.organization_id == organization.id).order_by(Meeting.starts_at.desc()))).all()
    return {"data": [{"id": str(row.id), "title": row.title, "status": row.status, "starts_at": row.starts_at.isoformat(), "ends_at": row.ends_at.isoformat() if row.ends_at else None} for row in rows]}


@router.post(
    "/organizations/{organization_id}/meetings",
    status_code=201,
    dependencies=[Depends(get_current_session)],
)
async def create_meeting(
    organization_id: UUID,
    payload: MeetingCreateRequest,
    request: Request,
    organization: Organization = Depends(require_permission("roles:update")),
    account: User = Depends(get_current_account),
    db: AsyncSession = Depends(get_db),
) -> dict:
    del organization_id
    if payload.ends_at is not None and payload.ends_at <= payload.starts_at:
        raise ConflictException("Meeting end time must be after start time.")
    row = Meeting(
        organization_id=organization.id,
        body_id=payload.body_id,
        title=payload.title.strip(),
        meeting_type=payload.meeting_type,
        purpose=payload.purpose,
        starts_at=payload.starts_at,
        ends_at=payload.ends_at,
        timezone=payload.timezone,
        location=payload.location,
        meeting_method=payload.meeting_method,
        organizer_user_id=account.id,
        status="draft",
    )
    db.add(row)
    await db.flush()
    await _audit(db, organization.id, account.id, request, "governance.meeting.create", "meeting", row.id)
    await db.commit()
    return {"data": {"id": str(row.id), "title": row.title, "status": row.status}}


@router.patch(
    "/organizations/{organization_id}/meetings/{meeting_id}",
    dependencies=[Depends(get_current_session)],
)
async def update_meeting(
    organization_id: UUID,
    meeting_id: UUID,
    payload: MeetingUpdateRequest,
    request: Request,
    organization: Organization = Depends(require_permission("roles:update")),
    account: User = Depends(get_current_account),
    db: AsyncSession = Depends(get_db),
) -> dict:
    del organization_id
    row = await db.scalar(select(Meeting).where(Meeting.organization_id == organization.id, Meeting.id == meeting_id).with_for_update())
    if row is None:
        raise ResourceNotFoundException()
    if row.status == "closed" and payload.status not in (None, "closed"):
        raise ConflictException("Closed meeting details cannot be edited directly.")
    if payload.title is not None:
        row.title = payload.title.strip()
    if payload.purpose is not None:
        row.purpose = payload.purpose
    if payload.starts_at is not None:
        row.starts_at = payload.starts_at
    if payload.ends_at is not None:
        row.ends_at = payload.ends_at
    if payload.location is not None:
        row.location = payload.location
    if payload.meeting_method is not None:
        row.meeting_method = payload.meeting_method
    if payload.status is not None:
        row.status = payload.status
    await _audit(db, organization.id, account.id, request, "governance.meeting.update", "meeting", row.id)
    await db.commit()
    return {"data": {"id": str(row.id), "title": row.title, "status": row.status}}


@router.put(
    "/organizations/{organization_id}/meetings/{meeting_id}/agenda",
    dependencies=[Depends(get_current_session)],
)
async def replace_meeting_agenda(
    organization_id: UUID,
    meeting_id: UUID,
    payload: AgendaReplaceRequest,
    request: Request,
    organization: Organization = Depends(require_permission("roles:update")),
    account: User = Depends(get_current_account),
    db: AsyncSession = Depends(get_db),
) -> dict:
    del organization_id
    meeting = await db.scalar(select(Meeting).where(Meeting.organization_id == organization.id, Meeting.id == meeting_id).with_for_update())
    if meeting is None:
        raise ResourceNotFoundException()
    if meeting.status == "closed":
        raise ConflictException("The agenda of a closed meeting cannot be edited directly.")
    existing = (await db.scalars(select(MeetingAgendaItem).where(MeetingAgendaItem.organization_id == organization.id, MeetingAgendaItem.meeting_id == meeting.id))).all()
    for row in existing:
        await db.delete(row)
    created = []
    for index, item in enumerate(payload.items, start=1):
        row = MeetingAgendaItem(
            organization_id=organization.id,
            meeting_id=meeting.id,
            position=index,
            title=item.title,
            description=item.description,
            presenter_name=item.presenter_name,
            status="draft",
        )
        db.add(row)
        created.append(row)
    await db.flush()
    await _audit(db, organization.id, account.id, request, "governance.meeting.agenda.update", "meeting", meeting.id)
    await db.commit()
    return {"data": [{"id": str(row.id), "position": row.position, "title": row.title} for row in created]}


@router.put(
    "/organizations/{organization_id}/meetings/{meeting_id}/participants",
    dependencies=[Depends(get_current_session)],
)
async def replace_meeting_participants(
    organization_id: UUID,
    meeting_id: UUID,
    payload: ParticipantsReplaceRequest,
    request: Request,
    organization: Organization = Depends(require_permission("roles:update")),
    account: User = Depends(get_current_account),
    db: AsyncSession = Depends(get_db),
) -> dict:
    del organization_id
    meeting = await db.scalar(select(Meeting).where(Meeting.organization_id == organization.id, Meeting.id == meeting_id))
    if meeting is None:
        raise ResourceNotFoundException()
    existing = (await db.scalars(select(MeetingParticipant).where(MeetingParticipant.organization_id == organization.id, MeetingParticipant.meeting_id == meeting.id))).all()
    for row in existing:
        await db.delete(row)
    created = []
    for participant in payload.participants:
        if participant.member_id is None and participant.user_id is None:
            raise ConflictException("A participant must reference a member or user.")
        row = MeetingParticipant(
            organization_id=organization.id,
            meeting_id=meeting.id,
            member_id=participant.member_id,
            user_id=participant.user_id,
            status=participant.status,
            apology_text=participant.apology_text,
        )
        db.add(row)
        created.append(row)
    await db.flush()
    await _audit(db, organization.id, account.id, request, "governance.meeting.participants.update", "meeting", meeting.id)
    await db.commit()
    return {"data": [{"id": str(row.id), "status": row.status} for row in created]}


@router.put(
    "/organizations/{organization_id}/meetings/{meeting_id}/attendance",
    dependencies=[Depends(get_current_session)],
)
async def replace_meeting_attendance(
    organization_id: UUID,
    meeting_id: UUID,
    payload: AttendanceReplaceRequest,
    request: Request,
    organization: Organization = Depends(require_permission("roles:update")),
    account: User = Depends(get_current_account),
    db: AsyncSession = Depends(get_db),
) -> dict:
    del organization_id
    meeting = await db.scalar(select(Meeting).where(Meeting.organization_id == organization.id, Meeting.id == meeting_id).with_for_update())
    if meeting is None:
        raise ResourceNotFoundException()
    if meeting.status == "closed":
        raise ConflictException("Attendance corrections after closure require a recorded correction workflow.")
    now = datetime.now(UTC)
    for item in payload.attendance:
        participant = await db.scalar(
            select(MeetingParticipant).where(
                MeetingParticipant.organization_id == organization.id,
                MeetingParticipant.id == item.participant_id,
                MeetingParticipant.meeting_id == meeting.id,
            )
        )
        if participant is None:
            raise ResourceNotFoundException()
        attendance = await db.scalar(
            select(MeetingAttendance).where(
                MeetingAttendance.organization_id == organization.id,
                MeetingAttendance.meeting_id == meeting.id,
                MeetingAttendance.participant_id == participant.id,
            )
        )
        if attendance is None:
            attendance = MeetingAttendance(
                organization_id=organization.id,
                meeting_id=meeting.id,
                participant_id=participant.id,
            )
        attendance.attendance_state = item.attendance_state
        attendance.attended = item.attendance_state in ("present", "proxy")
        attendance.proxy_id = item.proxy_id
        attendance.recorded_at = now
        db.add(attendance)
    await db.flush()
    await _audit(db, organization.id, account.id, request, "governance.meeting.attendance.update", "meeting", meeting.id)
    await db.commit()
    return {"data": {"meeting_id": str(meeting.id), "records_updated": len(payload.attendance)}}


@router.post(
    "/organizations/{organization_id}/meetings/{meeting_id}/quorum/evaluate",
    dependencies=[Depends(get_current_session)],
)
async def evaluate_meeting_quorum(
    organization_id: UUID,
    meeting_id: UUID,
    payload: QuorumEvaluateRequest,
    request: Request,
    organization: Organization = Depends(require_permission("roles:update")),
    account: User = Depends(get_current_account),
    db: AsyncSession = Depends(get_db),
) -> dict:
    del organization_id
    meeting = await db.scalar(select(Meeting).where(Meeting.organization_id == organization.id, Meeting.id == meeting_id).with_for_update())
    if meeting is None:
        raise ResourceNotFoundException()
    if payload.eligibility_source == "active_members":
        eligible = (await db.scalars(select(OrganizationMembership).where(OrganizationMembership.organization_id == organization.id, OrganizationMembership.status == "active"))).all()
        eligible_count = len(eligible)
    else:
        eligible_count = len((await db.scalars(select(MeetingParticipant).where(MeetingParticipant.organization_id == organization.id, MeetingParticipant.meeting_id == meeting.id))).all())
    attendance_rows = (await db.scalars(select(MeetingAttendance).where(MeetingAttendance.organization_id == organization.id, MeetingAttendance.meeting_id == meeting.id))).all()
    qualifying = sum(
        1 for row in attendance_rows
        if row.attendance_state == "present" or (payload.proxies_count and row.attendance_state == "proxy")
    )
    required = payload.minimum_count
    if payload.minimum_percentage is not None:
        percentage_required = (eligible_count * payload.minimum_percentage) / 100
        percentage_required = int(percentage_required) if percentage_required.is_integer() else int(percentage_required) + 1
        required = percentage_required if required is None else max(required, percentage_required)
    result = "satisfied" if qualifying >= (required or 1) else "not_satisfied"
    row = GovernanceQuorumEvaluation(
        organization_id=organization.id,
        meeting_id=meeting.id,
        rule_id=payload.quorum_rule_id or meeting.id,
        eligible_count=eligible_count,
        qualifying_count=qualifying,
        proxy_count=sum(1 for item in attendance_rows if item.attendance_state == "proxy"),
        result=result,
        evaluated_by=account.id,
        evaluated_at=datetime.now(UTC),
    )
    db.add(row)
    await db.flush()
    await _audit(db, organization.id, account.id, request, "governance.meeting.quorum.evaluate", "quorum_evaluation", row.id)
    await db.commit()
    return {"data": {"id": str(row.id), "result": result, "eligible_count": eligible_count, "qualifying_count": qualifying}}


@router.post(
    "/organizations/{organization_id}/meetings/{meeting_id}/motions",
    status_code=201,
    dependencies=[Depends(get_current_session)],
)
async def create_governance_motion(
    organization_id: UUID,
    meeting_id: UUID,
    payload: MotionCreateRequest,
    request: Request,
    organization: Organization = Depends(require_permission("roles:update")),
    account: User = Depends(get_current_account),
    db: AsyncSession = Depends(get_db),
) -> dict:
    del organization_id
    meeting = await db.scalar(select(Meeting).where(Meeting.organization_id == organization.id, Meeting.id == meeting_id))
    if meeting is None or meeting.status not in ("scheduled", "in_progress"):
        raise ConflictException("A motion can only be submitted for an active meeting.")
    row = GovernanceMotion(
        organization_id=organization.id,
        meeting_id=meeting.id,
        agenda_item_id=payload.agenda_item_id,
        title=payload.title.strip(),
        exact_text=payload.exact_text,
        proposer_id=account.id,
        seconder_id=payload.seconder_id,
        status="submitted",
    )
    db.add(row)
    await db.flush()
    await _audit(db, organization.id, account.id, request, "governance.motion.submit", "governance_motion", row.id)
    await db.commit()
    return {"data": {"id": str(row.id), "status": row.status}}


@router.patch(
    "/organizations/{organization_id}/governance/motions/{motion_id}",
    dependencies=[Depends(get_current_session)],
)
async def amend_governance_motion(
    organization_id: UUID,
    motion_id: UUID,
    payload: MotionAmendRequest,
    request: Request,
    organization: Organization = Depends(require_permission("roles:update")),
    account: User = Depends(get_current_account),
    db: AsyncSession = Depends(get_db),
) -> dict:
    del organization_id
    motion = await db.scalar(select(GovernanceMotion).where(GovernanceMotion.organization_id == organization.id, GovernanceMotion.id == motion_id).with_for_update())
    if motion is None:
        raise ResourceNotFoundException()
    if motion.status in ("closed", "adopted", "rejected", "withdrawn"):
        raise ConflictException("The motion cannot be amended after closure.")
    amendment = GovernanceMotionAmendment(
        organization_id=organization.id,
        motion_id=motion.id,
        exact_text=payload.exact_text,
        proposed_by=account.id,
        status="approved",
    )
    motion.exact_text = payload.exact_text
    db.add(amendment)
    await db.flush()
    await _audit(db, organization.id, account.id, request, "governance.motion.amend", "governance_motion", motion.id)
    await db.commit()
    return {"data": {"id": str(motion.id), "status": motion.status}}


@router.post(
    "/organizations/{organization_id}/governance/motions/{motion_id}/vote-sessions",
    status_code=201,
    dependencies=[Depends(get_current_session)],
)
async def open_governance_vote(
    organization_id: UUID,
    motion_id: UUID,
    payload: VoteSessionCreateRequest,
    request: Request,
    organization: Organization = Depends(require_permission("roles:update")),
    account: User = Depends(get_current_account),
    db: AsyncSession = Depends(get_db),
) -> dict:
    del organization_id
    motion = await db.scalar(select(GovernanceMotion).where(GovernanceMotion.organization_id == organization.id, GovernanceMotion.id == motion_id).with_for_update())
    if motion is None:
        raise ResourceNotFoundException()
    quorum = await db.scalar(
        select(GovernanceQuorumEvaluation)
        .where(GovernanceQuorumEvaluation.organization_id == organization.id, GovernanceQuorumEvaluation.meeting_id == motion.meeting_id)
        .order_by(GovernanceQuorumEvaluation.evaluated_at.desc())
    )
    if quorum is None or quorum.result != "satisfied":
        raise ConflictException("A satisfied quorum evaluation is required before voting.")
    existing = await db.scalar(select(GovernanceVoteSession).where(GovernanceVoteSession.organization_id == organization.id, GovernanceVoteSession.motion_id == motion.id))
    if existing is not None:
        raise ConflictException("A vote session already exists for this motion.")
    active_members = (await db.scalars(select(OrganizationMembership).where(OrganizationMembership.organization_id == organization.id, OrganizationMembership.status == "active"))).all()
    now = datetime.now(UTC)
    row = GovernanceVoteSession(
        organization_id=organization.id,
        motion_id=motion.id,
        quorum_evaluation_id=quorum.id,
        voting_method=payload.voting_method,
        secrecy_mode=payload.secrecy_mode,
        majority_type=payload.majority_type,
        eligible_voter_count=len(active_members),
        opens_at=now,
        closes_at=payload.closes_at,
        status="open",
        opened_by=account.id,
    )
    db.add(row)
    await db.flush()
    for membership in active_members:
        db.add(
            GovernanceEligibleVoter(
                organization_id=organization.id,
                vote_session_id=row.id,
                user_id=membership.user_id,
                snapshot_at=now,
            )
        )
    motion.status = "votable"
    await _audit(db, organization.id, account.id, request, "governance.vote.open", "governance_vote_session", row.id)
    await db.commit()
    return {"data": {"id": str(row.id), "status": row.status, "eligible_voter_count": row.eligible_voter_count}}


@router.post(
    "/organizations/{organization_id}/governance/vote-sessions/{session_id}/ballots",
    dependencies=[Depends(get_current_session)],
)
async def cast_governance_ballot(
    organization_id: UUID,
    session_id: UUID,
    payload: BallotRequest,
    request: Request,
    organization: Organization = Depends(get_organization_context),
    account: User = Depends(get_current_account),
    db: AsyncSession = Depends(get_db),
) -> dict:
    del organization_id
    session = await db.scalar(select(GovernanceVoteSession).where(GovernanceVoteSession.organization_id == organization.id, GovernanceVoteSession.id == session_id).with_for_update())
    if session is None:
        raise ResourceNotFoundException()
    if session.status != "open":
        raise ConflictException("The vote session is not open.")
    if session.closes_at is not None and session.closes_at <= datetime.now(UTC):
        raise ConflictException("The ballot deadline has passed.")
    eligible = await db.scalar(
        select(GovernanceEligibleVoter).where(
            GovernanceEligibleVoter.organization_id == organization.id,
            GovernanceEligibleVoter.vote_session_id == session.id,
            GovernanceEligibleVoter.user_id == account.id,
        )
    )
    if eligible is None:
        raise AuthorizationDeniedException()
    existing = await db.scalar(
        select(GovernanceBallot).where(
            GovernanceBallot.organization_id == organization.id,
            GovernanceBallot.vote_session_id == session.id,
            GovernanceBallot.eligible_voter_id == eligible.id,
        )
    )
    if existing is not None:
        raise ConflictException("A ballot has already been cast. Re-voting is not available without a correction workflow.")
    ballot = GovernanceBallot(
        organization_id=organization.id,
        vote_session_id=session.id,
        eligible_voter_id=eligible.id,
        choice=payload.choice,
        status="valid",
        cast_at=datetime.now(UTC),
    )
    db.add(ballot)
    await db.flush()
    await _audit(db, organization.id, account.id, request, "governance.vote.cast", "governance_vote_session", session.id)
    await db.commit()
    return {"data": {"status": "cast", "session_id": str(session.id)}}


@router.post(
    "/organizations/{organization_id}/governance/vote-sessions/{session_id}/close",
    dependencies=[Depends(get_current_session)],
)
async def close_governance_vote(
    organization_id: UUID,
    session_id: UUID,
    request: Request,
    organization: Organization = Depends(require_permission("roles:update")),
    account: User = Depends(get_current_account),
    db: AsyncSession = Depends(get_db),
) -> dict:
    del organization_id
    session = await db.scalar(select(GovernanceVoteSession).where(GovernanceVoteSession.organization_id == organization.id, GovernanceVoteSession.id == session_id).with_for_update())
    if session is None:
        raise ResourceNotFoundException()
    if session.status != "open":
        raise ConflictException("The vote session is not open.")
    ballots = (await db.scalars(select(GovernanceBallot).where(GovernanceBallot.organization_id == organization.id, GovernanceBallot.vote_session_id == session.id))).all()
    counts = {"for": 0, "against": 0, "abstain": 0, "invalid": 0}
    for ballot in ballots:
        key = ballot.choice if ballot.choice in counts else "invalid"
        counts[key] += 1
    if session.majority_type == "unanimous":
        outcome = "adopted" if counts["against"] == 0 and counts["invalid"] == 0 and counts["abstain"] == 0 and counts["for"] > 0 else ("tied" if counts["for"] == counts["against"] else "rejected")
    elif session.majority_type == "supermajority":
        outcome = "adopted" if counts["for"] * 3 >= 2 * (counts["for"] + counts["against"]) and counts["for"] > 0 else ("tied" if counts["for"] == counts["against"] else "rejected")
    elif session.majority_type == "absolute":
        outcome = "adopted" if counts["for"] * 2 > session.eligible_voter_count else ("tied" if counts["for"] == counts["against"] else "rejected")
    else:
        outcome = "adopted" if counts["for"] > counts["against"] else ("tied" if counts["for"] == counts["against"] else "rejected")
    now = datetime.now(UTC)
    result = GovernanceVoteResult(
        organization_id=organization.id,
        vote_session_id=session.id,
        for_count=counts["for"],
        against_count=counts["against"],
        abstain_count=counts["abstain"],
        invalid_count=counts["invalid"],
        eligible_count=session.eligible_voter_count,
        outcome=outcome,
        explanation=f"majority_type={session.majority_type}; ballots={len(ballots)}",
        closed_at=now,
    )
    session.status = "closed"
    session.closed_by = account.id
    session.closes_at = now
    motion = await db.scalar(select(GovernanceMotion).where(GovernanceMotion.organization_id == organization.id, GovernanceMotion.id == session.motion_id).with_for_update())
    if motion is not None:
        motion.status = "adopted" if outcome == "adopted" else ("rejected" if outcome == "rejected" else "tied")
    db.add(result)
    await db.flush()
    await _audit(db, organization.id, account.id, request, "governance.vote.close", "governance_vote_session", session.id)
    await db.commit()
    return {"data": {"outcome": outcome, "for": counts["for"], "against": counts["against"], "abstain": counts["abstain"], "invalid": counts["invalid"]}}


@router.post(
    "/organizations/{organization_id}/meetings/{meeting_id}/resolutions",
    status_code=201,
    dependencies=[Depends(get_current_session)],
)
async def create_governance_resolution(
    organization_id: UUID,
    meeting_id: UUID,
    payload: ResolutionCreateRequest,
    request: Request,
    organization: Organization = Depends(require_permission("roles:update")),
    account: User = Depends(get_current_account),
    db: AsyncSession = Depends(get_db),
) -> dict:
    del organization_id
    meeting = await db.scalar(select(Meeting).where(Meeting.organization_id == organization.id, Meeting.id == meeting_id))
    if meeting is None:
        raise ResourceNotFoundException()
    row = MeetingResolution(
        organization_id=organization.id,
        meeting_id=meeting.id,
        title=payload.title.strip(),
        content=payload.content,
        resolution_number=payload.resolution_number,
        status="recorded",
    )
    db.add(row)
    await db.flush()
    await _audit(db, organization.id, account.id, request, "governance.resolution.record", "meeting_resolution", row.id)
    await db.commit()
    return {"data": {"id": str(row.id), "status": row.status}}


@router.post(
    "/organizations/{organization_id}/governance/resolutions/{resolution_id}/decision",
    dependencies=[Depends(get_current_session)],
)
async def decide_governance_resolution(
    organization_id: UUID,
    resolution_id: UUID,
    payload: ResolutionDecisionRequest,
    request: Request,
    organization: Organization = Depends(require_permission("roles:update")),
    account: User = Depends(get_current_account),
    db: AsyncSession = Depends(get_db),
) -> dict:
    del organization_id
    row = await db.scalar(select(MeetingResolution).where(MeetingResolution.organization_id == organization.id, MeetingResolution.id == resolution_id).with_for_update())
    if row is None:
        raise ResourceNotFoundException()
    if row.status in ("approved", "superseded", "reversed") and payload.decision not in ("superseded", "reversed"):
        raise ConflictException("Approved resolutions cannot be edited directly.")
    row.status = {"approved": "approved", "rejected": "rejected", "superseded": "superseded", "reversed": "reversed"}[payload.decision]
    if payload.decision == "approved":
        row.approved_by = account.id
        row.approved_at = datetime.now(UTC)
    await _audit(db, organization.id, account.id, request, f"governance.resolution.{payload.decision}", "meeting_resolution", row.id)
    await db.commit()
    return {"data": {"id": str(row.id), "status": row.status}}


@router.get("/organizations/{organization_id}/actions")
async def list_governance_actions(
    organization_id: UUID,
    organization: Organization = Depends(require_permission("memberships:read")),
    db: AsyncSession = Depends(get_db),
) -> dict:
    del organization_id
    rows = (await db.scalars(select(MeetingActionItem).where(MeetingActionItem.organization_id == organization.id).order_by(MeetingActionItem.due_date.asc().nulls_last()))).all()
    return {"data": [{"id": str(row.id), "title": row.title, "status": row.status, "due_date": row.due_date.isoformat() if row.due_date else None} for row in rows]}


@router.post(
    "/organizations/{organization_id}/meetings/{meeting_id}/actions",
    status_code=201,
    dependencies=[Depends(get_current_session)],
)
async def create_governance_action(
    organization_id: UUID,
    meeting_id: UUID,
    payload: ActionCreateRequest,
    request: Request,
    organization: Organization = Depends(require_permission("roles:update")),
    account: User = Depends(get_current_account),
    db: AsyncSession = Depends(get_db),
) -> dict:
    del organization_id
    meeting = await db.scalar(select(Meeting).where(Meeting.organization_id == organization.id, Meeting.id == meeting_id))
    if meeting is None:
        raise ResourceNotFoundException()
    if payload.assignee_user_id is None and payload.assignee_member_id is None:
        raise ConflictException("Provide exactly one accountable assignee.")
    row = MeetingActionItem(
        organization_id=organization.id,
        meeting_id=meeting.id,
        resolution_id=payload.resolution_id,
        title=payload.title.strip(),
        assignee_user_id=payload.assignee_user_id,
        assignee_member_id=payload.assignee_member_id,
        due_date=payload.due_date,
        evidence_requirement=payload.evidence_requirement,
        status="open",
    )
    db.add(row)
    await db.flush()
    if payload.assignee_user_id is not None:
        await _notify(db, organization.id, payload.assignee_user_id, "Action assigned", payload.title, {"action_id": str(row.id), "event": "action.assigned"})
    await _audit(db, organization.id, account.id, request, "governance.action.assign", "meeting_action_item", row.id)
    await db.commit()
    return {"data": {"id": str(row.id), "title": row.title, "status": row.status}}


@router.patch(
    "/organizations/{organization_id}/governance/actions/{action_id}",
    dependencies=[Depends(get_current_session)],
)
async def update_governance_action(
    organization_id: UUID,
    action_id: UUID,
    payload: ActionUpdateRequest,
    request: Request,
    organization: Organization = Depends(get_organization_context),
    account: User = Depends(get_current_account),
    db: AsyncSession = Depends(get_db),
) -> dict:
    del organization_id
    await _active_membership(db, organization.id, account.id)
    row = await db.scalar(select(MeetingActionItem).where(MeetingActionItem.organization_id == organization.id, MeetingActionItem.id == action_id).with_for_update())
    if row is None:
        raise ResourceNotFoundException()
    if payload.title is not None:
        row.title = payload.title.strip()
    if payload.due_date is not None:
        row.due_date = payload.due_date
    if payload.status is not None:
        if row.status == "completed_verified" and payload.status not in ("completed_verified", "reopened", "closed"):
            raise ConflictException("Verified actions cannot be changed directly.")
        row.status = payload.status
    await db.flush()
    await _audit(db, organization.id, account.id, request, "governance.action.update", "meeting_action_item", row.id)
    await db.commit()
    return {"data": {"id": str(row.id), "status": row.status}}


@router.post(
    "/organizations/{organization_id}/governance/actions/{action_id}/evidence",
    dependencies=[Depends(get_current_session)],
)
async def submit_governance_action_evidence(
    organization_id: UUID,
    action_id: UUID,
    payload: ActionEvidenceRequest,
    request: Request,
    organization: Organization = Depends(get_organization_context),
    account: User = Depends(get_current_account),
    db: AsyncSession = Depends(get_db),
) -> dict:
    del organization_id
    await _active_membership(db, organization.id, account.id)
    action = await db.scalar(select(MeetingActionItem).where(MeetingActionItem.organization_id == organization.id, MeetingActionItem.id == action_id).with_for_update())
    if action is None:
        raise ResourceNotFoundException()
    if action.assignee_user_id is not None and action.assignee_user_id != account.id:
        raise AuthorizationDeniedException()
    evidence = GovernanceActionEvidence(
        organization_id=organization.id,
        action_id=action.id,
        evidence_type=payload.evidence_type,
        content=payload.content,
        document_id=payload.document_id,
        submitted_by=account.id,
        status="submitted",
    )
    action.status = "completed_pending_verification" if action.evidence_requirement != "none" else "completed_verified"
    if action.status == "completed_verified":
        action.completed_at = datetime.now(UTC)
        action.verified_by = account.id
    db.add(evidence)
    await db.flush()
    await _audit(db, organization.id, account.id, request, "governance.action.evidence.submit", "governance_action_evidence", evidence.id)
    await db.commit()
    return {"data": {"id": str(evidence.id), "status": evidence.status, "action_status": action.status}}


@router.post(
    "/organizations/{organization_id}/governance/actions/{action_id}/verification",
    dependencies=[Depends(get_current_session)],
)
async def verify_governance_action(
    organization_id: UUID,
    action_id: UUID,
    payload: ActionVerificationRequest,
    request: Request,
    organization: Organization = Depends(require_permission("roles:update")),
    account: User = Depends(get_current_account),
    db: AsyncSession = Depends(get_db),
) -> dict:
    del organization_id
    action = await db.scalar(select(MeetingActionItem).where(MeetingActionItem.organization_id == organization.id, MeetingActionItem.id == action_id).with_for_update())
    if action is None:
        raise ResourceNotFoundException()
    if action.assignee_user_id == account.id:
        raise AuthorizationDeniedException()
    evidence = await db.scalar(
        select(GovernanceActionEvidence)
        .where(GovernanceActionEvidence.organization_id == organization.id, GovernanceActionEvidence.action_id == action.id)
        .order_by(GovernanceActionEvidence.created_at.desc())
    )
    if evidence is None:
        raise ConflictException("No action evidence is available for verification.")
    evidence.status = "approved" if payload.decision == "approved" else "rejected"
    evidence.reviewed_by = account.id
    evidence.reviewed_at = datetime.now(UTC)
    evidence.review_reason = payload.reason
    if payload.decision == "approved":
        action.status = "completed_verified"
        action.completed_at = datetime.now(UTC)
        action.verified_by = account.id
    else:
        action.status = "in_progress"
    await db.flush()
    await _audit(db, organization.id, account.id, request, "governance.action.evidence.verify", "meeting_action_item", action.id)
    await db.commit()
    return {"data": {"action_status": action.status, "evidence_status": evidence.status}}

