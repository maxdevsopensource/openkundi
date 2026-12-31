import { fireEvent, render, screen } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { AppShell } from "@/components/layout/app-shell";

vi.mock("next/navigation", () => ({
  usePathname: () => "/",
  useRouter: () => ({ push: vi.fn(), refresh: vi.fn() }),
}));

describe("application shell", () => {
  beforeEach(() => {
    document.documentElement.dataset.theme = "light";
    window.localStorage.removeItem("openkundi.theme");
  });

  it("exposes platform and organization navigation separately", () => {
    render(
      <AppShell>
        <h1>Test content</h1>
      </AppShell>,
    );

    expect(screen.getByRole("navigation", { name: "Primary navigation" })).toBeInTheDocument();
    expect(
      screen.getByRole("link", { name: "OpenKundi home" }).querySelector("img"),
    ).toHaveAttribute("src", expect.stringContaining("android-chrome-192x192.png"));
    expect(
      screen.getByRole("img", {
        name: "OpenKundi — Empowering Communities Through Technology",
      }),
    ).toHaveAttribute("src", expect.stringContaining("logob.png"));
    expect(screen.getByText("Platform")).toBeInTheDocument();
    expect(screen.getAllByText("Workspace")).toHaveLength(2);
    expect(screen.getByRole("link", { name: /Organizations/ })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /Settings/ })).toBeInTheDocument();
    expect(screen.queryByRole("link", { name: /Workspace settings/ })).not.toBeInTheDocument();
    expect(
      screen.getByLabelText("Open account menu").closest("details")?.querySelectorAll(".avatar svg"),
    ).toHaveLength(2);
    expect(screen.getByRole("main")).toContainElement(screen.getByRole("heading", { name: "Test content" }));
  });

  it("supports the mobile navigation toggle and the light/dark theme control", () => {
    render(<AppShell><p>Content</p></AppShell>);

    const navigation = screen.getByRole("navigation", { name: "Primary navigation" });
    const menuButton = screen.getByRole("button", { name: "Open navigation" });
    expect(navigation).not.toHaveClass("sidebar--open");

    fireEvent.click(menuButton);
    expect(navigation).toHaveClass("sidebar--open");
    expect(
      screen.getByRole("button", { name: "Close navigation", expanded: true }),
    ).toBeInTheDocument();
    fireEvent.keyDown(navigation, { key: "Escape" });
    expect(navigation).not.toHaveClass("sidebar--open");
    expect(screen.getByRole("button", { name: "Open navigation" })).toHaveFocus();

    fireEvent.click(screen.getByRole("button", { name: "Switch to dark theme" }));
    expect(document.documentElement).toHaveAttribute("data-theme", "dark");
    expect(window.localStorage.getItem("openkundi.theme")).toBe("dark");
    fireEvent.click(screen.getByRole("button", { name: "Switch to light theme" }));
    expect(document.documentElement).toHaveAttribute("data-theme", "light");
  });

  it("closes account menus on outside interaction and Escape", () => {
    render(<AppShell><p>Content</p></AppShell>);

    const trigger = screen.getByLabelText("Open account menu");
    const popover = trigger.closest("details");
    if (!popover) throw new Error("Account menu popover was not rendered.");

    fireEvent.click(trigger);
    expect(popover).toHaveAttribute("open");
    fireEvent.pointerDown(screen.getByRole("main"));
    expect(popover).not.toHaveAttribute("open");

    fireEvent.click(trigger);
    const signInLink = screen.getByRole("link", { name: "Sign in" });
    signInLink.focus();
    fireEvent.keyDown(signInLink, { key: "Escape" });
    expect(popover).not.toHaveAttribute("open");
    expect(trigger).toHaveFocus();
  });

  it("closes account menus when keyboard focus moves outside", () => {
    render(<AppShell><p>Content</p></AppShell>);

    const trigger = screen.getByLabelText("Open account menu");
    const popover = trigger.closest("details");
    if (!popover) throw new Error("Account menu popover was not rendered.");

    fireEvent.click(trigger);
    fireEvent.focusIn(screen.getByRole("button", { name: "Switch to dark theme" }));
    expect(popover).not.toHaveAttribute("open");
  });
});
