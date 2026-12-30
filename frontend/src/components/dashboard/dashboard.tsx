import Link from "next/link";
import { Card } from "@/components/ui/card";
import { EmptyState } from "@/components/ui/empty-state";
import { Icon } from "@/components/ui/icon";

const summaryItems = [
  { label: "Members", note: "Membership overview", icon: "user" as const },
  { label: "Projects", note: "Programs and activities", icon: "grid" as const },
  { label: "Upcoming meetings", note: "Meetings and attendance", icon: "calendar" as const },
  { label: "Pending actions", note: "Items requiring attention", icon: "activity" as const },
];

export function Dashboard() {
  return (
    <div className="page-stack">
      <section className="page-heading">
        <div>
          <p className="eyebrow">Platform</p>
          <h1>Dashboard</h1>
          <p className="page-heading__description">
            A summary across your OpenKundi access will appear here when platform services are connected.
          </p>
        </div>
        <Link className="button button--secondary" href="/organizations">
          <Icon name="building" size={17} />
          Choose workspace
        </Link>
      </section>

      <div className="notice-strip" role="status">
        <span className="notice-strip__icon"><Icon name="alert" size={18} /></span>
        <span>
          <strong>Workspace not connected.</strong> The dashboard is an empty presentation state;
          no organization data is being shown.
        </span>
      </div>

      <section aria-label="Workspace summary" className="summary-grid">
        {summaryItems.map((item) => (
          <Card className="summary-card" key={item.label}>
            <div className="summary-card__top">
              <span>{item.label}</span>
              <span className="summary-card__icon"><Icon name={item.icon} /></span>
            </div>
            <p className="summary-card__value" aria-label={`${item.label} data unavailable`}>—</p>
            <p className="summary-card__note">{item.note}</p>
          </Card>
        ))}
      </section>

      <div className="dashboard-grid">
        <Card className="dashboard-panel dashboard-panel--activity">
          <div className="panel-heading">
            <div>
              <h2>Activity overview</h2>
              <p>Recent changes across your workspace</p>
            </div>
            <span className="status-badge">Not connected</span>
          </div>
          <EmptyState
            description="Activity will be shown when authorized workspace data is available."
            icon="activity"
            title="No activity to display"
          />
        </Card>

        <Card className="dashboard-panel">
          <div className="panel-heading">
            <div>
              <h2>Pending actions</h2>
              <p>Items that may need your attention</p>
            </div>
            <Icon name="arrow-up-right" />
          </div>
          <EmptyState
            compact
            description="Pending items cannot be checked until organization data is connected."
            icon="check"
            title="Actions unavailable"
          />
        </Card>

        <Card className="dashboard-panel dashboard-panel--recent">
          <div className="panel-heading">
            <div>
              <h2>Recent activity</h2>
              <p>Latest organization updates</p>
            </div>
            <Link href="/organizations">View workspaces</Link>
          </div>
          <EmptyState
            compact
            description="Updates are not available in this preview."
            icon="calendar"
            title="Nothing to show yet"
          />
        </Card>
      </div>
    </div>
  );
}
