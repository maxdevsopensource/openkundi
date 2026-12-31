"use client";

import Link from "next/link";
import { useCallback, useEffect, useState, type FormEvent } from "react";
import { useWorkspace } from "@/components/layout/workspace-provider";
import { Button } from "@/components/ui/button";
import { Feedback } from "@/components/ui/feedback";
import { Field } from "@/components/ui/field";
import { OpenKundiLoader } from "@/components/ui/openkundi-loader";
import { ThemeToggle } from "@/components/ui/theme-toggle";
import { SettingsCard } from "@/components/settings/settings-card";
import { apiData, apiRequest } from "@/lib/api";

type SessionData = {
  account: { id: string; email: string; full_name: string; status: string };
  authenticated: boolean;
  expires_at: string;
};

type SettingsFeedback = { kind: "success" | "error"; text: string };

function formatExpiry(value: string | null): string {
  if (!value) return "Not available";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "Not available";
  return new Intl.DateTimeFormat(undefined, {
    dateStyle: "medium",
    timeStyle: "short",
  }).format(date);
}

export function AccountSettings() {
  const { account, loading, error: workspaceError, refresh } = useWorkspace();
  const [sessionExpiresAt, setSessionExpiresAt] = useState<string | null>(null);
  const [sessionLoading, setSessionLoading] = useState(false);
  const [sessionError, setSessionError] = useState("");
  const [feedback, setFeedback] = useState<SettingsFeedback | null>(null);

  useEffect(() => {
    if (!account) {
      setSessionExpiresAt(null);
      setSessionLoading(false);
      return;
    }

    let active = true;
    setSessionLoading(true);
    setSessionError("");
    void apiData<SessionData>("/auth/session")
      .then((response) => {
        if (active) setSessionExpiresAt(response.data.expires_at);
      })
      .catch((caught: unknown) => {
        if (active) {
          setSessionError(
            caught instanceof Error ? caught.message : "Current session details could not be loaded.",
          );
        }
      })
      .finally(() => {
        if (active) setSessionLoading(false);
      });

    return () => {
      active = false;
    };
  }, [account]);

  const sessionEnded = useCallback(async (text: string) => {
    setFeedback({ kind: "success", text });
    await refresh();
  }, [refresh]);

  if (loading || (account && sessionLoading)) {
    return <OpenKundiLoader label="Loading account settings" />;
  }

  if (!account) {
    return (
      <div className="settings-stack">
        {feedback?.kind === "success" ? (
          <Feedback kind="success">{feedback.text}</Feedback>
        ) : (
          <Feedback kind="error" role="alert">
            {workspaceError ?? "Sign in to view account settings."}
          </Feedback>
        )}
        <Link className="button button--secondary settings-inline-link" href="/login">
          Continue to sign in
        </Link>
      </div>
    );
  }

  return (
    <div className="settings-stack">
      {feedback && <Feedback kind={feedback.kind}>{feedback.text}</Feedback>}
      {workspaceError && <Feedback kind="error" role="alert">{workspaceError}</Feedback>}

      <SettingsCard
        description="Account identity currently available to the authenticated session."
        title="Profile information"
      >
        <dl className="settings-definition-list">
          <div><dt>Name</dt><dd>{account.full_name}</dd></div>
          <div><dt>Email</dt><dd>{account.email}</dd></div>
          <div><dt>Account status</dt><dd>{account.status}</dd></div>
        </dl>
        <Feedback role="note">
          Profile editing, email changes, and profile-picture uploads are not available because the backend has no account-profile update or image-storage endpoints.
        </Feedback>
      </SettingsCard>

      <PasswordSettings onSessionEnded={sessionEnded} />

      <SettingsCard
        description="The current session expiry is available. The backend does not expose a device-by-device session list or individual revocation."
        title="Security and active sessions"
      >
        {sessionError && <Feedback kind="error" role="alert">{sessionError}</Feedback>}
        <dl className="settings-definition-list settings-definition-list--single">
          <div><dt>Current session expires</dt><dd>{formatExpiry(sessionExpiresAt)}</dd></div>
        </dl>
        <Button
          className="settings-action"
          onClick={() => {
            if (!window.confirm("Sign out this account from every active session? You will need to sign in again.")) {
              return;
            }
            setSessionError("");
            void apiRequest("/auth/sessions/revoke-all", { method: "POST" })
              .then(() => sessionEnded("All sessions were revoked. Sign in again to continue."))
              .catch((caught: unknown) => {
                setSessionError(
                  caught instanceof Error ? caught.message : "Active sessions could not be revoked.",
                );
              });
          }}
          type="button"
          variant="danger"
        >
          Sign out all sessions
        </Button>
      </SettingsCard>

      <SettingsCard
        description="Personal notification controls are not persisted by the current backend."
        title="Notification preferences"
      >
        <Feedback role="note">
          Per-channel and per-organization notification preferences are awaiting a user-scoped backend contract. Existing notifications remain available in the dashboard notification panel.
        </Feedback>
      </SettingsCard>

      <SettingsCard
        description="Choose the appearance used by the dashboard."
        title="Theme and appearance"
      >
        <div className="settings-theme-control">
          <div>
            <strong>Light or dark theme</strong>
            <p>The current theme toggle applies immediately and is stored in this browser only.</p>
          </div>
          <ThemeToggle />
        </div>
      </SettingsCard>

      <SettingsCard
        description="Language and accessibility preferences for this account."
        title="Language and accessibility"
      >
        <Feedback role="note">
          The account profile table has locale and time-zone fields, but no API currently reads or updates them. Language selection, accessibility preferences, and preference persistence are awaiting backend support.
        </Feedback>
      </SettingsCard>
    </div>
  );
}

