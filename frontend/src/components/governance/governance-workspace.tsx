"use client";

import { useCallback, useEffect, useState } from "react";
import { apiData, ApiError } from "@/lib/api";
import { useWorkspace } from "@/components/layout/workspace-provider";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { EmptyState } from "@/components/ui/empty-state";
import { Feedback } from "@/components/ui/feedback";
import { Icon } from "@/components/ui/icon";
import { OpenKundiLoader } from "@/components/ui/openkundi-loader";
import { StatusBadge } from "@/components/ui/status-badge";

type Structure = {
  id: string;
  name: string;
  description: string | null;
  status: string;
};

type Position = {
  id: string;
  name: string;
  position_type: string;
  status: string;
};

type Meeting = {
  id: string;
  title: string;
  status: string;
  starts_at: string;
  ends_at: string | null;
};

type Action = {
  id: string;
  title: string;
  status: string;
  due_date: string | null;
};

type Membership = {
  id: string;
  user_id: string;
  status: string;
};

type GovernanceData = {
  structures: Structure[];
  meetings: Meeting[];
  actions: Action[];
  memberships: Membership[];
};

type Perform = <T>(
  operation: () => Promise<T>,
  successMessage: string,
  onSuccess?: (value: T) => void | Promise<void>,
) => Promise<void>;

const emptyData: GovernanceData = {
  structures: [],
  meetings: [],
  actions: [],
  memberships: [],
};

function useFormValue(form: HTMLFormElement, name: string): string {
  return String(new FormData(form).get(name) ?? "").trim();
}

function postData<T>(path: string, method: string, data: unknown): Promise<T> {
  return apiData<T>(path, {
    method,
    body: JSON.stringify(data),
  }).then((response) => response.data);
}

export function GovernanceWorkspace() {
  const { selectedOrganization, permissions, account } = useWorkspace();
  const [data, setData] = useState<GovernanceData>(emptyData);
  const [loading, setLoading] = useState(false);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [feedback, setFeedback] = useState<{ kind: "success" | "error"; text: string } | null>(null);
  const [selectedStructureId, setSelectedStructureId] = useState("");
  const [selectedMeetingId, setSelectedMeetingId] = useState("");
  const [positions, setPositions] = useState<Position[]>([]);
  const [meetingParticipants, setMeetingParticipants] = useState<Array<{ id: string; user_id: string }>>([]);
  const [motionId, setMotionId] = useState("");
  const [voteSessionId, setVoteSessionId] = useState("");
  const [resolutionId, setResolutionId] = useState("");

  const refresh = useCallback(async () => {
    if (!selectedOrganization) return;
    setLoading(true);
    setLoadError(null);
    try {
      const orgId = selectedOrganization.id;
      const [structures, meetings, actions, memberships] = await Promise.all([
        apiData<Structure[]>(`/organizations/${orgId}/governance/structures`),
        apiData<Meeting[]>(`/organizations/${orgId}/meetings`),
        apiData<Action[]>(`/organizations/${orgId}/actions`),
        apiData<Membership[]>(`/organizations/${orgId}/memberships`),
      ]);
      setData({
        structures: structures.data,
        meetings: meetings.data,
        actions: actions.data,
        memberships: memberships.data,
      });
      setSelectedStructureId((current) =>
        structures.data.some((structure) => structure.id === current)
          ? current
          : structures.data[0]?.id ?? "",
      );
      setSelectedMeetingId((current) =>
        meetings.data.some((meeting) => meeting.id === current)
          ? current
          : meetings.data[0]?.id ?? "",
      );
    } catch (caught) {
      setLoadError(caught instanceof ApiError
        ? caught.message
        : "Governance information could not be loaded.");
      setData(emptyData);
    } finally {
      setLoading(false);
    }
  }, [selectedOrganization]);

  useEffect(() => {
    void refresh();
  }, [refresh]);

  useEffect(() => {
    if (!selectedOrganization || !selectedStructureId) {
      setPositions([]);
      return;
    }
    let active = true;
    void apiData<Position[]>(
      `/organizations/${selectedOrganization.id}/governance/structures/${selectedStructureId}/positions`,
    ).then((response) => {
      if (active) setPositions(response.data);
    }).catch((caught: unknown) => {
      if (active) {
        setPositions([]);
        setLoadError(caught instanceof Error ? caught.message : "Positions could not be loaded.");
      }
    });
    return () => {
      active = false;
    };
  }, [selectedOrganization, selectedStructureId]);

  const perform: Perform = async (operation, successMessage, onSuccess) => {
    setBusy(true);
    setFeedback(null);
    try {
      const result = await operation();
      await onSuccess?.(result);
      setFeedback({ kind: "success", text: successMessage });
      await refresh();
    } catch (caught) {
      setFeedback({
        kind: "error",
        text: caught instanceof Error ? caught.message : "The operation could not be completed.",
      });
    } finally {
      setBusy(false);
    }
  };

  if (!selectedOrganization) {
    return (
      <EmptyState
        description="Select an organization from the workspace menu before viewing its governance records."
        icon="building"
        title="Choose an organization"
      />
    );
  }

  if (!permissions.has("memberships:read")) {
    return (
      <Feedback kind="error" role="alert">
        Your account does not have permission to view governance records in this organization.
      </Feedback>
    );
  }

  return (
    <div className="page-stack governance-workspace">
      <section className="page-heading">
        <div>
          <p className="eyebrow">{selectedOrganization.name}</p>
          <h1>Governance</h1>
          <p className="page-heading__description">
            Keep the organization’s structure, meeting decisions and assigned responsibilities together.
          </p>
        </div>
        <Button
          className="button--secondary"
          disabled={loading}
          onClick={() => void refresh()}
          type="button"
          variant="secondary"
        >
          <Icon name="activity" size={16} />
          Refresh
        </Button>
      </section>

      {loadError && <Feedback kind="error">{loadError}</Feedback>}
      {feedback && <Feedback kind={feedback.kind}>{feedback.text}</Feedback>}
      {loading ? (
        <Card><OpenKundiLoader label="Loading governance records" /></Card>
      ) : (
        <>
          <StructurePanel
            data={data}
            positions={positions}
            selectedStructureId={selectedStructureId}
            canManage={permissions.has("roles:update")}
            busy={busy}
            perform={perform}
            onSelectStructure={setSelectedStructureId}
            onPositionCreated={async () => {
              const response = await apiData<Position[]>(
                `/organizations/${selectedOrganization.id}/governance/structures/${selectedStructureId}/positions`,
              );
              setPositions(response.data);
            }}
            organizationId={selectedOrganization.id}
          />
          <MeetingPanel
            meetings={data.meetings}
            memberships={data.memberships}
            participants={meetingParticipants}
            selectedMeetingId={selectedMeetingId}
            selectedMeeting={data.meetings.find((meeting) => meeting.id === selectedMeetingId) ?? null}
            motionId={motionId}
            voteSessionId={voteSessionId}
            resolutionId={resolutionId}
            accountId={account?.id ?? ""}
            canManage={permissions.has("roles:update")}
            busy={busy}
            perform={perform}
            organizationId={selectedOrganization.id}
            onSelectMeeting={(id) => {
              setSelectedMeetingId(id);
              setMeetingParticipants([]);
              setMotionId("");
              setVoteSessionId("");
              setResolutionId("");
            }}
            onParticipants={(participants) => setMeetingParticipants(participants)}
            onMotion={(id) => setMotionId(id)}
            onVoteSession={(id) => setVoteSessionId(id)}
            onResolution={(id) => setResolutionId(id)}
          />
          <ActionsPanel
            actions={data.actions}
            meetings={data.meetings}
            accountId={account?.id ?? ""}
            canManage={permissions.has("roles:update")}
            busy={busy}
            perform={perform}
            organizationId={selectedOrganization.id}
          />
        </>
      )}
    </div>
  );
}

