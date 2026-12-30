import type { Metadata } from "next";
import { AppShell } from "@/components/layout/app-shell";
import { Card } from "@/components/ui/card";
import { EmptyState } from "@/components/ui/empty-state";
import { StatusBadge } from "@/components/ui/status-badge";

export const metadata: Metadata = { title: "Workspace settings" };

export default function OrganizationSettingsPage() {
  return (
    <AppShell>
      <div className="page-stack">
        <section className="page-heading">
          <div>
            <p className="eyebrow">Workspace</p>
            <h1>Workspace settings</h1>
            <p className="page-heading__description">
              Configuration for the selected organization workspace.
            </p>
          </div>
          <StatusBadge>Workspace unavailable</StatusBadge>
        </section>
        <Card>
          <EmptyState
            description="Workspace settings require an authorized organization context. No settings are editable in this preview."
            icon="settings"
            title="Select an organization"
          />
        </Card>
      </div>
    </AppShell>
  );
}
