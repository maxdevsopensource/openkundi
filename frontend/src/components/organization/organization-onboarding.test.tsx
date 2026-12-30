import { render, screen } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { OrganizationOnboarding } from "@/components/organization/organization-onboarding";

const { workspaceState } = vi.hoisted(() => ({
  workspaceState: {
    account: null as null | { id: string; email: string; full_name: string },
    selectedOrganization: null as null | {
      id: string;
      name: string;
      country_code: string;
      currency_code: string;
      timezone: string;
      status: string;
    },
    loading: false,
  },
}));

vi.mock("@/components/layout/workspace-provider", () => ({
  useWorkspace: () => workspaceState,
}));

describe("organization onboarding", () => {
  beforeEach(() => {
    workspaceState.account = null;
    workspaceState.selectedOrganization = null;
    workspaceState.loading = false;
  });

  it("requires sign-in before organization setup", () => {
    render(<OrganizationOnboarding />);
    expect(screen.getByRole("heading", { name: "Sign in required" })).toBeInTheDocument();
  });

  it("requires workspace selection after sign-in", () => {
    workspaceState.account = { id: "user-1", email: "pilot@example.com", full_name: "Pilot Admin" };
    render(<OrganizationOnboarding />);
    expect(screen.getByRole("heading", { name: "Choose an organization" })).toBeInTheDocument();
  });

  it("shows a synthetic-pilot-safe setup checklist", () => {
    workspaceState.account = { id: "user-1", email: "pilot@example.com", full_name: "Pilot Admin" };
    workspaceState.selectedOrganization = {
      id: "org-1",
      name: "Synthetic CBO",
      country_code: "KE",
      currency_code: "KES",
      timezone: "Africa/Nairobi",
      status: "active",
    };
    render(<OrganizationOnboarding />);

    expect(screen.getByRole("heading", { name: "Synthetic CBO" })).toBeInTheDocument();
    expect(screen.getByRole("heading", { name: "Review organization identity" })).toBeInTheDocument();
    expect(screen.getByRole("heading", { name: "Configure governance" })).toBeInTheDocument();
    expect(screen.getByRole("heading", { name: "Prepare finance" })).toBeInTheDocument();
    expect(screen.getByText(/synthetic identities and financial records/i)).toBeInTheDocument();
  });
});