function StructurePanel({
  data,
  positions,
  selectedStructureId,
  canManage,
  busy,
  perform,
  onSelectStructure,
  onPositionCreated,
  organizationId,
}: {
  data: GovernanceData;
  positions: Position[];
  selectedStructureId: string;
  canManage: boolean;
  busy: boolean;
  perform: Perform;
  onSelectStructure: (id: string) => void;
  onPositionCreated: () => Promise<void>;
  organizationId: string;
}) {
  const [createdBody, setCreatedBody] = useState<string | null>(null);
  const selectedStructure = data.structures.find((structure) => structure.id === selectedStructureId);

  return (
    <section aria-labelledby="governance-structure-heading" className="governance-section">
      <div className="governance-section__heading">
        <div>
          <p className="eyebrow">Organization setup</p>
          <h2 id="governance-structure-heading">Structure and leadership</h2>
        </div>
        <StatusBadge>{`${data.structures.length} structure${data.structures.length === 1 ? "" : "s"}`}</StatusBadge>
      </div>

      <Card>
        {data.structures.length === 0 ? (
          <EmptyState
            compact
            description="Start with a draft structure. Governance positions do not grant application permissions."
            icon="building"
            title="No governance structure yet"
          />
        ) : (
          <div className="governance-record-list">
            {data.structures.map((structure) => (
              <button
                aria-pressed={selectedStructureId === structure.id}
                className={`governance-record${selectedStructureId === structure.id ? " governance-record--selected" : ""}`}
                key={structure.id}
                onClick={() => onSelectStructure(structure.id)}
                type="button"
              >
                <span>
                  <strong>{structure.name}</strong>
                  <small>{structure.description || "No description"} · {structure.status}</small>
                </span>
                <Icon name="chevron-right" />
              </button>
            ))}
          </div>
        )}
        {canManage && (
          <form
            className="governance-form governance-form--inline"
            onSubmit={(event) => {
              event.preventDefault();
              const form = event.currentTarget;
              const name = useFormValue(form, "name");
              const description = useFormValue(form, "description");
              if (!name) return;
              void perform(
                () => postData<Structure>(`/organizations/${organizationId}/governance/structures`, "POST", {
                  name,
                  description: description || null,
                }),
                "Draft governance structure created.",
                (created) => onSelectStructure(created.id),
              );
              form.reset();
            }}
          >
            <label className="field">
              <span className="field__label">Structure name</span>
              <input className="field__input" maxLength={200} name="name" placeholder="e.g. CBO governance" required />
            </label>
            <label className="field">
              <span className="field__label">Description (optional)</span>
              <input className="field__input" maxLength={4000} name="description" />
            </label>
            <Button disabled={busy} type="submit"><Icon name="check" size={16} />Create draft</Button>
          </form>
        )}
      </Card>

      {selectedStructure && (
        <div className="governance-detail-grid">
          <Card>
            <div className="panel-heading">
              <div><h3>{selectedStructure.name}</h3><p>Positions in this structure</p></div>
            </div>
            {positions.length === 0 ? (
              <EmptyState compact description="Add organization-defined offices; office titles remain separate from system access." icon="user" title="No positions recorded" />
            ) : (
              <ul className="governance-list">
                {positions.map((position) => (
                  <li key={position.id}>
                    <span><strong>{position.name}</strong><small>{position.position_type} · {position.status}</small></span>
                  </li>
                ))}
              </ul>
            )}
            {canManage && (
              <form className="governance-form" onSubmit={(event) => {
                event.preventDefault();
                const form = event.currentTarget;
                const name = useFormValue(form, "position_name");
                const positionType = useFormValue(form, "position_type");
                void perform(
                  () => postData(`/organizations/${organizationId}/governance/structures/${selectedStructure.id}/positions`, "POST", {
                    name,
                    position_type: positionType,
                  }),
                  "Position added to the structure.",
                  onPositionCreated,
                );
                form.reset();
              }}>
                <label className="field">
                  <span className="field__label">Add position</span>
                  <input className="field__input" maxLength={200} name="position_name" placeholder="e.g. Treasurer" required />
                </label>
                <label className="field">
                  <span className="field__label">Position basis</span>
                  <select className="field__input" defaultValue="custom" name="position_type">
                    <option value="elected">Elected</option>
                    <option value="appointed">Appointed</option>
                    <option value="committee">Committee</option>
                    <option value="custom">Organization-defined</option>
                  </select>
                </label>
                <Button disabled={busy} type="submit" variant="secondary">Add position</Button>
              </form>
            )}
            {canManage && (
              <form className="governance-form governance-form--divider" onSubmit={(event) => {
                event.preventDefault();
                const form = event.currentTarget;
                const name = useFormValue(form, "body_name");
                const bodyType = useFormValue(form, "body_type");
                void perform(
                  () => postData<{ id: string; name: string; body_type: string }>(
                    `/organizations/${organizationId}/governance/structures/${selectedStructure.id}/bodies`,
                    "POST",
                    { name, body_type: bodyType },
                  ),
                  "Governance body created.",
                  (body) => setCreatedBody(`${body.name} (${body.body_type})`),
                );
                form.reset();
              }}>
                <h3>Add committee or governance body</h3>
                <label className="field"><span className="field__label">Body name</span><input className="field__input" maxLength={200} name="body_name" required /></label>
                <label className="field"><span className="field__label">Body type</span>
                  <select className="field__input" name="body_type"><option value="committee">Committee</option><option value="subcommittee">Subcommittee</option><option value="board">Board</option><option value="assembly">Assembly</option><option value="general">General</option></select>
                </label>
                <Button disabled={busy} type="submit" variant="secondary">Add body</Button>
                {createdBody && <p className="field__hint">Created: {createdBody}. Body listing is not available from the current API.</p>}
              </form>
            )}
          </Card>
          <Card>
            <div className="panel-heading">
              <div><h3>Terms and appointments</h3><p>Propose records for the selected position</p></div>
            </div>
            {canManage && positions.length > 0 ? (
              <>
                <form className="governance-form" onSubmit={(event) => {
                  event.preventDefault();
                  const form = event.currentTarget;
                  const positionId = useFormValue(form, "position_id");
                  const start = useFormValue(form, "starts_on");
                  const end = useFormValue(form, "ends_on");
                  void perform(
                    () => postData(`/organizations/${organizationId}/governance/positions/${positionId}/terms`, "POST", {
                      starts_on: start,
                      ends_on: end || null,
                      term_number: Number(useFormValue(form, "term_number") || 1),
                    }),
                    "Term recorded.",
                  );
                  form.reset();
                }}>
                  <label className="field"><span className="field__label">Position</span>
                    <select className="field__input" name="position_id">{positions.map((position) => <option key={position.id} value={position.id}>{position.name}</option>)}</select>
                  </label>
                  <div className="governance-form__row">
                    <label className="field"><span className="field__label">Starts</span><input className="field__input" name="starts_on" required type="date" /></label>
                    <label className="field"><span className="field__label">Ends (optional)</span><input className="field__input" name="ends_on" type="date" /></label>
                  </div>
                  <label className="field"><span className="field__label">Term number</span><input className="field__input" defaultValue="1" min="1" name="term_number" required type="number" /></label>
                  <Button disabled={busy} type="submit" variant="secondary">Record term</Button>
                </form>
                <form className="governance-form governance-form--divider" onSubmit={(event) => {
                  event.preventDefault();
                  const form = event.currentTarget;
                  const positionId = useFormValue(form, "appointment_position_id");
                  void perform(
                    () => postData<{ id: string; state: string }>(
                      `/organizations/${organizationId}/governance/positions/${positionId}/appointments`,
                      "POST",
                      {
                        membership_id: useFormValue(form, "membership_id"),
                        assignment_type: useFormValue(form, "assignment_type"),
                        effective_at: new Date(`${useFormValue(form, "effective_date")}T00:00:00`).toISOString(),
                        reason: useFormValue(form, "reason") || null,
                      },
                    ),
                    "Appointment request submitted. It remains pending a separate decision.",
                  );
                  form.reset();
                }}>
                  <label className="field"><span className="field__label">Propose appointment</span>
                    <select className="field__input" name="appointment_position_id">{positions.map((position) => <option key={position.id} value={position.id}>{position.name}</option>)}</select>
                  </label>
                  <label className="field"><span className="field__label">Active membership</span>
                    <select className="field__input" name="membership_id" required>
                      {data.memberships.filter((membership) => membership.status === "active").map((membership) => (
                        <option key={membership.id} value={membership.id}>Account ending {membership.user_id.slice(0, 8)}</option>
                      ))}
                    </select>
                  </label>
                  <div className="governance-form__row">
                    <label className="field"><span className="field__label">Appointment type</span>
                      <select className="field__input" name="assignment_type"><option value="appointed">Appointed</option><option value="elected">Elected</option><option value="acting">Acting</option><option value="interim">Interim</option></select>
                    </label>
                    <label className="field"><span className="field__label">Effective date</span><input className="field__input" name="effective_date" required type="date" /></label>
                  </div>
                  <label className="field"><span className="field__label">Reason or decision reference (optional)</span><input className="field__input" maxLength={4000} name="reason" /></label>
                  <Button disabled={busy || data.memberships.every((membership) => membership.status !== "active")} type="submit">Submit proposal</Button>
                </form>
              </>
            ) : (
              <EmptyState compact description="A structure manager can add positions and submit appointment requests." icon="user" title="No position selected" />
            )}
          </Card>
        </div>
      )}
      {!canManage && (
        <Feedback>Your access is read-only. Governance changes require an active server-side permission.</Feedback>
      )}
    </section>
  );
}

