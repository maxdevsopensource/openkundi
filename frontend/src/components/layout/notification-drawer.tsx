"use client";

import { useEffect, useRef, useState } from "react";
import { apiData } from "@/lib/api";
import { useWorkspace } from "@/components/layout/workspace-provider";
import { Button } from "@/components/ui/button";
import { EmptyState } from "@/components/ui/empty-state";
import { Icon } from "@/components/ui/icon";
import { OpenKundiLoader } from "@/components/ui/openkundi-loader";

type Notification = {
  id: string;
  organization_id: string | null;
  title: string;
  body: string;
  payload: Record<string, unknown>;
  is_read: boolean;
  read_at: string | null;
  created_at: string;
};

export function NotificationDrawer({
  open,
  onClose,
}: {
  open: boolean;
  onClose: () => void;
}) {
  const { account } = useWorkspace();
  const [notifications, setNotifications] = useState<Notification[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const closeRef = useRef<HTMLButtonElement>(null);
  const drawerRef = useRef<HTMLElement>(null);

  useEffect(() => {
    if (!open) return;
    closeRef.current?.focus();
    function handleKeyDown(event: KeyboardEvent) {
      if (event.key === "Escape") {
        onClose();
        return;
      }
      if (event.key !== "Tab") return;
      const focusable = drawerRef.current?.querySelectorAll<HTMLElement>(
        'a[href], button:not([disabled]), input:not([disabled]), select:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex="-1"])',
      );
      if (!focusable?.length) {
        event.preventDefault();
        return;
      }
      const first = focusable[0];
      const last = focusable[focusable.length - 1];
      if (event.shiftKey && document.activeElement === first) {
        event.preventDefault();
        last.focus();
      } else if (!event.shiftKey && document.activeElement === last) {
        event.preventDefault();
        first.focus();
      }
    }
    document.addEventListener("keydown", handleKeyDown);
    return () => document.removeEventListener("keydown", handleKeyDown);
  }, [open, onClose]);

  useEffect(() => {
    if (!open || !account) return;
    let active = true;
    setLoading(true);
    setError(null);
    void apiData<Notification[]>("/me/notifications?page=1&page_size=50")
      .then((response) => {
        if (active) setNotifications(response.data);
      })
      .catch((caught: unknown) => {
        if (active) {
          setNotifications([]);
          setError(caught instanceof Error
            ? caught.message
            : "Notifications could not be loaded.");
        }
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [open, account]);

  if (!open) return null;

  return (
    <div className="notification-drawer-layer">
      <button
        aria-label="Close notifications"
        className="notification-drawer__backdrop"
        onClick={onClose}
        type="button"
      />
      <aside
        aria-labelledby="notification-drawer-title"
        aria-modal="true"
        className="notification-drawer"
        ref={drawerRef}
        role="dialog"
      >
        <header className="notification-drawer__header">
          <div>
            <p className="eyebrow">Your updates</p>
            <h2 id="notification-drawer-title">Notifications</h2>
          </div>
          <Button
            aria-label="Close notifications"
            className="icon-button"
            onClick={onClose}
            ref={closeRef}
            type="button"
            variant="ghost"
          >
            <Icon name="close" />
          </Button>
        </header>
        <div className="notification-drawer__content" aria-live="polite">
          {!account ? (
            <EmptyState
              description="Sign in to see notifications for your account."
              icon="bell"
              title="Sign in required"
            />
          ) : loading ? (
            <OpenKundiLoader label="Loading notifications" />
          ) : error ? (
            <div className="feedback feedback--error" role="alert">{error}</div>
          ) : notifications.length === 0 ? (
            <EmptyState
              description="New meeting invitations, decisions and action updates will appear here."
              icon="bell"
              title="You are all caught up"
            />
          ) : (
            <ol className="notification-list">
              {notifications.map((notification) => (
                <li
                  className={`notification-item${notification.is_read ? "" : " notification-item--unread"}`}
                  key={notification.id}
                >
                  <span aria-hidden="true" className="notification-item__indicator" />
                  <div className="notification-item__copy">
                    <div className="notification-item__title">
                      <strong>{notification.title}</strong>
                      {!notification.is_read && <span className="notification-unread-label">Unread</span>}
                    </div>
                    <p>{notification.body}</p>
                    <time dateTime={notification.created_at}>
                      {new Date(notification.created_at).toLocaleString()}
                    </time>
                  </div>
                </li>
              ))}
            </ol>
          )}
        </div>
        {account && !error && notifications.some((item) => !item.is_read) && (
          <p className="notification-drawer__note">
            Read-state controls are not available in the current notification API.
          </p>
        )}
      </aside>
    </div>
  );
}
