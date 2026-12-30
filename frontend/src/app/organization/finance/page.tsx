import type { Metadata } from "next";
import { AppShell } from "@/components/layout/app-shell";
import { FinanceWorkspace } from "@/components/finance/finance-workspace";

export const metadata: Metadata = { title: "Finance" };

export default function FinancePage() {
  return (
    <AppShell>
      <FinanceWorkspace />
    </AppShell>
  );
}
