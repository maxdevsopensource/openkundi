import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { Dashboard } from "@/components/dashboard/dashboard";

describe("dashboard foundation", () => {
  it("uses explicit empty states instead of invented organization data", () => {
    render(<Dashboard />);

    expect(screen.getByRole("heading", { name: "Dashboard" })).toBeInTheDocument();
    expect(screen.getByText(/no organization data is being shown/i)).toBeInTheDocument();
    expect(screen.getAllByText("—")).toHaveLength(4);
    expect(screen.getByRole("heading", { name: "No activity to display" })).toBeInTheDocument();
    expect(screen.getByRole("heading", { name: "Actions unavailable" })).toBeInTheDocument();
  });
});
