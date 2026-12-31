"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

const areas = [
  { href: "/settings/account", label: "My Account" },
  { href: "/settings/organization", label: "Organization" },
  { href: "/settings/application", label: "Application" },
];

export function SettingsNavigation() {
  const pathname = usePathname();

  return (
    <nav aria-label="Settings areas" className="settings-navigation">
      {areas.map((area) => {
        const active = pathname === area.href || pathname.startsWith(`${area.href}/`);
        return (
          <Link
            aria-current={active ? "page" : undefined}
            className={`settings-navigation__link${active ? " settings-navigation__link--active" : ""}`}
            href={area.href}
            key={area.href}
          >
            {area.label}
          </Link>
        );
      })}
    </nav>
  );
}