function MeetingPanel({
  meetings,
  memberships,
  participants,
  selectedMeetingId,
  selectedMeeting,
  motionId,
  voteSessionId,
  resolutionId,
  accountId,
  canManage,
  busy,
  perform,
  organizationId,
  onSelectMeeting,
  onParticipants,
  onMotion,
  onVoteSession,
  onResolution,
}: {
  meetings: Meeting[];
  memberships: Membership[];
  participants: Array<{ id: string; user_id: string }>;
  selectedMeetingId: string;
  selectedMeeting: Meeting | null;
  motionId: string;
  voteSessionId: string;
  resolutionId: string;
  accountId: string;
  canManage: boolean;
  busy: boolean;
  perform: Perform;
  organizationId: string;
  onSelectMeeting: (id: string) => void;
  onParticipants: (items: Array<{ id: string; user_id: string }>) => void;
  onMotion: (id: string) => void;
  onVoteSession: (id: string) => void;
  onResolution: (id: string) => void;
}) {
  const [quorumResult, setQuorumResult] = useState<string | null>(null);
  const [voteResult, setVoteResult] = useState<string | null>(null);

  return (
    <section aria-labelledby="governance-meetings-heading" className="governance-section">
      <div className="governance-section__heading">
        <div><p className="eyebrow">Decisions</p><h2 id="governance-meetings-heading">Meetings and participation</h2></div>
        <StatusBadge>{`${meetings.length} meeting${meetings.length === 1 ? "" : "s"}`}</StatusBadge>
      </div>
      <div className="governance-detail-grid">
        <Card>
          {meetings.length === 0 ? (
            <EmptyState compact description="Schedule a general, committee or special meeting to begin." icon="calendar" title="No meetings scheduled" />
          ) : (
            <div className="governance-record-list">
              {meetings.map((meeting) => (
                <button
                  aria-pressed={selectedMeetingId === meeting.id}
                  className={`governance-record${selectedMeetingId === meeting.id ? " governance-record--selected" : ""}`}
                  key={meeting.id}
                  onClick={() => onSelectMeeting(meeting.id)}
                  type="button"
                >
                  <span>
                    <strong>{meeting.title}</strong>
                    <small>{new Date(meeting.starts_at).toLocaleString()} · {meeting.status}</small>
                  </span>
                  <Icon name="chevron-right" />
                </button>
              ))}
            </div>
          )}
          {canManage && (
            <form className="governance-form governance-form--divider" onSubmit={(event) => {
              event.preventDefault();
              const form = event.currentTarget;
              const date = useFormValue(form, "starts_at");
              void perform(
                () => postData<Meeting>(`/organizations/${organizationId}/meetings`, "POST", {
                  title: useFormValue(form, "title"),
                  meeting_type: useFormValue(form, "meeting_type"),
                  purpose: useFormValue(form, "purpose") || null,
                  starts_at: new Date(date).toISOString(),
                  timezone: Intl.DateTimeFormat().resolvedOptions().timeZone || "Africa/Nairobi",
                  location: useFormValue(form, "location") || null,
                  meeting_method: useFormValue(form, "meeting_method"),
                }),
                "Meeting saved as a draft.",
                (meeting) => onSelectMeeting(meeting.id),
              );
              form.reset();
            }}>
              <h3>Schedule a meeting</h3>
              <label className="field"><span className="field__label">Meeting title</span><input className="field__input" maxLength={200} name="title" required /></label>
              <div className="governance-form__row">
                <label className="field"><span className="field__label">Type</span>
                  <select className="field__input" name="meeting_type"><option value="general">General</option><option value="committee">Committee</option><option value="board">Board</option><option value="subcommittee">Subcommittee</option><option value="special">Special</option><option value="emergency">Emergency</option></select>
                </label>
                <label className="field"><span className="field__label">Meeting method</span>
                  <select className="field__input" name="meeting_method"><option value="in_person">In person</option><option value="virtual">Virtual</option><option value="hybrid">Hybrid</option></select>
                </label>
              </div>
              <label className="field"><span className="field__label">Purpose (optional)</span><input className="field__input" maxLength={4000} name="purpose" /></label>
              <div className="governance-form__row">
                <label className="field"><span className="field__label">Date and time</span><input className="field__input" name="starts_at" required type="datetime-local" /></label>
                <label className="field"><span className="field__label">Location or link</span><input className="field__input" maxLength={500} name="location" /></label>
              </div>
              <Button disabled={busy} type="submit"><Icon name="calendar" size={16} />Save meeting</Button>
            </form>
          )}
        </Card>

        {selectedMeeting && (
          <Card>
            <div className="panel-heading">
              <div><h3>{selectedMeeting.title}</h3><p>Meeting workflow · {selectedMeeting.status}</p></div>
            </div>
            {canManage ? (
              <div className="governance-workflow">
                <form className="governance-form" onSubmit={(event) => {
                  event.preventDefault();
                  const form = event.currentTarget;
                  void perform(
                    () => postData(`/organizations/${organizationId}/meetings/${selectedMeeting.id}`, "PATCH", {
                      status: useFormValue(form, "meeting_status"),
                    }),
                    "Meeting status updated.",
                  );
                }}>
                  <h3>Meeting status</h3>
                  <label className="field"><span className="field__label">Set status</span>
                    <select className="field__input" defaultValue={selectedMeeting.status} name="meeting_status">
                      <option value="draft">Draft</option><option value="scheduled">Scheduled</option><option value="in_progress">In progress</option><option value="closed">Closed</option><option value="cancelled">Cancelled</option>
                    </select>
                  </label>
                  <Button disabled={busy} type="submit" variant="secondary">Update status</Button>
                </form>
                <form className="governance-form governance-form--divider" onSubmit={(event) => {
                  event.preventDefault();
                  const form = event.currentTarget;
                  const items = [{
                    title: useFormValue(form, "agenda_title"),
                    description: useFormValue(form, "agenda_description") || null,
                    presenter_name: useFormValue(form, "presenter_name") || null,
                  }];
                  void perform(
                    () => postData(`/organizations/${organizationId}/meetings/${selectedMeeting.id}/agenda`, "PUT", { items }),
                    "Agenda replaced with the submitted item.",
                  );
                  form.reset();
                }}>
                  <h3>Agenda</h3>
                  <label className="field"><span className="field__label">Agenda item</span><input className="field__input" maxLength={300} name="agenda_title" required /></label>
                  <label className="field"><span className="field__label">Details (optional)</span><textarea className="field__input" maxLength={4000} name="agenda_description" rows={3} /></label>
                  <label className="field"><span className="field__label">Presenter (optional)</span><input className="field__input" maxLength={200} name="presenter_name" /></label>
                  <Button disabled={busy} type="submit" variant="secondary">Replace agenda</Button>
                </form>
                <form className="governance-form governance-form--divider" onSubmit={(event) => {
                  event.preventDefault();
                  const form = event.currentTarget;
                  const userId = useFormValue(form, "participant_user_id");
                  void perform(
                    () => postData<Array<{ id: string; status: string }>>(
                      `/organizations/${organizationId}/meetings/${selectedMeeting.id}/participants`,
                      "PUT",
                      { participants: [{ user_id: userId, status: "invited" }] },
                    ),
                    "Participant list replaced. The returned participant can now be marked for attendance.",
                    (created) => onParticipants(created.map((item) => ({ id: item.id, user_id: userId }))),
                  );
                  form.reset();
                }}>
                  <h3>Invite a participant</h3>
                  <label className="field"><span className="field__label">Member account</span>
                    <select className="field__input" name="participant_user_id" required>
                      {memberships.filter((membership) => membership.status === "active").map((membership) => (
                        <option key={membership.id} value={membership.user_id}>
                          Account ending {membership.user_id.slice(0, 8)} · active
                        </option>
                      ))}
                    </select>
                  </label>
                  <p className="field__hint">The membership API does not include display names. This identifier is selected from the server-verified active membership list.</p>
                  <Button disabled={busy || memberships.every((membership) => membership.status !== "active")} type="submit" variant="secondary">Replace participant list</Button>
                </form>
                {participants.length > 0 && (
                  <form className="governance-form governance-form--divider" onSubmit={(event) => {
                    event.preventDefault();
                    const form = event.currentTarget;
                    void perform(
                      () => postData(`/organizations/${organizationId}/meetings/${selectedMeeting.id}/attendance`, "PUT", {
                        attendance: [{
                          participant_id: useFormValue(form, "participant_id"),
                          attendance_state: useFormValue(form, "attendance_state"),
                        }],
                      }),
                      "Attendance recorded.",
                    );
                    form.reset();
                  }}>
                    <h3>Record attendance</h3>
                    <label className="field"><span className="field__label">Participant</span>
                      <select className="field__input" name="participant_id">{participants.map((participant) => <option key={participant.id} value={participant.id}>Account ending {participant.user_id.slice(0, 8)}</option>)}</select>
                    </label>
                    <label className="field"><span className="field__label">Attendance status</span>
                      <select className="field__input" name="attendance_state"><option value="present">Present</option><option value="absent">Absent</option><option value="apology">Apology</option><option value="excused">Excused</option><option value="proxy">Proxy</option></select>
                    </label>
                    <Button disabled={busy} type="submit" variant="secondary">Save attendance</Button>
                  </form>
                )}
                <form className="governance-form governance-form--divider" onSubmit={(event) => {
                  event.preventDefault();
                  const form = event.currentTarget;
                  void perform(
                    () => postData<{ result: string }>(`/organizations/${organizationId}/meetings/${selectedMeeting.id}/quorum/evaluate`, "POST", {
                      minimum_count: Number(useFormValue(form, "minimum_count")),
                      eligibility_source: useFormValue(form, "eligibility_source"),
                      proxies_count: useFormValue(form, "proxies_count") === "on",
                    }),
                    "Quorum evaluated from the recorded meeting data.",
                    (result) => setQuorumResult(result.result),
                  );
                }}>
                  <h3>Quorum assessment</h3>
                  <label className="field"><span className="field__label">Approved minimum count</span><input className="field__input" min="1" name="minimum_count" required type="number" /></label>
                  <label className="field"><span className="field__label">Eligibility basis</span>
                    <select className="field__input" name="eligibility_source"><option value="meeting_participants">Invited participants</option><option value="body_members">Governance body members</option><option value="active_members">Active organization memberships</option></select>
                  </label>
                  <label className="governance-checkbox"><input name="proxies_count" type="checkbox" />Count proxy attendance</label>
                  <Button disabled={busy} type="submit" variant="secondary">Evaluate quorum</Button>
                  {quorumResult && <StatusBadge tone={quorumResult === "satisfied" ? "success" : "warning"}>{quorumResult}</StatusBadge>}
                </form>
                <form className="governance-form governance-form--divider" onSubmit={(event) => {
                  event.preventDefault();
                  const form = event.currentTarget;
                  void perform(
                    () => postData<{ id: string; status: string }>(
                      `/organizations/${organizationId}/meetings/${selectedMeeting.id}/motions`,
                      "POST",
                      {
                        title: useFormValue(form, "motion_title"),
                        exact_text: useFormValue(form, "motion_text"),
                        seconder_id: useFormValue(form, "seconder_id") || null,
                      },
                    ),
                    "Motion submitted for this meeting.",
                    (motion) => onMotion(motion.id),
                  );
                  form.reset();
                }}>
                  <h3>Submit a motion</h3>
                  <label className="field"><span className="field__label">Motion title</span><input className="field__input" maxLength={300} name="motion_title" required /></label>
                  <label className="field"><span className="field__label">Exact motion text</span><textarea className="field__input" maxLength={10000} name="motion_text" required rows={4} /></label>
                  <label className="field"><span className="field__label">Seconder account ID (optional)</span><input className="field__input" name="seconder_id" /></label>
                  <Button disabled={busy} type="submit" variant="secondary">Submit motion</Button>
                </form>
                {motionId && (
                  <>
                  <form className="governance-form governance-form--divider" onSubmit={(event) => {
                    event.preventDefault();
                    const form = event.currentTarget;
                    void perform(
                      () => postData(`/organizations/${organizationId}/governance/motions/${motionId}`, "PATCH", {
                        exact_text: useFormValue(form, "amended_motion_text"),
                      }),
                      "Motion amendment submitted and recorded.",
                    );
                    form.reset();
                  }}>
                    <h3>Propose a motion amendment</h3>
                    <label className="field"><span className="field__label">Revised exact text</span><textarea className="field__input" maxLength={10000} name="amended_motion_text" required rows={4} /></label>
                    <Button disabled={busy} type="submit" variant="secondary">Submit amendment</Button>
                  </form>
                  <form className="governance-form governance-form--divider" onSubmit={(event) => {
                    event.preventDefault();
                    const form = event.currentTarget;
                    void perform(
                      () => postData<{ id: string; status: string }>(
                        `/organizations/${organizationId}/governance/motions/${motionId}/vote-sessions`,
                        "POST",
                        {
                          voting_method: useFormValue(form, "voting_method"),
                          secrecy_mode: useFormValue(form, "secrecy_mode"),
                          majority_type: useFormValue(form, "majority_type"),
                        },
                      ),
                      "Voting session opened. Voter eligibility was determined by the server.",
                      (session) => onVoteSession(session.id),
                    );
                  }}>
                    <h3>Configure voting</h3>
                    <div className="governance-form__row">
                      <label className="field"><span className="field__label">Method</span><select className="field__input" name="voting_method"><option value="open">Open</option><option value="roll_call">Roll call</option><option value="secret">Secret ballot</option><option value="electronic">Electronic</option></select></label>
                      <label className="field"><span className="field__label">Secrecy</span><select className="field__input" name="secrecy_mode"><option value="open">Open</option><option value="recorded">Recorded</option><option value="secret">Secret</option></select></label>
                    </div>
                    <label className="field"><span className="field__label">Decision rule</span><select className="field__input" name="majority_type"><option value="simple">Simple majority</option><option value="absolute">Absolute majority</option><option value="supermajority">Two-thirds supermajority</option><option value="unanimous">Unanimous</option></select></label>
                    <Button disabled={busy || quorumResult !== "satisfied"} type="submit" variant="secondary">Open vote</Button>
                    {quorumResult !== "satisfied" && <p className="field__hint">A successful quorum assessment is required before opening the vote.</p>}
                  </form>
                  </>
                )}
                {voteSessionId && (
                  <div className="governance-form governance-form--divider">
                    <h3>Cast and close vote</h3>
                    <form className="governance-form" onSubmit={(event) => {
                      event.preventDefault();
                      const form = event.currentTarget;
                      void perform(
                        () => postData(`/organizations/${organizationId}/governance/vote-sessions/${voteSessionId}/ballots`, "POST", {
                          choice: useFormValue(form, "ballot_choice"),
                        }),
                        "Ballot recorded. Individual ballot choices are not displayed.",
                      );
                    }}>
                      <label className="field"><span className="field__label">Your vote</span><select className="field__input" name="ballot_choice"><option value="for">For</option><option value="against">Against</option><option value="abstain">Abstain</option></select></label>
                      <Button disabled={busy} type="submit" variant="secondary">Cast ballot</Button>
                    </form>
                    <Button
                      disabled={busy}
                      onClick={() => void perform(
                        () => postData<{ outcome: string; for: number; against: number; abstain: number; invalid: number }>(
                          `/organizations/${organizationId}/governance/vote-sessions/${voteSessionId}/close`,
                          "POST",
                          {},
                        ),
                        "Voting closed. Only aggregate results are shown.",
                        (result) => setVoteResult(`${result.outcome}: ${result.for} for, ${result.against} against, ${result.abstain} abstentions`),
                      )}
                      type="button"
                      variant="secondary"
                    >
                      Close vote and show totals
                    </Button>
                    {voteResult && <Feedback kind="info">{voteResult}</Feedback>}
                  </div>
                )}
                <form className="governance-form governance-form--divider" onSubmit={(event) => {
                  event.preventDefault();
                  const form = event.currentTarget;
                  void perform(
                    () => postData<{ id: string; status: string }>(
                      `/organizations/${organizationId}/meetings/${selectedMeeting.id}/resolutions`,
                      "POST",
                      {
                        title: useFormValue(form, "resolution_title"),
                        content: useFormValue(form, "resolution_content"),
                        resolution_number: useFormValue(form, "resolution_number") || null,
                      },
                    ),
                    "Resolution record created.",
                    (resolution) => onResolution(resolution.id),
                  );
                  form.reset();
                }}>
                  <h3>Record a resolution</h3>
                  <label className="field"><span className="field__label">Resolution title</span><input className="field__input" maxLength={300} name="resolution_title" required /></label>
                  <label className="field"><span className="field__label">Resolution text</span><textarea className="field__input" maxLength={10000} name="resolution_content" required rows={4} /></label>
                  <label className="field"><span className="field__label">Approved number (if assigned)</span><input className="field__input" maxLength={100} name="resolution_number" /></label>
                  <Button disabled={busy} type="submit" variant="secondary">Record resolution</Button>
                </form>
                {resolutionId && (
                  <form className="governance-form governance-form--divider" onSubmit={(event) => {
                    event.preventDefault();
                    const form = event.currentTarget;
                    void perform(
                      () => postData(`/organizations/${organizationId}/governance/resolutions/${resolutionId}/decision`, "POST", {
                        decision: useFormValue(form, "resolution_decision"),
                        reason: useFormValue(form, "resolution_reason") || null,
                      }),
                      "Resolution status updated and audited.",
                    );
                  }}>
                    <h3>Resolution status</h3>
                    <label className="field"><span className="field__label">Record decision</span><select className="field__input" name="resolution_decision"><option value="approved">Approved</option><option value="rejected">Rejected</option><option value="superseded">Superseded</option><option value="reversed">Reversed</option></select></label>
                    <label className="field"><span className="field__label">Reason or correction reference</span><input className="field__input" maxLength={4000} name="resolution_reason" /></label>
                    <Button disabled={busy} type="submit" variant="secondary">Record decision</Button>
                  </form>
                )}
              </div>
            ) : (
              <EmptyState compact description="Meeting administration and voting tools require an active server-side management permission." icon="calendar" title="Read-only meeting record" />
            )}
          </Card>
        )}
      </div>
    </section>
  );
}

