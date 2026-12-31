import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { DevDashboardAccess } from "@/components/auth/dev-dashboard-access";

const { apiRequestMock, pushMock, refreshMock } = vi.hoisted(() => ({
  apiRequestMock: vi.fn(),
  pushMock: vi.fn(),
  refreshMock: vi.fn(),
}));

vi.mock("@/lib/api", () => ({
  apiRequest: apiRequestMock,
  ApiError: class ApiError extends Error {},
}));

vi.mock("next/navigation", () => ({
  useRouter: () => ({ push: pushMock, refresh: refreshMock }),
}));

describe("development dashboard access", () => {
  beforeEach(() => {
    apiRequestMock.mockReset();
    pushMock.mockReset();
    refreshMock.mockReset();
  });

  it("starts the backend bootstrap and opens the organization chooser", async () => {
    apiRequestMock.mockResolvedValue({ data: {} });
    render(<DevDashboardAccess />);

    fireEvent.click(screen.getByRole("button", { name: "Open local development workspace" }));

    await waitFor(() => expect(apiRequestMock).toHaveBeenCalledWith(
      "/auth/development/bootstrap",
      { method: "POST" },
    ));
    expect(pushMock).toHaveBeenCalledWith("/organizations");
    expect(refreshMock).toHaveBeenCalled();
  });

  it("shows a loading state and disables repeat submissions", async () => {
    let finishRequest: (() => void) | undefined;
    apiRequestMock.mockReturnValue(new Promise((resolve) => {
      finishRequest = () => resolve({ data: {} });
    }));
    render(<DevDashboardAccess />);

    fireEvent.click(screen.getByRole("button", { name: "Open local development workspace" }));

    const button = await screen.findByRole("button", {
      name: "Opening development workspace…",
    });
    expect(button).toBeDisabled();
    finishRequest?.();
    await waitFor(() => expect(button).toBeEnabled());
  });

  it("surfaces a disabled-backend error without navigating", async () => {
    apiRequestMock.mockRejectedValue(new Error("Bootstrap is disabled."));
    render(<DevDashboardAccess />);

    fireEvent.click(screen.getByRole("button", { name: "Open local development workspace" }));

    expect(await screen.findByRole("alert")).toHaveTextContent(
      "Local development access could not be started.",
    );
    expect(pushMock).not.toHaveBeenCalled();
  });
});
