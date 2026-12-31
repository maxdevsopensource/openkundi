import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { AccountSettings } from "@/components/settings/account-settings";
import { ApplicationSettings } from "@/components/settings/application-settings";
import { OrganizationSettings } from "@/components/settings/organization-settings";

const { apiDataMock, apiRequestMock, workspaceMock } = vi.hoisted(() => ({
  apiDataMock: vi.fn(),
  apiRequestMock: vi.fn(),
  workspaceMock: vi.fn(),
}));

vi.mock("@/lib/api", () => ({
  apiData: apiDataMock,
  apiRequest: apiRequestMock,
}));

vi.mock("@/components/layout/workspace-provider", () => ({
  useWorkspace: workspaceMock,
}));

const activeWorkspace = {
  account: {
    id: "account-1",
    email: "person@example.test",
    full_name: "Example Person",
    status: "active",
  },
  loading: false,
  error: null,
  refresh: vi.fn().mockResolvedValue(undefined),
  selectedOrganization: {
    id: "org-1",
    name: "Community Organization",
    country_code: "KE",
    currency_code: "KES",
    timezone: "Africa/Nairobi",
    status: "active",
  },
  permissions: new Set([
    "memberships:read",
    "memberships:invite",
    "memberships:update",
    "roles:read",
    "roles:update",
  ]),
};

const permission = {
  key: "memberships:read",
  name: "Read memberships",
  domain: "membership",
  description: "View organization membership records.",
  scope: "organization",
  restriction: "Active organization membership is required.",
};

beforeEach(() => {
  apiDataMock.mockReset();
  apiRequestMock.mockReset();
  workspaceMock.mockReset();
  workspaceMock.mockReturnValue(activeWorkspace);
  activeWorkspace.refresh.mockClear();
  apiDataMock.mockImplementation((path: string, options?: RequestInit) => {
    if (path === "/auth/session") {
      return Promise.resolve({ data: { expires_at: "2026-12-31T10:00:00Z" } });
    }
    if (path === "/organizations/org-1") {
      return Promise.resolve({
        data: {
          id: "org-1",
          name: "Community Organization",
          country_code: "KE",
          currency_code: "KES",
          timezone: "Africa/Nairobi",
          status: "active",
        },
      });
    }
    if (path === "/organizations/org-1/memberships") {
      return Promise.resolve({
        data: [{
          id: "membership-1",
          user_id: "member-2",
          status: "active",
          joined_at: "2026-12-01T00:00:00Z",
        }],
      });
    }
    if (path === "/organizations/org-1/memberships/invitations" && options?.method === "POST") {
      return Promise.resolve({
        data: {
          id: "invitation-1",
          status: "pending",
          expires_at: "2027-01-07T00:00:00Z",
        },
      });
    }
    if (path === "/organizations/org-1/roles" && options?.method === "POST") {
      return Promise.resolve({
        data: {
          id: "role-1",
          name: "Coordinator",
          description: null,
          role_type: "custom",
          permissions: ["memberships:read"],
        },
      });
    }
    if (path === "/organizations/org-1/roles") {
      return Promise.resolve({ data: [] });
    }
    if (path === "/organizations/org-1/permission-catalog") {
      return Promise.resolve({ data: [permission] });
    }
    return Promise.reject(new Error(`Unexpected API request: ${path}`));
  });
  apiRequestMock.mockResolvedValue(undefined);
});

describe("account settings", () => {
  it("changes the password through the authenticated API and requires confirmation", async () => {
    render(<AccountSettings />);

    expect(await screen.findByText("person@example.test")).toBeInTheDocument();
    fireEvent.change(screen.getByLabelText(/Current password/), {
      target: { value: "current-password" },
    });
    fireEvent.change(screen.getByLabelText(/New password/), {
      target: { value: "new-password-with-12" },
    });
    fireEvent.change(screen.getByLabelText(/Confirm new password/), {
      target: { value: "new-password-with-12" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Update password" }));
    expect(apiRequestMock).not.toHaveBeenCalled();

    fireEvent.click(screen.getByLabelText(/I understand that changing my password/));
    fireEvent.click(screen.getByRole("button", { name: "Update password" }));

    await waitFor(() => expect(apiRequestMock).toHaveBeenCalledWith(
      "/auth/password/change",
      expect.objectContaining({
        method: "POST",
        body: JSON.stringify({
          current_password: "current-password",
          password: "new-password-with-12",
        }),
      }),
    ));
    expect(activeWorkspace.refresh).toHaveBeenCalled();
    expect(await screen.findByText(/Password changed and all sessions revoked/)).toBeInTheDocument();
  });
});

describe("organization settings", () => {
  it("uses the selected organization for profile and invitation operations", async () => {
    render(<OrganizationSettings />);

    expect(await screen.findByText("Community Organization")).toBeInTheDocument();
    expect(await screen.findByText("member-2")).toBeInTheDocument();
    fireEvent.change(screen.getByLabelText(/Invite by email/), {
      target: { value: "new.member@example.test" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Create invitation" }));

    await waitFor(() => expect(apiDataMock).toHaveBeenCalledWith(
      "/organizations/org-1/memberships/invitations",
      expect.objectContaining({
        method: "POST",
        body: JSON.stringify({ email: "new.member@example.test" }),
      }),
    ));
    expect(await screen.findByText(/does not send invitation email/)).toBeInTheDocument();
    expect(apiDataMock).not.toHaveBeenCalledWith(
      "/organizations/org-1/finance/settings",
      expect.anything(),
    );
  });

  it("does not request organization data without an active organization", () => {
    workspaceMock.mockReturnValue({
      ...activeWorkspace,
      selectedOrganization: null,
    });
    render(<OrganizationSettings />);

    expect(screen.getByText("Select an organization")).toBeInTheDocument();
    expect(apiDataMock).not.toHaveBeenCalled();
  });

  it("creates custom roles through the active organization's RBAC API", async () => {
    render(<OrganizationSettings />);
    await screen.findByText("Roles and permissions");

    fireEvent.change(screen.getByLabelText(/Role name/), {
      target: { value: "Coordinator" },
    });
    fireEvent.click(screen.getByLabelText(/Read memberships/));
    fireEvent.click(screen.getByLabelText(/I have reviewed the permissions/));
    fireEvent.click(screen.getByRole("button", { name: "Create custom role" }));

    await waitFor(() => expect(apiDataMock).toHaveBeenCalledWith(
      "/organizations/org-1/roles",
      expect.objectContaining({
        method: "POST",
        body: JSON.stringify({
          name: "Coordinator",
          description: null,
          permission_keys: ["memberships:read"],
        }),
      }),
    ));
    expect(await screen.findByText("The custom role was created.")).toBeInTheDocument();
  });
});

describe("application settings", () => {
  it("exposes no application controls without backend platform-admin authorization", () => {
    render(<ApplicationSettings />);

    // The component renders a note explaining no routes or API exist yet.
    expect(screen.getByText(/Platform role and permission tables exist/)).toBeInTheDocument();
    expect(screen.getAllByText("Backend support pending")).toHaveLength(4);
    expect(screen.queryByRole("button")).not.toBeInTheDocument();
  });
});
