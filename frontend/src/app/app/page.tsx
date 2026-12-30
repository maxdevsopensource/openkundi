import type { Metadata } from "next";
import { AppShell } from "@/components/layout/app-shell";
import { Dashboard } from "@/components/dashboard/dashboard";

export const metadata: Metadata = { title: "Application dashboard" };

export default function AppDashboardPage() {
  return (
    <AppShell>
      <Dashboard />
    </AppShell>
  );
}
