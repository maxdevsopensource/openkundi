import type { Metadata } from "next";
import type { ReactNode } from "react";
import { AppShell } from "@/components/layout/app-shell";
import { SettingsNavigation } from "@/components/settings/settings-navigation";

export const metadata: Metadata = { title: "Settings" };

export default function SettingsLayout({ children }: { children: ReactNode }) {
  return (
    <AppShell>
      <div className="page-stack settings-layout">
        <section className="page-heading">
          <div>
            <p className="eyebrow">Your OpenKundi workspace</p>
            <h1>Settings</h1>
            <p className="page-heading__description">
              Manage your account, the active organization, and platform configuration.
            </p>
          </div>
        </section>
        <SettingsNavigation />
        {children}
      </div>
    </AppShell>
  );
}
