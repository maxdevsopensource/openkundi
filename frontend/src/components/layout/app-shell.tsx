"use client";

import { useCallback, useRef, useState } from "react";
import type { KeyboardEvent as ReactKeyboardEvent, ReactNode } from "react";
import { AccountMenu, NotificationMenu, WorkspaceSwitcher } from "@/components/layout/menus";
import { Sidebar } from "@/components/layout/sidebar";
import { Breadcrumbs } from "@/components/layout/breadcrumbs";
import { Button } from "@/components/ui/button";
import { Icon } from "@/components/ui/icon";
import { ThemeToggle } from "@/components/ui/theme-toggle";
import { NotificationDrawer } from "@/components/layout/notification-drawer";

export function AppShell({ children }: { children: ReactNode }) {
  const [mobileOpen, setMobileOpen] = useState(false);
  const [notificationsOpen, setNotificationsOpen] = useState(false);
  const menuButtonRef = useRef<HTMLButtonElement>(null);
  const closeNotifications = useCallback(() => setNotificationsOpen(false), []);

  function closeMobileNavigation() {
    setMobileOpen(false);
  }

  function handleNavigationKeyDown(event: ReactKeyboardEvent<HTMLElement>) {
    if (event.key === "Escape") {
      closeMobileNavigation();
      menuButtonRef.current?.focus();
    }
  }

  return (
    <div className="app-shell">
      <Sidebar
        mobileOpen={mobileOpen}
        onKeyDown={handleNavigationKeyDown}
        onNavigate={closeMobileNavigation}
      />
      {mobileOpen && (
        <button
          aria-label="Close navigation"
          className="sidebar-backdrop"
          onClick={closeMobileNavigation}
          type="button"
        />
      )}
      <div className="app-shell__main">
        <header className="topbar">
          <Button
            aria-controls="primary-navigation"
            aria-expanded={mobileOpen}
            aria-label={mobileOpen ? "Close navigation" : "Open navigation"}
            className="icon-button topbar__menu"
            onClick={() => setMobileOpen((open) => !open)}
            onKeyDown={handleNavigationKeyDown}
            ref={menuButtonRef}
            type="button"
            variant="ghost"
          >
            <Icon name={mobileOpen ? "close" : "menu"} />
          </Button>
          <div className="topbar__workspace">
            <WorkspaceSwitcher />
          </div>
          <div className="topbar__actions">
            <ThemeToggle />
            <NotificationMenu onOpen={() => setNotificationsOpen(true)} />
            <span aria-hidden="true" className="topbar__divider" />
            <AccountMenu />
          </div>
        </header>
        <main className="main-content" id="main-content">
          <Breadcrumbs />
          {children}
        </main>
      </div>
      <NotificationDrawer open={notificationsOpen} onClose={closeNotifications} />
    </div>
  );
}
