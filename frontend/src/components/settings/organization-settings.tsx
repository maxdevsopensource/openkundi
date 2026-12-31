"use client";

import { useEffect, useState } from "react";
import { useWorkspace } from "@/components/layout/workspace-provider";
import { FinanceSettings } from "@/components/settings/finance-settings";
import { MembershipSettings } from "@/components/settings/membership-settings";
import { OrganizationRolesSettings } from "@/components/settings/organization-roles-settings";
import { SettingsCard } from "@/components/settings/settings-card";
import { Card } from "@/components/ui/card";
import { EmptyState } from "@/components/ui/empty-state";
import { Feedback } from "@/components/ui/feedback";
import { OpenKundiLoader } from "@/components/ui/openkundi-loader";
import { StatusBadge } from "@/components/ui/status-badge";
import { apiData } from "@/lib/api";

type OrganizationProfile = {
  id: string;
  name: string;
  country_code: string;
  currency_code: string;
  timezone: string;
  status: string;
};

export function OrganizationSettings() {
  const { account, loading: workspaceLoading, selectedOrganization, permissions } = useWorkspace();
  const [profile, setProfile] = useState<OrganizationProfile | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    if (!selectedOrganization) {
      setProfile(null);
      setLoading(false);
      return;
    }

    let active = true;
    setLoading(true);
    setError("");
    void apiData<OrganizationProfile>(`/organizations/${selectedOrganization.id}`)
      .then((response) => {
        if (active) setProfile(response.data);
      })
      .catch((caught: unknown) => {
        if (active) {
          setError(
            caught instanceof Error ? caught.message : "Organization details could not be loaded.",
          );
        }
      })
      .finally(() => {
        if (active) setLoading(false);
      });

    return () => {
      active = false;
    };
  }, [selectedOrganization]);

  if (workspaceLoading) return <OpenKundiLoader label="Checking organization access" />;

  if (!account) {
    return (
      <Card>
        <EmptyState
          description="Sign in before opening organization settings."
          icon="user"
          title="Sign in required"
        />
      </Card>
    );
  }

  if (!selectedOrganization) {
    return (
      <Card>
        <EmptyState
          description="Choose an organization first. Organization settings are always scoped to the active workspace."
          icon="building"
          title="Select an organization"
        />
      </Card>
    );
  }

  return (
    <div className="settings-stack">
      {error && <Feedback kind="error" role="alert">{error}</Feedback>}
      {loading ? (
        <OpenKundiLoader label="Loading organization settings" />
      ) : profile ? (
        <SettingsCard
          description="Identity values returned by the active organization's profile endpoint."
          title="Organization profile and contact"
        >
          <dl className="settings-definition-list">
            <div><dt>Name</dt><dd>{profile.name}</dd></div>
            <div><dt>Country</dt><dd>{profile.country_code}</dd></div>
            <div><dt>Currency</dt><dd>{profile.currency_code}</dd></div>
            <div><dt>Time zone</dt><dd>{profile.timezone}</dd></div>
            <div><dt>Status</dt><dd><StatusBadge>{profile.status}</StatusBadge></dd></div>
          </dl>
          <Feedback role="note">
            The current profile API is read-only and has no contact fields. Updating organization details, uploading a logo, and managing branding are awaiting backend support.
          </Feedback>
        </SettingsCard>
      ) : null}

      <MembershipSettings
        accountId={account.id}
        organizationId={selectedOrganization.id}
        permissions={permissions}
      />
      <OrganizationRolesSettings
        organizationId={selectedOrganization.id}
        permissions={permissions}
      />
      <FinanceSettings
        currencyCode={profile?.currency_code ?? selectedOrganization.currency_code}
        organizationId={selectedOrganization.id}
        permissions={permissions}
      />

      <SettingsCard
        description="No settings API or approved policy contract is available for these organization-wide preferences."
        title="Governance and notifications"
      >
        <div className="settings-feature-list">
          <article className="settings-feature">
            <div>
              <h3>Governance configuration</h3>
              <p>Governance records and workflows exist, but policy thresholds and organization-level governance preferences have no settings endpoint.</p>
            </div>
            <StatusBadge tone="warning">Backend support pending</StatusBadge>
          </article>
          <article className="settings-feature">
            <div>
              <h3>Organization notifications</h3>
              <p>The backend lists notifications but does not expose organization notification preferences.</p>
            </div>
            <StatusBadge tone="warning">Backend support pending</StatusBadge>
          </article>
        </div>
      </SettingsCard>
    </div>
  );
}
