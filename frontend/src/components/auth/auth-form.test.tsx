import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { AuthForm } from "@/components/auth/auth-form";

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

describe("authentication form", () => {
  beforeEach(() => {
    apiRequestMock.mockReset();
    pushMock.mockReset();
    refreshMock.mockReset();
  });

  it("creates a cookie-backed session through the login API and navigates to organizations", async () => {
    apiRequestMock.mockResolvedValue({ data: { authenticated: true } });
    render(<AuthForm mode="login" />);

    fireEvent.change(screen.getByLabelText(/^Email address/), {
      target: { value: "person@example.com" },
    });
    fireEvent.change(screen.getByLabelText(/^Password/), {
      target: { value: "test-password" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Sign in" }));

    await waitFor(() => expect(apiRequestMock).toHaveBeenCalledWith(
      "/auth/login",
      expect.objectContaining({
        method: "POST",
        body: JSON.stringify({ email: "person@example.com", password: "test-password" }),
      }),
    ));
    await waitFor(() => expect(pushMock).toHaveBeenCalledWith("/organizations"));
    expect(refreshMock).toHaveBeenCalled();
    expect(screen.queryByText(/Do not enter real credentials/)).not.toBeInTheDocument();
  });

  it("does not submit invalid password-recovery input", () => {
    render(<AuthForm mode="recovery" />);

    fireEvent.change(screen.getByLabelText(/^Email address/), {
      target: { value: "not-an-email" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Request reset link" }));

    expect(apiRequestMock).not.toHaveBeenCalled();
  });

  it("uses the account-safe password recovery endpoint", async () => {
    apiRequestMock.mockResolvedValue({
      data: { message: "If the account exists, password recovery instructions have been accepted." },
    });
    render(<AuthForm mode="recovery" />);
    fireEvent.change(screen.getByLabelText(/^Email address/), {
      target: { value: "person@example.com" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Request reset link" }));

    expect(await screen.findByText(/If the account exists/)).toBeInTheDocument();
    expect(apiRequestMock).toHaveBeenCalledWith(
      "/auth/password-recovery",
      expect.objectContaining({ method: "POST" }),
    );
  });

  it("keeps account creation explicitly unavailable rather than claiming success", () => {
    render(<AuthForm mode="register" />);
    fireEvent.change(screen.getByLabelText(/^Full name/), {
      target: { value: "Preview User" },
    });
    fireEvent.change(screen.getByLabelText(/^Email address/), {
      target: { value: "preview@example.com" },
    });
    fireEvent.change(screen.getByLabelText(/^Password/), {
      target: { value: "test-password" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Create account" }));

    expect(screen.getByRole("status")).toHaveTextContent(
      "Account creation is not available in this frontend yet. No account was created.",
    );
    expect(apiRequestMock).not.toHaveBeenCalled();
  });
});
