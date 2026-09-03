import { cleanup, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";

import { RegisterForm } from "@/components/register-form";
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

describe("RegisterForm", () => {
  afterEach(() => {
    cleanup();
    vi.clearAllMocks();
  });

  it("validates required fields and password length", () => {
    render(
      <AuthProvider>
        <RegisterForm />
      </AuthProvider>,
    );

    expect(screen.getByLabelText("Your name")).toBeRequired();
    expect(screen.getByLabelText("Business name")).toBeRequired();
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
      throw new ApiError(409, {
        error: {
          code: "duplicate_email",
          message: "An account with this email already exists.",
          details: {},
          correlation_id: "test",
        },
      });
    });

    render(
      <AuthProvider>
        <RegisterForm />
      </AuthProvider>,
    );

    await user.type(screen.getByLabelText("Your name"), "Owner User");
    await user.type(screen.getByLabelText("Business name"), "Acme HVAC");
    await user.type(screen.getByLabelText("Email"), "owner@example.com");
    await user.type(screen.getByLabelText("Password"), "SecurePass123!");
    await user.click(screen.getByRole("button", { name: "Create account" }));

    expect(
      await screen.findByText("An account with this email already exists."),
    ).toBeInTheDocument();
  });
});
