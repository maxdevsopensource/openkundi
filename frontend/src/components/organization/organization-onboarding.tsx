"use client";

import Link from "next/link";
import { useWorkspace } from "@/components/layout/workspace-provider";
import { Card } from "@/components/ui/card";
import { EmptyState } from "@/components/ui/empty-state";
import { Icon } from "@/components/ui/icon";
import { StatusBadge } from "@/components/ui/status-badge";

export function OrganizationOnboarding() {
  const { account, selectedOrganization, loading } = useWorkspace();

  if (loading) {
    return (
      <Card>
        <EmptyState
          description="Verifying your organization access."
          icon="building"
          title="Loading workspace"
        />
      </Card>
    );
  }

  if (!account) {
    return (
      <div className="page-stack">
        <section className="page-heading">
          <div>
            <p className="eyebrow">Organization workspace</p>
            <h1>Organization overview</h1>
          </div>
        </section>
        <Card>
          <EmptyState
            description="Sign in before choosing or creating an organization workspace."
            icon="building"
            title="Sign in required"
            action={<Link className="button button--primary" href="/login">Sign in</Link>}
          />
        </Card>
      </div>
    );
  }

  if (!selectedOrganization) {
    return (
      <div className="page-stack">
        <section className="page-heading">
          <div>
            <p className="eyebrow">Organization workspace</p>
            <h1>Organization overview</h1>
          </div>
          <StatusBadge tone="warning">Workspace not selected</StatusBadge>
        </section>
        <Card>
          <EmptyState
            description="Choose an organization you belong to. OpenKundi will verify your membership before showing workspace information."
            icon="building"
            title="Choose an organization"
            action={
              <Link className="button button--secondary" href="/organizations">
                <Icon name="building" size={16} />
                Select organization
              </Link>
            }
          />
        </Card>
      </div>
    );
  }

  const setupSteps = [
    {
      title: "Review organization identity",
      description: "Confirm the organization name, country, currency and time zone.",
      href: "/organization/profile",
      status: "Review",
    },
    {
      title: "Configure governance",
      description: "Review structures, leadership, meetings and assigned responsibilities.",
      href: "/organization/governance",
      status: "Configure",
    },
    {
      title: "Prepare finance",
      description: "Check available accounts and periods. Opening balances remain a pending-policy action.",
      href: "/organization/finance",
      status: "Check",
    },
  ];

  return (
    <div className="page-stack organization-onboarding">
      <section className="page-heading">
        <div>
          <p className="eyebrow">Organization workspace</p>
          <h1>{selectedOrganization.name}</h1>
          <p className="page-heading__description">
            Controlled pilot setup for the initial administrator and authorized test users.
          </p>
        </div>
        <StatusBadge tone="success">Workspace active</StatusBadge>
      </section>

      <Card className="organization-onboarding__summary">
        <div>
          <h2>Organization setup</h2>
          <p>Complete the approved setup steps before using this workspace for pilot transactions.</p>
        </div>
        <dl className="organization-onboarding__details">
          <div><dt>Country</dt><dd>{selectedOrganization.country_code}</dd></div>
          <div><dt>Currency</dt><dd>{selectedOrganization.currency_code}</dd></div>
          <div><dt>Time zone</dt><dd>{selectedOrganization.timezone}</dd></div>
        </dl>
      </Card>

      <section aria-label="Pilot setup checklist" className="organization-onboarding__steps">
        {setupSteps.map((step, index) => (
          <Card className="organization-onboarding__step" key={step.title}>
            <span aria-label={`Step ${index + 1}`} className="organization-onboarding__step-number">
              {index + 1}
            </span>
            <div>
              <h2>{step.title}</h2>
              <p>{step.description}</p>
            </div>
            <Link className="button button--secondary" href={step.href}>
              {step.status}
              <Icon name="chevron-right" size={15} />
            </Link>
          </Card>
        ))}
      </section>

      <Card className="organization-onboarding__notice">
        <div className="notice-strip__icon"><Icon name="alert" size={18} /></div>
        <div>
          <strong>Pilot safety</strong>
          <p>Use only synthetic identities and financial records. Proposed permissions and unresolved financial policies remain inactive.</p>
        </div>
      </Card>
    </div>
  );
}
