import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { DataTable } from "@/components/ui/data-table";

type Row = { id: string; label: string };

const columns = [
  { key: "label", heading: "Name", render: (row: Row) => row.label },
];

describe("data table", () => {
  it("renders accessible tabular data", () => {
    render(
      <DataTable
        columns={columns}
        emptyDescription="No rows"
        emptyTitle="Empty"
        label="Workspace list"
        rowKey={(row) => row.id}
        rows={[{ id: "one", label: "North group" }]}
      />,
    );

    expect(screen.getByRole("table", { name: "Workspace list" })).toBeInTheDocument();
    expect(screen.getByRole("columnheader", { name: "Name" })).toBeInTheDocument();
    expect(screen.getByRole("cell", { name: "North group" })).toBeInTheDocument();
  });

  it("uses a clear empty status rather than rendering an empty table", () => {
    render(
      <DataTable
        columns={columns}
        emptyDescription="Nothing has been connected."
        emptyTitle="No data available"
        label="Workspace list"
        rowKey={(row) => row.id}
        rows={[]}
      />,
    );

    const emptyState = screen.getByRole("status");
    expect(emptyState).toHaveTextContent("No data available");
    expect(emptyState).toHaveTextContent("Nothing has been connected.");
    expect(screen.queryByRole("table")).not.toBeInTheDocument();
  });
});