function ActionsPanel({
  actions,
  meetings,
  accountId,
  canManage,
  busy,
  perform,
  organizationId,
}: {
  actions: Action[];
  meetings: Meeting[];
  accountId: string;
  canManage: boolean;
  busy: boolean;
  perform: Perform;
  organizationId: string;
}) {
  return (
    <section aria-labelledby="governance-actions-heading" className="governance-section">
      <div className="governance-section__heading">
        <div><p className="eyebrow">Accountability</p><h2 id="governance-actions-heading">Actions and follow-up</h2></div>
        <StatusBadge>{`${actions.length} action${actions.length === 1 ? "" : "s"}`}</StatusBadge>
      </div>
      <Card>
        {actions.length === 0 ? (
          <EmptyState compact description="Actions become visible here when recorded against a meeting." icon="check" title="No actions recorded" />
        ) : (
          <ul className="governance-list">
            {actions.map((action) => (
              <li key={action.id}>
                <span><strong>{action.title}</strong><small>{action.due_date ? `Due ${action.due_date}` : "No due date"} · {action.id.slice(0, 8)}</small></span>
                <div className="governance-list__actions">
                  <StatusBadge tone={action.status.includes("completed") ? "success" : action.status === "blocked" ? "danger" : "neutral"}>{action.status.replaceAll("_", " ")}</StatusBadge>
                  <form onSubmit={(event) => {
                    event.preventDefault();
                    const form = event.currentTarget;
                    void perform(
                      () => postData(`/organizations/${organizationId}/governance/actions/${action.id}`, "PATCH", {
                        status: useFormValue(form, "action_status"),
                      }),
                      "Action status updated.",
                    );
                  }}>
                    <label className="visually-hidden" htmlFor={`action-status-${action.id}`}>Update {action.title} status</label>
                    <select className="field__input governance-action-status" defaultValue={action.status} id={`action-status-${action.id}`} name="action_status">
                      <option value="open">Open</option><option value="accepted">Accepted</option><option value="in_progress">In progress</option><option value="blocked">Blocked</option><option value="completed_pending_verification">Pending verification</option><option value="closed">Closed</option><option value="cancelled">Cancelled</option><option value="reopened">Reopened</option>
                    </select>
                    <Button disabled={busy} type="submit" variant="ghost">Save</Button>
                  </form>
                </div>
              </li>
            ))}
          </ul>
        )}
        {canManage && meetings.length > 0 && (
          <form className="governance-form governance-form--divider" onSubmit={(event) => {
            event.preventDefault();
            const form = event.currentTarget;
            const dueDate = useFormValue(form, "action_due_date");
            void perform(
              () => postData(`/organizations/${organizationId}/meetings/${useFormValue(form, "action_meeting_id")}/actions`, "POST", {
                title: useFormValue(form, "action_title"),
                assignee_user_id: useFormValue(form, "assignee_user_id"),
                due_date: dueDate || null,
                evidence_requirement: useFormValue(form, "evidence_requirement"),
              }),
              "Action assigned and recorded.",
            );
            form.reset();
          }}>
            <h3>Assign a follow-up action</h3>
            <label className="field"><span className="field__label">Source meeting</span><select className="field__input" name="action_meeting_id">{meetings.map((meeting) => <option key={meeting.id} value={meeting.id}>{meeting.title}</option>)}</select></label>
            <label className="field"><span className="field__label">Action</span><input className="field__input" maxLength={300} name="action_title" required /></label>
            <div className="governance-form__row">
              <label className="field"><span className="field__label">Responsible account ID</span><input className="field__input" defaultValue={accountId} name="assignee_user_id" required /></label>
              <label className="field"><span className="field__label">Deadline</span><input className="field__input" name="action_due_date" type="date" /></label>
            </div>
            <label className="field"><span className="field__label">Completion evidence</span><select className="field__input" name="evidence_requirement"><option value="none">No evidence required</option><option value="text">Written update</option><option value="document">Document required</option><option value="review">Independent review</option></select></label>
            <Button disabled={busy} type="submit"><Icon name="check" size={16} />Assign action</Button>
          </form>
        )}
        {actions.length > 0 && (
          <form className="governance-form governance-form--divider" onSubmit={(event) => {
            event.preventDefault();
            const form = event.currentTarget;
            void perform(
              () => postData(`/organizations/${organizationId}/governance/actions/${useFormValue(form, "evidence_action_id")}/evidence`, "POST", {
                evidence_type: "text",
                content: useFormValue(form, "evidence_content"),
              }),
              "Progress evidence submitted for review.",
            );
            form.reset();
          }}>
            <h3>Submit action evidence</h3>
            <label className="field"><span className="field__label">Action</span><select className="field__input" name="evidence_action_id">{actions.map((action) => <option key={action.id} value={action.id}>{action.title}</option>)}</select></label>
            <label className="field"><span className="field__label">Progress or completion evidence</span><textarea className="field__input" maxLength={10000} name="evidence_content" required rows={3} /></label>
            <Button disabled={busy} type="submit" variant="secondary">Submit evidence</Button>
          </form>
        )}
      </Card>
    </section>
  );
}
