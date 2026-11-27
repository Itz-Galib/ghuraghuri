export interface ApiErrorPayload {
  error: {
    code: string;
    message: string;
    details?: unknown;
  };
}

export class ApiError extends Error {
  public code: string;
  public details?: unknown;
  public status: number;

  constructor(status: number, code: string, message: string, details?: unknown) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.code = code;
    this.details = details;
  }
}

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000";

let accessToken: string | null = null;

export const setAccessToken = (token: string | null) => {
  accessToken = token;
};

export const getAccessToken = () => accessToken;

export async function apiClient<T>(
  endpoint: string,
  options: RequestInit = {}
): Promise<T> {
  const url = `${API_BASE_URL}${endpoint}`;
  const headers = new Headers(options.headers || {});

  if (!headers.has("Content-Type") && !(options.body instanceof FormData)) {
    headers.set("Content-Type", "application/json");
  }

  if (accessToken && !headers.has("Authorization")) {
    headers.set("Authorization", `Bearer ${accessToken}`);
  }

  const response = await fetch(url, {
    ...options,
    headers,
    credentials: "include", // for httpOnly refresh cookies
  });

  if (!response.ok) {
    let errorData: ApiErrorPayload | null = null;
    try {
      errorData = await response.json();
    } catch {
      // not JSON
    }

    const code = errorData?.error?.code || "API_ERROR";
    const message = errorData?.error?.message || `HTTP ${response.status}: ${response.statusText}`;
    const details = errorData?.error?.details;

    throw new ApiError(response.status, code, message, details);
  }

  if (response.status === 204) {
    return {} as T;
  }

  return response.json();
}
