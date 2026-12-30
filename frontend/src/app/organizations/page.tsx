"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { AppShell } from "@/components/layout/app-shell";
import { useWorkspace } from "@/components/layout/workspace-provider";
import { Card } from "@/components/ui/card";
import { EmptyState } from "@/components/ui/empty-state";
import { Feedback } from "@/components/ui/feedback";
import { OpenKundiLoader } from "@/components/ui/openkundi-loader";
import { ApiError } from "@/lib/api";

export default function OrganizationsPage() {
  const router = useRouter();
  const {
    account,
    organizations,
    selectedOrganization,
    loading,
    error,
    refresh,
    selectOrganization,
  } = useWorkspace();
  const [pendingId, setPendingId] = useState<string | null>(null);
  const [selectionError, setSelectionError] = useState<string | null>(null);

  return (
    <AppShell>
      <div className="page-stack">
        <section className="page-heading">
          <div>
            <p className="eyebrow">Platform</p>
            <h1>Your organizations</h1>
            <p className="page-heading__description">
              Choose an organization to enter its independent workspace.
            </p>
          </div>
        </section>
        {loading ? (
          <Card><OpenKundiLoader label="Checking your organization access" /></Card>
        ) : error ? (
          <Card>
            <Feedback kind="error">{error}</Feedback>
            <button className="button button--secondary" onClick={() => void refresh()} type="button">
              Try again
            </button>
          </Card>
        ) : !account ? (
          <Card>
            <EmptyState
              description="Sign in to view organizations where you have active membership."
              icon="building"
              title="Sign in required"
              action={<Link className="button button--primary" href="/login">Sign in</Link>}
            />
          </Card>
        ) : organizations.length === 0 ? (
          <Card>
            <EmptyState
              description="This account does not currently have an active organization membership."
              icon="building"
              title="No organizations available"
              action={<Link className="button button--secondary" href="/organization">Back to overview</Link>}
            />
          </Card>
        ) : (
          <section aria-label="Organizations you can access" className="organization-list">
            {organizations.map((organization) => (
              <Card className="organization-list__item" key={organization.id}>
                <div>
                  <p className="eyebrow">{organization.country_code} · {organization.status}</p>
                  <h2>{organization.name}</h2>
                  <p className="page-heading__description">
                    {organization.timezone} · {organization.currency_code}
                  </p>
                </div>
                <button
                  className={selectedOrganization?.id === organization.id
                    ? "button button--secondary"
                    : "button button--primary"}
                  disabled={pendingId !== null}
                  onClick={async () => {
                    setPendingId(organization.id);
                    setSelectionError(null);
                    try {
                      await selectOrganization(organization);
                      router.push("/organization");
                    } catch (caught) {
                      setSelectionError(caught instanceof ApiError
                        ? caught.message
                        : "The organization could not be selected.");
                    } finally {
                      setPendingId(null);
                    }
                  }}
                  type="button"
                >
                  {pendingId === organization.id
                    ? "Selecting…"
                    : selectedOrganization?.id === organization.id
                      ? "Open workspace"
                      : "Select workspace"}
                </button>
              </Card>
            ))}
            {selectionError && <Feedback kind="error">{selectionError}</Feedback>}
          </section>
        )}
      </div>
    </AppShell>
  );
}
