import type { Metadata } from "next";
import { AppShell } from "@/components/layout/app-shell";
import { GovernanceWorkspace } from "@/components/governance/governance-workspace";

export const metadata: Metadata = { title: "Governance" };

export default function GovernancePage() {
  return (
    <AppShell>
      <GovernanceWorkspace />
    </AppShell>
  );
}
