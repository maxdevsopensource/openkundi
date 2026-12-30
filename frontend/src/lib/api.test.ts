import { afterEach, describe, expect, it, vi } from "vitest";
import { ApiError, apiRequest } from "@/lib/api";

describe("API client", () => {
  afterEach(() => {
    vi.unstubAllGlobals();
    document.cookie = "openkundi_csrf=; Max-Age=0; path=/";
  });

  it("sends cookies and the readable CSRF cookie on state-changing requests", async () => {
    document.cookie = "openkundi_csrf=csrf-value; path=/";
    const fetchMock = vi.fn().mockResolvedValue(
      new Response(JSON.stringify({ data: { id: "created" } }), { status: 201 }),
    );
    vi.stubGlobal("fetch", fetchMock);

    await expect(apiRequest("/organizations/example", {
      method: "POST",
      body: JSON.stringify({ name: "Example" }),
    })).resolves.toEqual({ data: { id: "created" } });

    const [url, options] = fetchMock.mock.calls[0] as [string, RequestInit];
    const headers = new Headers(options.headers);
    expect(url).toBe("/api/v1/organizations/example");
    expect(options.credentials).toBe("include");
    expect(headers.get("Content-Type")).toBe("application/json");
    expect(headers.get("X-CSRF-Token")).toBe("csrf-value");
  });

  it("surfaces API errors without disguising them as successful data", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(
      new Response(JSON.stringify({ error: { message: "Permission denied." } }), { status: 403 }),
    ));

    await expect(apiRequest("/organizations/example")).rejects.toMatchObject({
      name: "ApiError",
      message: "Permission denied.",
      status: 403,
    } satisfies Partial<ApiError>);
  });
});
