import { cleanup, render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";

import { OrganizationWorkspace } from "@/components/organization-workspace";
import { AuthProvider } from "@/lib/auth-context";

const ownerSession = {
  user: {
    id: "user-1",
    email: "owner@example.com",
    display_name: "Owner User",
    status: "active",
    email_verified_at: null,
  },
  memberships: [
    {
      id: "membership-1",
      organization_id: "org-1",
      organization_name: "Acme HVAC",
      organization_slug: "acme-hvac",
      role: "owner",
      status: "active",
    },
    {
      id: "membership-2",
      organization_id: "org-2",
      organization_name: "Beta Plumbing",
      organization_slug: "beta-plumbing",
      role: "viewer",
      status: "active",
    },
  ],
};

vi.mock("@/lib/api", () => ({
  apiFetch: vi.fn(),
  ApiError: class ApiError extends Error {},
}));

vi.mock("next/navigation", () => ({
  useRouter: () => ({ push: vi.fn() }),
}));

describe("OrganizationWorkspace", () => {
  afterEach(() => {
    cleanup();
    vi.clearAllMocks();
  });

  it("renders authenticated session and membership table", async () => {
    const { apiFetch } = await import("@/lib/api");
    vi.mocked(apiFetch).mockImplementation(async (path: string) => {
      if (path === "/api/v1/auth/me") {
        return ownerSession;
      }
      if (path === "/api/v1/organizations/acme-hvac") {
        return { id: "org-1", name: "Acme HVAC", slug: "acme-hvac" };
      }
      if (path === "/api/v1/organizations/acme-hvac/memberships") {
        return [
          {
            id: "membership-1",
            user_id: "user-1",
            email: "owner@example.com",
            display_name: "Owner User",
            role: "owner",
            status: "active",
          },
        ];
      }
      throw new Error(`Unexpected path: ${path}`);
    });

    render(
      <AuthProvider>
        <OrganizationWorkspace slug="acme-hvac" />
      </AuthProvider>,
    );

    expect(await screen.findByText("Signed in as Owner User")).toBeInTheDocument();
    expect(screen.getByText("owner@example.com")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Log out" })).toBeInTheDocument();
  });

  it("shows invite controls for owners and hides them for viewers", async () => {
    const { apiFetch } = await import("@/lib/api");
    vi.mocked(apiFetch).mockImplementation(async (path: string) => {
      if (path === "/api/v1/auth/me") {
        return {
          ...ownerSession,
          memberships: [ownerSession.memberships[1]],
        };
      }
      if (path === "/api/v1/organizations/beta-plumbing") {
        return { id: "org-2", name: "Beta Plumbing", slug: "beta-plumbing" };
      }
      if (path === "/api/v1/organizations/beta-plumbing/memberships") {
        return [];
      }
      throw new Error(`Unexpected path: ${path}`);
    });

    render(
      <AuthProvider>
        <OrganizationWorkspace slug="beta-plumbing" />
      </AuthProvider>,
    );

    await screen.findByText("Signed in as Owner User");
    expect(screen.queryByText("Add existing user (MVP)")).not.toBeInTheDocument();
  });

  it("supports organization switching", async () => {
    const { apiFetch } = await import("@/lib/api");
    vi.mocked(apiFetch).mockImplementation(async (path: string) => {
      if (path === "/api/v1/auth/me") {
        return ownerSession;
      }
      if (path.endsWith("/memberships")) {
        return [];
      }
      if (path.startsWith("/api/v1/organizations/")) {
        const slug = path.split("/")[4];
        return slug === "acme-hvac"
          ? { id: "org-1", name: "Acme HVAC", slug: "acme-hvac" }
          : { id: "org-2", name: "Beta Plumbing", slug: "beta-plumbing" };
      }
      throw new Error(`Unexpected path: ${path}`);
    });

    render(
      <AuthProvider>
        <OrganizationWorkspace slug="acme-hvac" />
      </AuthProvider>,
    );

    const select = await screen.findByLabelText("Active organization");
    expect(screen.getByText("Add existing user (MVP)")).toBeInTheDocument();

    await userEvent.selectOptions(select, "beta-plumbing");

    await waitFor(() => {
      expect(
        screen.getByText("Your role (viewer) cannot manage memberships."),
      ).toBeInTheDocument();
    });
  });
});
