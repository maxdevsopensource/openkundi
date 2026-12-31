"use client";

import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";
import type { ReactNode } from "react";
import { apiData, ApiError } from "@/lib/api";

export type Organization = {
  id: string;
  name: string;
  country_code: string;
  currency_code: string;
  timezone: string;
  status: string;
};

type Account = {
  id: string;
  email: string;
  full_name: string;
  status: string;
};

type WorkspaceContextValue = {
  account: Account | null;
  organizations: Organization[];
  selectedOrganization: Organization | null;
  permissions: ReadonlySet<string>;
  loading: boolean;
  error: string | null;
  refresh: () => Promise<void>;
  selectOrganization: (organization: Organization) => Promise<void>;
  signOut: () => Promise<void>;
};

const WorkspaceContext = createContext<WorkspaceContextValue | null>(null);
const selectedOrganizationStorageKey = "openkundi.selectedOrganizationId";

export function WorkspaceProvider({ children }: { children: ReactNode }) {
  const [account, setAccount] = useState<Account | null>(null);
  const [organizations, setOrganizations] = useState<Organization[]>([]);
  const [selectedOrganization, setSelectedOrganization] = useState<Organization | null>(null);
  const [permissions, setPermissions] = useState<ReadonlySet<string>>(new Set());
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const refresh = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const session = await apiData<{
        account: Account;
        authenticated: boolean;
      }>("/auth/session");
      setAccount(session.data.account);

      const organizationResponse = await apiData<Organization[]>("/me/organizations");
      setOrganizations(organizationResponse.data);
      const storedId = window.localStorage.getItem(selectedOrganizationStorageKey);
      const nextOrganization = organizationResponse.data.find((item) => item.id === storedId) ?? null;
      setSelectedOrganization(nextOrganization);

      if (nextOrganization) {
        const permissionResponse = await apiData<Array<{ key: string }>>(
          `/organizations/${nextOrganization.id}/permissions`,
        );
        setPermissions(new Set(permissionResponse.data.map((item) => item.key)));
      } else {
        setPermissions(new Set());
      }
    } catch (caught) {
      if (caught instanceof ApiError && caught.status === 401) {
        setAccount(null);
        setOrganizations([]);
        setSelectedOrganization(null);
        setPermissions(new Set());
        window.localStorage.removeItem(selectedOrganizationStorageKey);
      } else {
        setError(caught instanceof Error ? caught.message : "Workspace information could not be loaded.");
      }
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void refresh();
  }, [refresh]);

  const selectOrganization = useCallback(async (organization: Organization) => {
    await apiData(`/me/organizations/${organization.id}/select`, { method: "POST" });
    const permissionResponse = await apiData<Array<{ key: string }>>(
      `/organizations/${organization.id}/permissions`,
    );
    window.localStorage.setItem(selectedOrganizationStorageKey, organization.id);
    setSelectedOrganization(organization);
    setPermissions(new Set(permissionResponse.data.map((item) => item.key)));
    setError(null);
  }, []);

  const signOut = useCallback(async () => {
    await apiData<void>("/auth/logout", { method: "POST" });
    window.localStorage.removeItem(selectedOrganizationStorageKey);
    setAccount(null);
    setSelectedOrganization(null);
    setOrganizations([]);
    setPermissions(new Set());
  }, []);

  const value = useMemo<WorkspaceContextValue>(() => ({
    account,
    organizations,
    selectedOrganization,
    permissions,
    loading,
    error,
    refresh,
    selectOrganization,
    signOut,
  }), [
    account,
    organizations,
    selectedOrganization,
    permissions,
    loading,
    error,
    refresh,
    selectOrganization,
    signOut,
  ]);

  return <WorkspaceContext.Provider value={value}>{children}</WorkspaceContext.Provider>;
}

export function useWorkspace(): WorkspaceContextValue {
  const context = useContext(WorkspaceContext);
  if (!context) {
    return {
      account: null,
      organizations: [],
      selectedOrganization: null,
      permissions: new Set(),
      loading: true,
      error: null,
      refresh: async () => {},
      selectOrganization: async () => {
        throw new Error("Workspace provider is not available.");
      },
      signOut: async () => {},
    };
  }
  return context;
}
