import type { Metadata } from "next";
import { AppShell } from "@/components/layout/app-shell";
import { OrganizationOnboarding } from "@/components/organization/organization-onboarding";

export const metadata: Metadata = { title: "Organization overview" };

export default function OrganizationOverviewPage() {
  return (
    <AppShell>
      <OrganizationOnboarding />
    </AppShell>
  );
}
