import { render, screen, waitFor } from "@testing-library/react";
import { describe, it, expect, vi } from "vitest";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { App } from "./App";

vi.mock("@/api/client", () => ({
  apiClient: vi.fn().mockImplementation((url: string) => {
    if (url === "/api/v1/auth/refresh") {
      return Promise.reject(new Error("No refresh token"));
    }
    return Promise.resolve({});
  }),
  setAccessToken: vi.fn(),
  getAccessToken: vi.fn().mockReturnValue(null),
}));

describe("App Router Integration", () => {
  it("renders the public home page with GhuraGhuri branding", async () => {
    const queryClient = new QueryClient();
    render(
      <QueryClientProvider client={queryClient}>
        <App />
      </QueryClientProvider>
    );

    await waitFor(() => {
      expect(screen.getAllByText("GhuraGhuri")[0]).toBeInTheDocument();
      expect(screen.getAllByText("Explore Tours")[0]).toBeInTheDocument();
    });
  });
});
