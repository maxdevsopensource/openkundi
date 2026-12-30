export type ApiEnvelope<T> = {
  data: T;
};

export class ApiError extends Error {
  constructor(
    message: string,
    readonly status: number,
  ) {
    super(message);
    this.name = "ApiError";
  }
}

const apiBaseUrl = (process.env.NEXT_PUBLIC_API_BASE_URL ?? "/api/v1").replace(/\/+$/, "");

function csrfToken(): string | undefined {
  if (typeof document === "undefined") return undefined;
  const csrfCookie = document.cookie
    .split("; ")
    .find((cookie) => cookie.startsWith("openkundi_csrf="));
  return csrfCookie ? decodeURIComponent(csrfCookie.slice("openkundi_csrf=".length)) : undefined;
}

export async function apiRequest<T>(
  path: string,
  options: RequestInit = {},
): Promise<T> {
  const headers = new Headers(options.headers);
  if (options.body && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }
  const token = csrfToken();
  if (token && !headers.has("X-CSRF-Token")) {
    headers.set("X-CSRF-Token", token);
  }

  let response: Response;
  try {
    response = await fetch(`${apiBaseUrl}${path}`, {
      ...options,
      headers,
      credentials: "include",
      cache: "no-store",
    });
  } catch {
    throw new ApiError("The service could not be reached. Check the connection and try again.", 0);
  }

  let text: string;
  try {
    text = await response.text();
  } catch {
    throw new ApiError(`The request failed (${response.status}).`, response.status);
  }
  if (!text) {
    if (!response.ok) {
      throw new ApiError(`The request failed (${response.status}).`, response.status);
    }
    return undefined as T;
  }

  let body: unknown;
  try {
    body = JSON.parse(text);
  } catch {
    if (!response.ok) {
      throw new ApiError(`The request failed (${response.status}).`, response.status);
    }
    throw new ApiError("The service returned an unreadable response.", response.status);
  }

  if (!response.ok) {
    const bodyRecord = typeof body === "object" && body !== null
      ? body as Record<string, unknown>
      : undefined;
    const error = typeof bodyRecord?.error === "object" && bodyRecord.error !== null
      ? bodyRecord.error as Record<string, unknown>
      : undefined;
    const detail = bodyRecord?.detail ?? error?.message;
    const message = typeof detail === "string"
      ? detail
      : typeof bodyRecord?.message === "string"
        ? bodyRecord.message
        : `The request failed (${response.status}).`;
    throw new ApiError(message, response.status);
  }

  return body as T;
}

export function apiData<T>(path: string, options?: RequestInit): Promise<ApiEnvelope<T>> {
  return apiRequest<ApiEnvelope<T>>(path, options);
}

export function createIdempotencyKey(): string {
  if (typeof crypto !== "undefined" && "randomUUID" in crypto) {
    return crypto.randomUUID();
  }
  return `${Date.now()}-${Math.random().toString(36).slice(2)}`;
}
