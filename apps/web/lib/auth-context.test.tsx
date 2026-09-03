import { cleanup, render, screen, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

import { AuthProvider, useAuth } from "@/lib/auth-context";

vi.mock("@/lib/api", () => ({
  apiFetch: vi.fn(),
  ApiError: class ApiError extends Error {},
}));

function SessionProbe() {
  const { user, loading } = useAuth();
  if (loading) {
    return <p>Loading session...</p>;
  }
  return <p>{user ? `Signed in as ${user.user.display_name}` : "Signed out"}</p>;
}

describe("AuthProvider", () => {
  afterEach(() => {
    cleanup();
    vi.clearAllMocks();
  });

  it("loads authenticated session on mount", async () => {
    const { apiFetch } = await import("@/lib/api");
    vi.mocked(apiFetch).mockResolvedValueOnce({
      user: {
        id: "user-1",
        email: "owner@example.com",
        display_name: "Owner User",
        status: "active",
        email_verified_at: null,
      },
      memberships: [],
    });

    render(
      <AuthProvider>
        <SessionProbe />
      </AuthProvider>,
    );

    expect(screen.getByText("Loading session...")).toBeInTheDocument();
    await waitFor(() => {
      expect(screen.getByText("Signed in as Owner User")).toBeInTheDocument();
    });
  });

  it("renders signed out state when session is missing", async () => {
    const { apiFetch, ApiError } = await import("@/lib/api");
    vi.mocked(apiFetch).mockRejectedValueOnce(
      new ApiError(401, {
        error: {
          code: "unauthenticated",
          message: "Not authenticated.",
          details: {},
          correlation_id: "test",
        },
      }),
    );

    render(
      <AuthProvider>
        <SessionProbe />
      </AuthProvider>,
    );

    await waitFor(() => {
      expect(screen.getByText("Signed out")).toBeInTheDocument();
    });
  });
});
