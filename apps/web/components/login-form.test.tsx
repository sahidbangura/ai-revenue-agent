import { cleanup, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";

import { LoginForm } from "@/components/login-form";
import { AuthProvider } from "@/lib/auth-context";

vi.mock("@/lib/api", () => ({
  apiFetch: vi.fn(),
  ApiError: class ApiError extends Error {
    status: number;
    body: { error: { message: string } };

    constructor(status: number, body: { error: { message: string } }) {
      super(body.error.message);
      this.status = status;
      this.body = body;
    }
  },
}));

vi.mock("next/navigation", () => ({
  useRouter: () => ({ push: vi.fn() }),
}));

function renderLoginForm() {
  return render(
    <AuthProvider>
      <LoginForm />
    </AuthProvider>,
  );
}

describe("LoginForm", () => {
  afterEach(() => {
    cleanup();
    vi.clearAllMocks();
  });

  it("validates required fields", () => {
    renderLoginForm();
    expect(screen.getByLabelText("Email")).toBeRequired();
    expect(screen.getByLabelText("Password")).toHaveAttribute("minLength", "12");
  });

  it("shows API error message", async () => {
    const user = userEvent.setup();
    const { apiFetch, ApiError } = await import("@/lib/api");
    vi.mocked(apiFetch).mockImplementation(async (path: string) => {
      if (path === "/api/v1/auth/me") {
        throw new ApiError(401, {
          error: {
            code: "unauthenticated",
            message: "Not authenticated.",
            details: {},
            correlation_id: "test",
          },
        });
      }
      throw new ApiError(401, {
        error: {
          code: "invalid_credentials",
          message: "Invalid email or password.",
          details: {},
          correlation_id: "test",
        },
      });
    });

    renderLoginForm();

    await user.type(screen.getByLabelText("Email"), "owner@example.com");
    await user.type(screen.getByLabelText("Password"), "SecurePass123!");
    await user.click(screen.getByRole("button", { name: "Sign in" }));

    expect(await screen.findByText("Invalid email or password.")).toBeInTheDocument();
  });
});
