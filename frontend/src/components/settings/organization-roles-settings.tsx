"use client";

import { useCallback, useEffect, useState, type FormEvent } from "react";
import { SettingsCard } from "@/components/settings/settings-card";
import { Button } from "@/components/ui/button";
import { Feedback } from "@/components/ui/feedback";
import { Field } from "@/components/ui/field";
import { OpenKundiLoader } from "@/components/ui/openkundi-loader";
import { apiData } from "@/lib/api";

type OrganizationRole = {
  id: string;
  name: string;
  description: string | null;
  role_type: string;
  permissions: string[];
};

type PermissionDefinition = {
  key: string;
  name: string;
  domain: string;
  description: string;
  scope: string;
  restriction: string;
};

type FeedbackState = { kind: "success" | "error"; text: string };

export function OrganizationRolesSettings({
  organizationId,
  permissions,
}: {
  organizationId: string;
  permissions: ReadonlySet<string>;
}) {
  const canRead = permissions.has("roles:read");
  const canUpdate = permissions.has("roles:update");
  const [roles, setRoles] = useState<OrganizationRole[]>([]);
  const [catalog, setCatalog] = useState<PermissionDefinition[]>([]);
  const [loading, setLoading] = useState(false);
  const [feedback, setFeedback] = useState<FeedbackState | null>(null);

  const refresh = useCallback(async () => {
    if (!canRead) return;
    setLoading(true);
    try {
      const [roleResponse, catalogResponse] = await Promise.all([
        apiData<OrganizationRole[]>(`/organizations/${organizationId}/roles`),
        apiData<PermissionDefinition[]>(`/organizations/${organizationId}/permission-catalog`),
      ]);
      setRoles(roleResponse.data);
      setCatalog(catalogResponse.data);
      setFeedback(null);
    } catch (caught) {
      setFeedback({
        kind: "error",
        text: caught instanceof Error ? caught.message : "Organization roles could not be loaded.",
      });
    } finally {
      setLoading(false);
    }
  }, [canRead, organizationId]);

  useEffect(() => {
    void refresh();
  }, [refresh]);

  return (
    <SettingsCard
      description="Role reads and custom-role changes are enforced by the selected organization's RBAC permissions."
      title="Roles and permissions"
    >
      {feedback && <Feedback kind={feedback.kind} role={feedback.kind === "error" ? "alert" : "status"}>{feedback.text}</Feedback>}
      {!canRead ? (
        <Feedback role="note">
          Role information requires the organization-scoped <code>roles:read</code> permission. No role data was requested.
        </Feedback>
      ) : loading ? (
        <OpenKundiLoader label="Loading organization roles" />
      ) : (
        <>
          {roles.length ? (
            <div className="settings-role-list">
              {roles.map((role) => (
                <article className="settings-role" key={role.id}>
                  <div className="settings-role__heading">
                    <div>
                      <h3>{role.name}</h3>
                      <p>{role.description || "No description provided."}</p>
                    </div>
                    <span className="settings-role__type">{role.role_type}</span>
                  </div>
                  <p className="settings-role__permissions">
                    {role.permissions.length ? role.permissions.join(", ") : "No active permissions"}
                  </p>
                  {role.role_type === "custom" && canUpdate && (
                    <RolePermissionEditor
                      actorPermissions={permissions}
                      catalog={catalog}
                      onUpdated={refresh}
                      organizationId={organizationId}
                      role={role}
                    />
                  )}
                </article>
              ))}
            </div>
          ) : (
            <p className="settings-muted">No active organization roles were returned.</p>
          )}

          {canUpdate ? (
            <CreateRoleForm
              actorPermissions={permissions}
              catalog={catalog}
              onCreated={refresh}
              organizationId={organizationId}
            />
          ) : (
            <Feedback role="note">
              Creating or changing custom roles requires the organization-scoped <code>roles:update</code> permission.
            </Feedback>
          )}
          <Feedback role="note">
            Role assignment is not exposed here: the backend can replace membership role assignments but has no endpoint to read their current assignments. This UI will not replace unknown role grants.
          </Feedback>
        </>
      )}
    </SettingsCard>
  );
}

function PermissionChoices({
  catalog,
  selected,
  idPrefix,
  onChange,
}: {
  catalog: PermissionDefinition[];
  selected: string[];
  idPrefix: string;
  onChange: (key: string, checked: boolean) => void;
}) {
  return (
    <fieldset className="settings-permission-list">
      <legend>Permission grants</legend>
      {catalog.length ? catalog.map((permission) => (
        <label className="settings-permission" htmlFor={`${idPrefix}-${permission.key}`} key={permission.key}>
          <input
            checked={selected.includes(permission.key)}
            id={`${idPrefix}-${permission.key}`}
            onChange={(event) => onChange(permission.key, event.currentTarget.checked)}
            type="checkbox"
          />
          <span>
            <strong>{permission.name}</strong>
            <small>{permission.description}</small>
          </span>
        </label>
      )) : <p className="settings-muted">No permissions are available to assign.</p>}
    </fieldset>
  );
}

