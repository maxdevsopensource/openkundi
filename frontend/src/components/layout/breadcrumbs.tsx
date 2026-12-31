"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { Icon } from "@/components/ui/icon";

const labels: Record<string, string> = {
  organizations: "Organizations",
  organization: "Organization overview",
  app: "Application dashboard",
  governance: "Governance",
  finance: "Finance",
  profile: "Organization profile",
  settings: "Settings",
  account: "My account",
  application: "Application settings",
};

export function Breadcrumbs() {
  const pathname = usePathname();
  const segments = pathname.split("/").filter(Boolean);

  if (segments.length === 0) {
    return (
      <nav aria-label="Breadcrumb" className="breadcrumbs">
        <span aria-current="page">Dashboard</span>
      </nav>
    );
  }

  const items = segments.map((segment, index) => ({
    href: `/${segments.slice(0, index + 1).join("/")}`,
    label: segments[0] === "settings" && segment === "organization"
      ? "Organization settings"
      : labels[segment] ?? segment,
  }));

  return (
    <nav aria-label="Breadcrumb" className="breadcrumbs">
      <Link href="/">Home</Link>
      {items.map((item, index) => (
        <span className="breadcrumbs__item" key={item.href}>
          <Icon name="chevron-right" size={14} />
          {index === items.length - 1 ? (
            <span aria-current="page">{item.label}</span>
          ) : (
            <Link href={item.href}>{item.label}</Link>
          )}
        </span>
      ))}
    </nav>
  );
}
