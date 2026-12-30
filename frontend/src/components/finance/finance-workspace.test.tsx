import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { FinanceWorkspace } from "@/components/finance/finance-workspace";

const { apiDataMock, workspaceState } = vi.hoisted(() => ({
  apiDataMock: vi.fn(),
  workspaceState: {
    selectedOrganization: {
      id: "org-1",
      name: "Test CBO",
      currency_code: "KES",
      country_code: "KE",
      timezone: "Africa/Nairobi",
      status: "active",
    },
    permissions: new Set<string>(),
  },
}));

vi.mock("@/lib/api", () => ({
  apiData: apiDataMock,
  ApiError: class ApiError extends Error {
    constructor(message: string, readonly status: number) {
      super(message);
    }
  },
  createIdempotencyKey: () => "00000000-0000-4000-8000-000000000001",
}));

vi.mock("@/components/layout/workspace-provider", () => ({
  useWorkspace: () => workspaceState,
}));

function setNoFinanceData() {
  apiDataMock.mockImplementation(async (path: string) => {
    if (path.endsWith("/finance/settings")) return { data: null };
    if (path.endsWith("/finance/accounts")) return { data: [] };
    if (path.endsWith("/finance/periods")) return { data: [] };
    if (path.endsWith("/contributions")) return { data: [] };
    if (path.endsWith("/contributions/obligations")) return { data: [] };
    if (path.endsWith("/finance/income")) return { data: [] };
    if (path.endsWith("/finance/expenses")) return { data: [] };
    if (path.endsWith("/payments/requests")) return { data: [] };
    if (path.endsWith("/payments")) return { data: [] };
    if (path.endsWith("/finance/transactions")) return { data: [] };
    if (path.endsWith("/finance/reconciliations")) return { data: [] };
    if (path.includes("trial-balance")) return { data: { data: [], totals: { debit: "0", credit: "0", balanced: true } } };
    throw new Error(`Unexpected API request: ${path}`);
  });
}

describe("finance workspace", () => {
  beforeEach(() => {
    apiDataMock.mockReset();
    workspaceState.permissions = new Set<string>();
  });

  it("does not request financial data until proposed permissions are active", async () => {
    render(<FinanceWorkspace />);
    expect(await screen.findByText("Finance access pending")).toBeInTheDocument();
    expect(screen.getByText("Policy approval required")).toBeInTheDocument();
    expect(apiDataMock).not.toHaveBeenCalled();
  });

  it("renders live overview data and hides unauthorized mutations", async () => {
    workspaceState.permissions = new Set(["finance:read"]);
    setNoFinanceData();
    render(<FinanceWorkspace />);

    expect(await screen.findByText("Chart of accounts")).toBeInTheDocument();
    expect(screen.getByText("No accounts configured")).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Create draft" })).not.toBeInTheDocument();
  });

  it("submits a contribution with an idempotency key and fixed payload", async () => {
    workspaceState.permissions = new Set(["finance:read", "contributions:create"]);
    setNoFinanceData();
    apiDataMock.mockImplementation(async (path: string, options?: RequestInit) => {
      if (path.endsWith("/contributions") && options?.method === "POST") {
        return { data: { id: "contribution-1", status: "pending_verification" } };
      }
      if (path.endsWith("/finance/settings")) return { data: null };
      if (path.endsWith("/finance/accounts")) return { data: [] };
      if (path.endsWith("/finance/periods")) return { data: [] };
      if (path.endsWith("/contributions")) return { data: [] };
      if (path.endsWith("/contributions/obligations")) return { data: [] };
      if (path.endsWith("/finance/income")) return { data: [] };
      if (path.endsWith("/finance/expenses")) return { data: [] };
      if (path.endsWith("/payments/requests")) return { data: [] };
      if (path.endsWith("/payments")) return { data: [] };
      if (path.endsWith("/finance/transactions")) return { data: [] };
      if (path.endsWith("/finance/reconciliations")) return { data: [] };
      if (path.includes("trial-balance")) return { data: { data: [], totals: { debit: "0", credit: "0", balanced: true } } };
      throw new Error(`Unexpected API request: ${path}`);
    });

    render(<FinanceWorkspace />);
    await screen.findByText("Chart of accounts");
    fireEvent.click(screen.getByRole("tab", { name: "Contributions & income" }));
    fireEvent.change(screen.getByLabelText("Amount"), { target: { value: "125.2500" } });
    fireEvent.change(screen.getByLabelText("Currency"), { target: { value: "KES" } });
    fireEvent.change(screen.getByLabelText("Contribution type"), { target: { value: "Monthly contribution" } });
    fireEvent.change(screen.getByLabelText("Accounting date"), { target: { value: "2026-12-30" } });
    fireEvent.click(screen.getByRole("button", { name: "Submit contribution" }));

    await waitFor(() => expect(apiDataMock).toHaveBeenCalledWith(
      "/organizations/org-1/contributions",
      expect.objectContaining({
        method: "POST",
        headers: { "Idempotency-Key": "00000000-0000-4000-8000-000000000001" },
      }),
    ));
  });

  it("shows assigned approvals and records an approval decision", async () => {
    workspaceState.permissions = new Set([
      "finance:read",
      "approvals:read",
      "approvals:decide",
    ]);
    apiDataMock.mockImplementation(async (path: string, options?: RequestInit) => {
      if (path.endsWith("/approvals") && options?.method === "POST") {
        return { data: { approval_status: "approved" } };
      }
      if (path.endsWith("/approvals")) {
        return {
          data: [{
            id: "approval-1",
            request_id: "payment-1",
            amount: "5000",
            currency: "KES",
            purpose: "Committee supplies",
            instance_status: "pending",
            assignment_status: "pending",
            step_status: "active",
          }],
        };
      }
      if (path.endsWith("/finance/settings")) return { data: null };
      if (path.endsWith("/finance/accounts")) return { data: [] };
      if (path.endsWith("/finance/periods")) return { data: [] };
      if (path.endsWith("/contributions")) return { data: [] };
      if (path.endsWith("/contributions/obligations")) return { data: [] };
      if (path.endsWith("/finance/income")) return { data: [] };
      if (path.endsWith("/finance/expenses")) return { data: [] };
      if (path.endsWith("/payments/requests")) return { data: [] };
      if (path.endsWith("/payments")) return { data: [] };
      if (path.endsWith("/finance/transactions")) return { data: [] };
      if (path.endsWith("/finance/reconciliations")) return { data: [] };
      if (path.includes("trial-balance")) return { data: { data: [], totals: { debit: "0", credit: "0", balanced: true } } };
      throw new Error(`Unexpected API request: ${path}`);
    });

    render(<FinanceWorkspace />);
    await screen.findByText("Chart of accounts");
    fireEvent.click(screen.getByRole("tab", { name: "Payments" }));
    expect(await screen.findByText("Committee supplies")).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Approve" }));

    await waitFor(() => expect(apiDataMock).toHaveBeenCalledWith(
      "/organizations/org-1/approvals/approval-1/decisions",
      expect.objectContaining({ method: "POST" }),
    ));
  });

  it("hides unavailable reconciliation and reversal operations", async () => {
    workspaceState.permissions = new Set(["finance:read"]);
    setNoFinanceData();
    render(<FinanceWorkspace />);
    await screen.findByText("Chart of accounts");
    fireEvent.click(screen.getByRole("tab", { name: "Reconciliation" }));

    expect(screen.getByText(/require approved finance permissions/i)).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Create reconciliation" })).not.toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Create reversal" })).not.toBeInTheDocument();
  });
});