function PasswordSettings({ onSessionEnded }: { onSessionEnded: (text: string) => Promise<void> }) {
  const [busy, setBusy] = useState(false);
  const [feedback, setFeedback] = useState<SettingsFeedback | null>(null);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = event.currentTarget;
    const data = new FormData(form);
    const password = String(data.get("new_password") ?? "");
    if (password !== String(data.get("confirm_password") ?? "")) {
      setFeedback({ kind: "error", text: "The new password and confirmation do not match." });
      return;
    }

    setBusy(true);
    setFeedback(null);
    try {
      await apiRequest("/auth/password/change", {
        method: "POST",
        body: JSON.stringify({
          current_password: data.get("current_password"),
          password,
        }),
      });
      form.reset();
      await onSessionEnded("Password changed and all sessions revoked. Sign in again to continue.");
    } catch (caught) {
      setFeedback({
        kind: "error",
        text: caught instanceof Error ? caught.message : "The password could not be changed.",
      });
    } finally {
      setBusy(false);
    }
  }

  return (
    <SettingsCard
      description="The existing authenticated password-change endpoint validates the current password and revokes all sessions."
      title="Email and password"
    >
      <p className="settings-readonly-value">
        Email changes are not supported by the backend. To update your password, confirm your current password below.
      </p>
      <form className="settings-form" onSubmit={(event) => void submit(event)}>
        <Field
          autoComplete="current-password"
          id="settings-current-password"
          label="Current password"
          name="current_password"
          required
          type="password"
        />
        <Field
          autoComplete="new-password"
          id="settings-new-password"
          label="New password"
          name="new_password"
          minLength={12}
          required
          type="password"
        />
        <Field
          autoComplete="new-password"
          id="settings-confirm-password"
          label="Confirm new password"
          name="confirm_password"
          minLength={12}
          required
          type="password"
        />
        <label className="settings-confirm">
          <input required type="checkbox" />
          <span>I understand that changing my password signs out all active sessions.</span>
        </label>
        <Feedback role="note">
          Changing your password signs you out on all devices. The backend enforces the configured password policy.
        </Feedback>
        {feedback && <Feedback kind={feedback.kind}>{feedback.text}</Feedback>}
        <Button className="settings-action" disabled={busy} type="submit">
          {busy ? "Updating password…" : "Update password"}
        </Button>
      </form>
    </SettingsCard>
  );
}
