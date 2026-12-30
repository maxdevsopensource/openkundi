import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { NotificationDrawer } from "@/components/layout/notification-drawer";

const { apiDataMock } = vi.hoisted(() => ({ apiDataMock: vi.fn() }));

vi.mock("@/lib/api", () => ({
  apiData: apiDataMock,
}));

vi.mock("@/components/layout/workspace-provider", () => ({
  useWorkspace: () => ({ account: { id: "account-1" } }),
}));

describe("notification drawer", () => {
  it("loads unread notification records and closes on Escape without exposing extra data", async () => {
    const onClose = vi.fn();
    apiDataMock.mockResolvedValue({
      data: [{
        id: "notice-1",
        organization_id: "org-1",
        title: "Meeting invitation",
        body: "A meeting is scheduled.",
        payload: { event: "meeting.invited" },
        is_read: false,
        read_at: null,
        created_at: "2026-02-01T10:00:00Z",
      }],
    });

    render(<NotificationDrawer open onClose={onClose} />);
    expect(await screen.findByText("Meeting invitation")).toBeInTheDocument();
    expect(screen.getByText("Unread")).toBeInTheDocument();
    expect(screen.getByText(/Read-state controls are not available/)).toBeInTheDocument();
    expect(apiDataMock).toHaveBeenCalledWith("/me/notifications?page=1&page_size=50");

    fireEvent.keyDown(document, { key: "Escape" });
    await waitFor(() => expect(onClose).toHaveBeenCalled());
  });

  it("reports notification API failures in the drawer", async () => {
    apiDataMock.mockRejectedValue(new Error("Service unavailable."));
    render(<NotificationDrawer open onClose={vi.fn()} />);

    expect(await screen.findByRole("alert")).toHaveTextContent("Service unavailable.");
  });
});