function updateSelection(current: string[], key: string, checked: boolean): string[] {
  return checked
    ? [...current, key]
    : current.filter((item) => item !== key);
}

function CreateRoleForm({
  actorPermissions,
  catalog,
  onCreated,
  organizationId,
}: {
  actorPermissions: ReadonlySet<string>;
  catalog: PermissionDefinition[];
  onCreated: () => Promise<void>;
  organizationId: string;
}) {
  const [selected, setSelected] = useState<string[]>([]);
  const [busy, setBusy] = useState(false);
  const [feedback, setFeedback] = useState<FeedbackState | null>(null);
  const assignableCatalog = catalog.filter((permission) => actorPermissions.has(permission.key));

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = event.currentTarget;
    const data = new FormData(form);
    setBusy(true);
    setFeedback(null);
    try {
      await apiData<OrganizationRole>(`/organizations/${organizationId}/roles`, {
        method: "POST",
        body: JSON.stringify({
          name: String(data.get("role_name") ?? "").trim(),
          description: String(data.get("role_description") ?? "").trim() || null,
          permission_keys: selected,
        }),
      });
      form.reset();
      setSelected([]);
      setFeedback({ kind: "success", text: "The custom role was created." });
      await onCreated();
    } catch (caught) {
      setFeedback({
        kind: "error",
        text: caught instanceof Error ? caught.message : "The custom role could not be created.",
      });
    } finally {
      setBusy(false);
    }
  }

  return (
    <form className="settings-form settings-role-form" onSubmit={(event) => void submit(event)}>
      <div>
        <h3>Create a custom role</h3>
        <p>Only permissions held by your account can be granted. The backend enforces this restriction.</p>
      </div>
      <Field id="settings-role-name" label="Role name" maxLength={100} name="role_name" required />
      <Field id="settings-role-description" label="Description" maxLength={2000} name="role_description" />
      <PermissionChoices
        catalog={assignableCatalog}
        idPrefix="new-role"
        onChange={(key, checked) => setSelected((current) => updateSelection(current, key, checked))}
        selected={selected}
      />
      <label className="settings-confirm">
        <input required type="checkbox" />
        <span>I have reviewed the permissions that this role will grant.</span>
      </label>
      {feedback && <Feedback kind={feedback.kind}>{feedback.text}</Feedback>}
      <Button disabled={busy} type="submit">
        {busy ? "Creating role…" : "Create custom role"}
      </Button>
    </form>
  );
}

function RolePermissionEditor({
  actorPermissions,
  catalog,
  onUpdated,
  organizationId,
  role,
}: {
  actorPermissions: ReadonlySet<string>;
  catalog: PermissionDefinition[];
  onUpdated: () => Promise<void>;
  organizationId: string;
  role: OrganizationRole;
}) {
  const [selected, setSelected] = useState(role.permissions);
  const [busy, setBusy] = useState(false);
  const [feedback, setFeedback] = useState<FeedbackState | null>(null);
  const [confirmed, setConfirmed] = useState(false);
  const allowedCatalog = catalog.filter((permission) => actorPermissions.has(permission.key));
  const canSafelyEdit = role.permissions.every((key) => actorPermissions.has(key));

  useEffect(() => {
    setSelected(role.permissions);
    setConfirmed(false);
  }, [role.id, role.permissions]);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setBusy(true);
    setFeedback(null);
    try {
      await apiData<OrganizationRole>(
        `/organizations/${organizationId}/roles/${role.id}/permissions`,
        {
          method: "PUT",
          body: JSON.stringify({ permission_keys: selected }),
        },
      );
      setFeedback({ kind: "success", text: "Custom role permissions were updated." });
      setConfirmed(false);
      await onUpdated();
    } catch (caught) {
      setFeedback({
        kind: "error",
        text: caught instanceof Error ? caught.message : "Role permissions could not be updated.",
      });
    } finally {
      setBusy(false);
    }
  }

  if (!canSafelyEdit) {
    return (
      <Feedback role="note">
        This role includes permissions your account cannot grant. It is read-only to avoid silently removing grants.
      </Feedback>
    );
  }

  return (
    <details className="settings-role-editor">
      <summary>Manage permissions</summary>
      <form className="settings-form" onSubmit={(event) => void submit(event)}>
        <PermissionChoices
          catalog={allowedCatalog}
          idPrefix={`role-${role.id}`}
          onChange={(key, checked) => setSelected((current) => updateSelection(current, key, checked))}
          selected={selected}
        />
        <label className="settings-confirm">
          <input
            checked={confirmed}
            onChange={(event) => setConfirmed(event.currentTarget.checked)}
            required
            type="checkbox"
          />
          <span>I understand that this replaces this role’s permission grants.</span>
        </label>
        {feedback && <Feedback kind={feedback.kind}>{feedback.text}</Feedback>}
        <Button disabled={busy} type="submit">
          {busy ? "Saving permissions…" : "Save permission grants"}
        </Button>
      </form>
    </details>
  );
}
