import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { ApiError } from "@/lib/api";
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

  it("creates only a pending account and does not claim verification or policy consent", async () => {
    apiRequestMock.mockResolvedValue({
      data: {
        id: "account-1",
        email: "person@example.com",
        full_name: "Example Person",
        status: "pending_verification",
      },
    });
    render(<AuthForm mode="register" />);
    expect(screen.getByRole("note")).toHaveTextContent(
      /email verification and recorded acceptance.*are not implemented/i,
    );

    fireEvent.change(screen.getByLabelText(/^Full name/), {
      target: { value: "Example Person" },
    });
    fireEvent.change(screen.getByLabelText(/^Email address/), {
      target: { value: "person@example.com" },
    });
    fireEvent.change(screen.getByLabelText(/^Password/), {
      target: { value: "a-secure-test-password" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Create account" }));

    await waitFor(() => expect(apiRequestMock).toHaveBeenCalledWith(
      "/auth/register",
      expect.objectContaining({
        method: "POST",
        body: JSON.stringify({
          email: "person@example.com",
          password: "a-secure-test-password",
          full_name: "Example Person",
        }),
      }),
    ));
    expect(apiRequestMock).toHaveBeenCalledTimes(1);
    expect(await screen.findByRole("status")).toHaveTextContent(
      /created and is pending verification.*policy acceptance was not recorded.*cannot sign in or access a workspace/i,
    );
    expect(pushMock).not.toHaveBeenCalled();
    expect(screen.queryByRole("checkbox")).not.toBeInTheDocument();
  });

  it("does not submit invalid registration input", () => {
    render(<AuthForm mode="register" />);
    fireEvent.change(screen.getByLabelText(/^Full name/), {
      target: { value: "Example Person" },
    });
    fireEvent.change(screen.getByLabelText(/^Email address/), {
      target: { value: "not-an-email" },
    });
    fireEvent.change(screen.getByLabelText(/^Password/), {
      target: { value: "a-secure-test-password" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Create account" }));

    expect(apiRequestMock).not.toHaveBeenCalled();
  });

  it("shows registration API errors without navigating or claiming success", async () => {
    apiRequestMock.mockRejectedValue(new ApiError("An account with this email already exists.", 409));
    render(<AuthForm mode="register" />);
    fireEvent.change(screen.getByLabelText(/^Full name/), {
      target: { value: "Example Person" },
    });
    fireEvent.change(screen.getByLabelText(/^Email address/), {
      target: { value: "person@example.com" },
    });
    fireEvent.change(screen.getByLabelText(/^Password/), {
      target: { value: "a-secure-test-password" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Create account" }));

    expect(await screen.findByRole("alert")).toHaveTextContent(
      "An account with this email already exists.",
    );
    expect(pushMock).not.toHaveBeenCalled();
  });

  it("shows a loading state while registration is pending", async () => {
    let finishRegistration: ((value: unknown) => void) | undefined;
    apiRequestMock.mockReturnValue(new Promise((resolve) => {
      finishRegistration = resolve;
    }));
    render(<AuthForm mode="register" />);
    fireEvent.change(screen.getByLabelText(/^Full name/), {
      target: { value: "Example Person" },
    });
    fireEvent.change(screen.getByLabelText(/^Email address/), {
      target: { value: "person@example.com" },
    });
    fireEvent.change(screen.getByLabelText(/^Password/), {
      target: { value: "a-secure-test-password" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Create account" }));

    const loadingButton = await screen.findByRole("button", { name: "Creating account…" });
    expect(loadingButton).toBeDisabled();
    finishRegistration?.({
      data: {
        id: "account-1",
        email: "person@example.com",
        full_name: "Example Person",
        status: "pending_verification",
      },
    });
    expect(await screen.findByRole("status")).toHaveTextContent(/pending verification/i);
  });

  it("does not treat an unexpected registration status as successful", async () => {
    apiRequestMock.mockResolvedValue({
      data: {
        id: "account-1",
        email: "person@example.com",
        full_name: "Example Person",
        status: "active",
      },
    });
    render(<AuthForm mode="register" />);
    fireEvent.change(screen.getByLabelText(/^Full name/), {
      target: { value: "Example Person" },
    });
    fireEvent.change(screen.getByLabelText(/^Email address/), {
      target: { value: "person@example.com" },
    });
    fireEvent.change(screen.getByLabelText(/^Password/), {
      target: { value: "a-secure-test-password" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Create account" }));

    expect(await screen.findByRole("alert")).toHaveTextContent(/unexpected account status/i);
    expect(screen.queryByText(/your account was created/i)).not.toBeInTheDocument();
    expect(pushMock).not.toHaveBeenCalled();
  });
});
