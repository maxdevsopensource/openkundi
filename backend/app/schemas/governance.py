from datetime import date, datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field


class StructureCreateRequest(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=4000)


class StructureUpdateRequest(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=4000)
    status: Literal["draft", "active", "archived"] | None = None


class BodyRequest(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    body_type: Literal["general", "board", "committee", "subcommittee", "assembly"] = "committee"


class PositionRequest(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    position_type: Literal["elected", "appointed", "committee", "custom"] = "custom"


class TermRequest(BaseModel):
    starts_on: date
    ends_on: date | None = None
    term_number: int = Field(default=1, ge=1)
    source_decision_id: UUID | None = None


class AppointmentRequest(BaseModel):
    member_id: UUID | None = None
    membership_id: UUID | None = None
    term_id: UUID | None = None
    assignment_type: Literal["elected", "appointed", "acting", "interim"] = "appointed"
    effective_at: datetime
    source_decision_id: UUID | None = None
    reason: str | None = Field(default=None, max_length=4000)


class AppointmentDecisionRequest(BaseModel):
    decision: Literal["approved", "rejected"]
    reason: str | None = Field(default=None, max_length=4000)


class RemovalRequest(BaseModel):
    reason: str = Field(min_length=1, max_length=4000)
    effective_at: datetime
    source_decision_id: UUID | None = None


class MeetingCreateRequest(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    body_id: UUID | None = None
    meeting_type: Literal["general", "committee", "board", "subcommittee", "special", "emergency"] = "general"
    purpose: str | None = Field(default=None, max_length=4000)
    starts_at: datetime
    ends_at: datetime | None = None
    timezone: str = "Africa/Nairobi"
    location: str | None = Field(default=None, max_length=500)
    meeting_method: Literal["in_person", "virtual", "hybrid"] = "in_person"


class MeetingUpdateRequest(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    purpose: str | None = Field(default=None, max_length=4000)
    starts_at: datetime | None = None
    ends_at: datetime | None = None
    location: str | None = Field(default=None, max_length=500)
    meeting_method: Literal["in_person", "virtual", "hybrid"] | None = None
    status: Literal["draft", "scheduled", "in_progress", "closed", "cancelled"] | None = None


class AgendaItemRequest(BaseModel):
    title: str = Field(min_length=1, max_length=300)
    description: str | None = Field(default=None, max_length=4000)
    presenter_name: str | None = Field(default=None, max_length=200)


class AgendaReplaceRequest(BaseModel):
    items: list[AgendaItemRequest]


class ParticipantRequest(BaseModel):
    member_id: UUID | None = None
    membership_id: UUID | None = None
    user_id: UUID | None = None
    status: Literal["invited", "accepted", "declined", "attended", "apologized", "absent"] = "invited"
    apology_text: str | None = Field(default=None, max_length=4000)


class ParticipantsReplaceRequest(BaseModel):
    participants: list[ParticipantRequest]


class AttendanceRequest(BaseModel):
    participant_id: UUID
    attendance_state: Literal["present", "absent", "apology", "excused", "proxy"]
    proxy_id: UUID | None = None
    reason: str | None = Field(default=None, max_length=4000)


class AttendanceReplaceRequest(BaseModel):
    attendance: list[AttendanceRequest]


class QuorumEvaluateRequest(BaseModel):
    quorum_rule_id: UUID | None = None
    minimum_count: int | None = Field(default=None, ge=1)
    minimum_percentage: float | None = Field(default=None, ge=0, le=100)
    eligibility_source: Literal["active_members", "body_members", "meeting_participants"] = "active_members"
    proxies_count: bool = False
    apologies_count: bool = False


class MotionCreateRequest(BaseModel):
    agenda_item_id: UUID | None = None
    title: str = Field(min_length=1, max_length=300)
    exact_text: str = Field(min_length=1, max_length=10000)
    seconder_id: UUID | None = None


class MotionAmendRequest(BaseModel):
    exact_text: str = Field(min_length=1, max_length=10000)


class VoteSessionCreateRequest(BaseModel):
    voting_method: Literal["open", "roll_call", "secret", "electronic"] = "open"
    secrecy_mode: Literal["open", "recorded", "secret"] = "open"
    majority_type: Literal["simple", "absolute", "supermajority", "unanimous"] = "simple"
    closes_at: datetime | None = None


class BallotRequest(BaseModel):
    choice: Literal["for", "against", "abstain", "invalid"]


class ResolutionCreateRequest(BaseModel):
    title: str = Field(min_length=1, max_length=300)
    content: str = Field(min_length=1, max_length=10000)
    resolution_number: str | None = Field(default=None, max_length=100)


class ResolutionDecisionRequest(BaseModel):
    decision: Literal["approved", "rejected", "superseded", "reversed"]
    reason: str | None = Field(default=None, max_length=4000)


class ActionCreateRequest(BaseModel):
    resolution_id: UUID | None = None
    title: str = Field(min_length=1, max_length=300)
    assignee_user_id: UUID | None = None
    assignee_member_id: UUID | None = None
    due_date: date | None = None
    evidence_requirement: Literal["none", "text", "document", "review"] = "none"


class ActionUpdateRequest(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=300)
    status: Literal["open", "accepted", "in_progress", "blocked", "completed_pending_verification", "completed_verified", "closed", "cancelled", "reopened"] | None = None
    due_date: date | None = None


class ActionEvidenceRequest(BaseModel):
    evidence_type: Literal["text", "document", "reference"] = "text"
    content: str = Field(min_length=1, max_length=10000)
    document_id: UUID | None = None


class ActionVerificationRequest(BaseModel):
    decision: Literal["approved", "rejected"]
    reason: str | None = Field(default=None, max_length=4000)
