"use client";

import { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { DismissiblePopover } from "@/components/layout/dismissible-popover";
import { useWorkspace } from "@/components/layout/workspace-provider";
import { ApiError } from "@/lib/api";
import { Button } from "@/components/ui/button";
import { EmptyState } from "@/components/ui/empty-state";
import { Feedback } from "@/components/ui/feedback";
import { Icon } from "@/components/ui/icon";

export function WorkspaceSwitcher() {
  const {
    organizations,
    selectedOrganization,
    loading,
    error,
    selectOrganization,
  } = useWorkspace();
  const [pendingId, setPendingId] = useState<string | null>(null);
  const [selectionError, setSelectionError] = useState<string | null>(null);

  return (
    <DismissiblePopover>
      <summary aria-label="Choose organization workspace" className="popover__trigger workspace-switcher">
        <span className="workspace-switcher__mark" aria-hidden="true">
          <Icon name="building" size={16} />
        </span>
        <span className="workspace-switcher__label">
          <small>Workspace</small>
          <strong>{selectedOrganization?.name ?? "Select organization"}</strong>
        </span>
        <Icon name="chevron-down" size={16} />
      </summary>
      <div className="popover__panel workspace-switcher__panel">
        <p className="popover__eyebrow">Your organizations</p>
        {loading ? (
          <p className="popover__eyebrow">Loading organizations…</p>
        ) : organizations.length === 0 ? (
          <EmptyState
            compact
            description={error ?? "Sign in and join an organization to access its workspace."}
            icon="building"
            title="No organizations available"
            action={<Link className="text-link" href="/organizations">View organization access</Link>}
          />
        ) : (
          <ul className="workspace-list">
            {organizations.map((organization) => (
              <li key={organization.id}>
                <button
                  aria-current={selectedOrganization?.id === organization.id ? "true" : undefined}
                  className="workspace-list__button"
                  disabled={pendingId !== null}
                  onClick={async () => {
                    setPendingId(organization.id);
                    setSelectionError(null);
                    try {
                      await selectOrganization(organization);
                    } catch (caught) {
                      setSelectionError(caught instanceof ApiError
                        ? caught.message
                        : "The workspace could not be selected.");
                    } finally {
                      setPendingId(null);
                    }
                  }}
                  type="button"
                >
                  <Icon name="building" size={16} />
                  <span>{organization.name}</span>
                  {selectedOrganization?.id === organization.id && <Icon name="check" size={16} />}
                </button>
              </li>
            ))}
          </ul>
        )}
        {selectionError && <Feedback kind="error">{selectionError}</Feedback>}
      </div>
    </DismissiblePopover>
  );
}

export function AccountMenu() {
  const { account, signOut } = useWorkspace();
  const router = useRouter();
  const [error, setError] = useState<string | null>(null);

  return (
    <DismissiblePopover>
      <summary aria-label="Open account menu" className="popover__trigger account-menu">
        <span aria-hidden="true" className="avatar avatar--guest">
          <Icon name="user" size={17} />
        </span>
        <span className="account-menu__label">
          <strong>{account?.full_name ?? "Guest"}</strong>
          <small>{account?.email ?? "Not signed in"}</small>
        </span>
        <Icon name="chevron-down" size={16} />
      </summary>
      <div className="popover__panel account-menu__panel">
        <div className="account-menu__identity">
          <span aria-hidden="true" className="avatar avatar--guest">
            <Icon name="user" size={17} />
          </span>
          <span>
            <strong>{account?.full_name ?? "Guest session"}</strong>
            <small>{account?.email ?? "Authentication is not connected"}</small>
          </span>
        </div>
        {error && <Feedback kind="error">{error}</Feedback>}
        {account ? (
          <button
            className="account-menu__link"
            onClick={async () => {
              setError(null);
              try {
                await signOut();
                router.push("/login");
              } catch (caught) {
                setError(caught instanceof Error ? caught.message : "Sign out failed.");
              }
            }}
            type="button"
          >
            Sign out
          </button>
        ) : (
          <>
            <Link className="account-menu__link" href="/login">Sign in</Link>
            <Link className="account-menu__link" href="/register">Create an account</Link>
          </>
        )}
      </div>
    </DismissiblePopover>
  );
}

export function NotificationMenu({ onOpen }: { onOpen: () => void }) {
  return (
    <Button
      aria-label="Open notifications"
      className="icon-button notification-trigger"
      onClick={onOpen}
      type="button"
      variant="ghost"
    >
      <Icon name="bell" />
    </Button>
  );
}
