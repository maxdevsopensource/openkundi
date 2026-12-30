import type { Metadata } from "next";
import { AppShell } from "@/components/layout/app-shell";
import { Card } from "@/components/ui/card";
import { EmptyState } from "@/components/ui/empty-state";
import { StatusBadge } from "@/components/ui/status-badge";

export const metadata: Metadata = { title: "Organization profile" };

export default function OrganizationProfilePage() {
  return (
    <AppShell>
      <div className="page-stack">
        <section className="page-heading">
          <div>
            <p className="eyebrow">Workspace</p>
            <h1>Organization profile</h1>
            <p className="page-heading__description">
              Organization identity and public-facing details.
            </p>
          </div>
          <StatusBadge>Workspace unavailable</StatusBadge>
        </section>
        <Card>
          <EmptyState
            description="Select an organization and connect the profile service to view or manage its details."
            icon="building"
            title="No organization selected"
          />
        </Card>
      </div>
    </AppShell>
  );
}
