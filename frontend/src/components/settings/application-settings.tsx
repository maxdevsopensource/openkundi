import { SettingsCard } from "@/components/settings/settings-card";
import { Feedback } from "@/components/ui/feedback";
import { StatusBadge } from "@/components/ui/status-badge";

const pendingAreas = [
  {
    title: "General application configuration",
    description: "Application-wide defaults and system preferences have no implemented settings API.",
  },
  {
    title: "Feature availability",
    description: "Feature flags are not exposed through a platform-administration contract.",
  },
  {
    title: "Security policies",
    description: "Platform security policy management and its administrator permissions are not implemented.",
  },
  {
    title: "Maintenance and platform administration",
    description: "Maintenance controls, system-wide operations, and platform administrator auditing are not available.",
  },
];

export function ApplicationSettings() {
  return (
    <div className="settings-stack">
      <SettingsCard
        description="System-wide controls must be protected by backend platform-administrator authorization."
        title="Application settings"
      >
        <Feedback role="note">
          Platform role and permission tables exist, but no implemented route evaluates platform-administrator assignments and no application-settings API exists. This page exposes no system configuration or controls; platform access must be enforced on the backend before administration is available.
        </Feedback>
        <div className="settings-feature-list">
          {pendingAreas.map((area) => (
            <article className="settings-feature" key={area.title}>
              <div>
                <h3>{area.title}</h3>
                <p>{area.description}</p>
              </div>
              <StatusBadge tone="warning">Backend support pending</StatusBadge>
            </article>
          ))}
        </div>
      </SettingsCard>
    </div>
  );
}
