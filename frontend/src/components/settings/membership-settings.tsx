"use client";

import { useCallback, useEffect, useState, type FormEvent } from "react";
import { SettingsCard } from "@/components/settings/settings-card";
import { Button } from "@/components/ui/button";
import { Feedback } from "@/components/ui/feedback";
import { Field } from "@/components/ui/field";
import { OpenKundiLoader } from "@/components/ui/openkundi-loader";
import { StatusBadge } from "@/components/ui/status-badge";
import { apiData, apiRequest } from "@/lib/api";

type Membership = {
  id: string;
  user_id: string;
  status: string;
  joined_at: string | null;
};

type Invitation = {
  id: string;
  status: string;
  expires_at: string;
};

type FeedbackState = { kind: "success" | "error"; text: string };

export function MembershipSettings({
  accountId,
  organizationId,
  permissions,
}: {
  accountId: string;
  organizationId: string;
  permissions: ReadonlySet<string>;
}) {
  const canRead = permissions.has("memberships:read");
  const canInvite = permissions.has("memberships:invite");
  const canUpdate = permissions.has("memberships:update");
  const [memberships, setMemberships] = useState<Membership[]>([]);
  const [loading, setLoading] = useState(false);
  const [busyId, setBusyId] = useState("");
  const [feedback, setFeedback] = useState<FeedbackState | null>(null);
  const [invitation, setInvitation] = useState<Invitation | null>(null);

  const refresh = useCallback(async () => {
    if (!canRead) return false;
    setLoading(true);
    setFeedback(null);
    try {
      const response = await apiData<Membership[]>(
        `/organizations/${organizationId}/memberships`,
      );
      setMemberships(response.data);
      return true;
    } catch (caught) {
      setFeedback({
        kind: "error",
        text: caught instanceof Error ? caught.message : "Memberships could not be loaded.",
      });
      return false;
    } finally {
      setLoading(false);
    }
  }, [canRead, organizationId]);

  useEffect(() => {
    void refresh();
  }, [refresh]);

  async function createInvitation(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = event.currentTarget;
    const email = String(new FormData(form).get("invitation_email") ?? "").trim();
    setBusyId("invitation");
    setFeedback(null);
    setInvitation(null);
    try {
      const response = await apiData<Invitation>(
        `/organizations/${organizationId}/memberships/invitations`,
        {
          method: "POST",
          body: JSON.stringify({ email }),
        },
      );
      setInvitation(response.data);
      setFeedback({
        kind: "success",
        text: "The invitation record was created. The current backend does not send invitation email or provide a pending-invitation list.",
      });
      form.reset();
    } catch (caught) {
      setFeedback({
        kind: "error",
        text: caught instanceof Error ? caught.message : "The invitation could not be created.",
      });
    } finally {
      setBusyId("");
    }
  }

  async function revokeMembership(membership: Membership) {
    if (membership.user_id === accountId || membership.status === "revoked") return;
    if (!window.confirm("Revoke this member's access to the active organization?")) return;

    setBusyId(membership.id);
    setFeedback(null);
    try {
      await apiRequest(
        `/organizations/${organizationId}/memberships/${membership.id}`,
        { method: "DELETE" },
      );
      if (await refresh()) {
        setFeedback({ kind: "success", text: "Membership access was revoked." });
      }
    } catch (caught) {
      setFeedback({
        kind: "error",
        text: caught instanceof Error ? caught.message : "Membership access could not be revoked.",
      });
    } finally {
      setBusyId("");
    }
  }

  return (
    <SettingsCard
      description="Membership records and invitation creation are scoped to the selected organization and checked by backend permissions."
      title="Membership and invitations"
    >
      {feedback && <Feedback kind={feedback.kind}>{feedback.text}</Feedback>}

      {canInvite && (
        <form className="settings-form settings-form--inline" onSubmit={(event) => void createInvitation(event)}>
          <Field
            autoComplete="email"
            id="organization-invitation-email"
            label="Invite by email"
            name="invitation_email"
            required
            type="email"
          />
          <Button disabled={busyId === "invitation"} type="submit">
            {busyId === "invitation" ? "Creating invitation…" : "Create invitation"}
          </Button>
        </form>
      )}
      {invitation && (
        <dl className="settings-definition-list settings-definition-list--single">
          <div><dt>Created record</dt><dd>{invitation.status} · expires {new Date(invitation.expires_at).toLocaleString()}</dd></div>
        </dl>
      )}

      {canRead ? (
        loading ? (
          <OpenKundiLoader label="Loading organization memberships" />
        ) : memberships.length ? (
          <div className="table-scroll">
            <table className="data-table settings-table">
              <caption className="visually-hidden">Memberships in the active organization</caption>
              <thead>
                <tr><th scope="col">Account ID</th><th scope="col">Status</th><th scope="col">Joined</th><th scope="col">Access</th></tr>
              </thead>
              <tbody>
                {memberships.map((membership) => (
                  <tr key={membership.id}>
                    <td><code>{membership.user_id}</code></td>
                    <td><StatusBadge>{membership.status}</StatusBadge></td>
                    <td>{membership.joined_at ? new Date(membership.joined_at).toLocaleDateString() : "—"}</td>
                    <td>
                      {canUpdate && membership.user_id !== accountId ? (
                        <Button
                          disabled={busyId === membership.id || membership.status === "revoked"}
                          onClick={() => void revokeMembership(membership)}
                          type="button"
                          variant="danger"
                        >
                          {busyId === membership.id ? "Revoking…" : "Revoke"}
                        </Button>
                      ) : membership.user_id === accountId ? "Current account" : "Read only"}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <p className="settings-muted">No membership records are available for this organization.</p>
        )
      ) : (
        <Feedback role="note">
          Membership viewing requires the organization-scoped <code>memberships:read</code> permission.
        </Feedback>
      )}

      {!canInvite && (
        <Feedback role="note">
          Creating invitations requires the organization-scoped <code>memberships:invite</code> permission.
        </Feedback>
      )}
      {!canUpdate && (
        <Feedback role="note">
          Membership changes require the organization-scoped <code>memberships:update</code> permission.
        </Feedback>
      )}
    </SettingsCard>
  );
}
