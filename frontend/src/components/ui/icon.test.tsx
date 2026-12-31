import { render } from "@testing-library/react";
import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";
import { Icon } from "@/components/ui/icon";

describe("Icon", () => {
  it("renders the same Settings SVG on the server and client", () => {
    const serverMarkup = renderToStaticMarkup(<Icon name="settings" />);
    const { container } = render(<Icon name="settings" />);

    expect(container.innerHTML).toBe(serverMarkup);
  });
});
