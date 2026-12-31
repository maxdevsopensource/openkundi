import type { ReactNode } from "react";
import { Card } from "@/components/ui/card";

export function SettingsCard({
  title,
  description,
  children,
  className = "",
}: {
  title: string;
  description: string;
  children: ReactNode;
  className?: string;
}) {
  return (
    <Card className={`settings-card ${className}`.trim()}>
      <header className="settings-card__header">
        <div>
          <h2>{title}</h2>
          <p>{description}</p>
        </div>
      </header>
      {children}
    </Card>
  );
}
