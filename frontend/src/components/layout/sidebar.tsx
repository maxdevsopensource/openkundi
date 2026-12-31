"use client";

import Link from "next/link";
import Image from "next/image";
import { usePathname } from "next/navigation";
import type { KeyboardEventHandler } from "react";
import { Icon, type IconName } from "@/components/ui/icon";

type NavigationItem = {
  href: string;
  label: string;
  icon: IconName;
};

const platformItems: NavigationItem[] = [
  { href: "/app", label: "Dashboard", icon: "grid" },
  { href: "/organizations", label: "Organizations", icon: "building" },
  { href: "/settings", label: "Settings", icon: "settings" },
];

const workspaceItems: NavigationItem[] = [
  { href: "/organization", label: "Overview", icon: "home" },
  { href: "/organization/governance", label: "Governance", icon: "governance" },
  { href: "/organization/finance", label: "Finance", icon: "finance" },
  { href: "/organization/profile", label: "Organization profile", icon: "document" },
];

type SidebarProps = {
  mobileOpen: boolean;
  onNavigate: () => void;
  onKeyDown: KeyboardEventHandler<HTMLElement>;
};

export function Sidebar({ mobileOpen, onNavigate, onKeyDown }: SidebarProps) {
  const pathname = usePathname();

  function renderItems(items: NavigationItem[]) {
    return items.map((item) => {
      const isActive = item.href === "/"
        ? pathname === "/"
        : item.href === "/settings"
          ? pathname === "/settings" || pathname.startsWith("/settings/")
          : pathname === item.href || pathname.startsWith(`${item.href}/`);

      return (
        <Link
          aria-current={isActive ? "page" : undefined}
          className={`sidebar__link${isActive ? " sidebar__link--active" : ""}`}
          href={item.href}
          key={item.href}
          onClick={onNavigate}
        >
          <Icon name={item.icon} />
          <span>{item.label}</span>
        </Link>
      );
    });
  }

  return (
    <nav
      aria-label="Primary navigation"
      className={`sidebar${mobileOpen ? " sidebar--open" : ""}`}
      id="primary-navigation"
      onKeyDown={onKeyDown}
    >
      <Link aria-label="OpenKundi home" className="brand" href="/" onClick={onNavigate}>
        <Image
          alt=""
          className="brand__mark-image"
          height={36}
          src="/android-chrome-192x192.png"
          width={36}
        />
        <span className="brand__wordmark">
          <span className="brand__wordmark-open">Open</span>
          <span className="brand__wordmark-kundi">Kundi</span>
        </span>
      </Link>
      <div className="sidebar__nav">
        <p className="sidebar__label">Platform</p>
        {renderItems(platformItems)}
        <p className="sidebar__label sidebar__label--workspace">Workspace</p>
        <p className="sidebar__workspace">No organization selected</p>
        {renderItems(workspaceItems)}
      </div>
      <div className="sidebar__footer">
        <Image
          alt="OpenKundi — Empowering Communities Through Technology"
          className="sidebar__footer-logo"
          height={195}
          loading="eager"
          sizes="(max-width: 760px) 260px, (max-width: 1100px) 195px, 222px"
          src="/logob.png"
          width={609}
        />
      </div>
    </nav>
  );
}
