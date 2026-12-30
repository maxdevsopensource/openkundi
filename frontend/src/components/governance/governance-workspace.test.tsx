import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { GovernanceWorkspace } from "@/components/governance/governance-workspace";

const { apiDataMock, workspaceState } = vi.hoisted(() => ({
  apiDataMock: vi.fn(),
  workspaceState: {
    selectedOrganization: { id: "org-1", name: "Test CBO" },
    permissions: new Set(["memberships:read", "roles:update"]),
    account: { id: "user-1", full_name: "Test User" },
  },
}));

vi.mock("@/lib/api", () => ({
  apiData: apiDataMock,
  ApiError: class ApiError extends Error {},
}));

vi.mock("@/components/layout/workspace-provider", () => ({
  useWorkspace: () => workspaceState,
}));

describe("governance workspace", () => {
  beforeEach(() => {
    apiDataMock.mockReset();
    workspaceState.permissions = new Set(["memberships:read", "roles:update"]);
  });

  it("uses live organization routes and submits a real structure request", async () => {
    const structures: Array<{ id: string; name: string; description: string | null; status: string }> = [];
    apiDataMock.mockImplementation(async (path: string, options?: RequestInit) => {
      if (path === "/organizations/org-1/governance/structures") {
        if (options?.method === "POST") {
          const submitted = JSON.parse(String(options.body)) as { name: string; description: string | null };
          const created = { id: "structure-1", ...submitted, status: "draft" };
          structures.push(created);
          return { data: created };
        }
        return { data: structures };
      }
      if (path === "/organizations/org-1/meetings") return { data: [] };
      if (path === "/organizations/org-1/actions") return { data: [] };
      if (path === "/organizations/org-1/memberships") return { data: [] };
      if (path.endsWith("/structures/structure-1/positions")) return { data: [] };
      throw new Error(`Unexpected API request: ${path}`);
    });

    render(<GovernanceWorkspace />);
    expect(await screen.findByText("No governance structure yet")).toBeInTheDocument();
    expect(screen.getByText(/Governance positions do not grant application permissions/)).toBeInTheDocument();
    fireEvent.change(screen.getByLabelText("Structure name"), {
      target: { value: "Executive Committee" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Create draft" }));

    expect(await screen.findByText("Executive Committee")).toBeInTheDocument();
    await waitFor(() => expect(apiDataMock).toHaveBeenCalledWith(
      "/organizations/org-1/governance/structures",
      expect.objectContaining({
        method: "POST",
        body: JSON.stringify({ name: "Executive Committee", description: null }),
      }),
    ));
  });

  it("does not render administration forms without the active backend permission", async () => {
    workspaceState.permissions = new Set(["memberships:read"]);
    apiDataMock.mockImplementation(async (path: string) => {
      if (path === "/organizations/org-1/governance/structures") return { data: [] };
      if (path === "/organizations/org-1/meetings") return { data: [] };
      if (path === "/organizations/org-1/actions") return { data: [] };
      if (path === "/organizations/org-1/memberships") return { data: [] };
      throw new Error(`Unexpected API request: ${path}`);
    });

    render(<GovernanceWorkspace />);
    expect(await screen.findByText("No governance structure yet")).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Create draft" })).not.toBeInTheDocument();
    expect(screen.getByText("Your access is read-only. Governance changes require an active server-side permission.")).toBeInTheDocument();
  });
});
