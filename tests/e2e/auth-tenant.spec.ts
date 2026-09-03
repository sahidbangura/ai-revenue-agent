import { test, expect } from "@playwright/test";

const ownerPassword = "SecurePass123!";
const memberPassword = "SecurePass456!";

test.describe("auth and tenant foundation", () => {
  test("register, access organization, enforce role restrictions, logout", async ({
    page,
    request,
  }) => {
    const ownerEmail = `owner-${Date.now()}@example.com`;
    const memberEmail = `member-${Date.now()}@example.com`;

    await page.goto("/register");
    await page.getByLabel("Your name").fill("Owner User");
    await page.getByLabel("Business name").fill("Playwright HVAC");
    await page.getByLabel("Email").fill(ownerEmail);
    await page.getByLabel("Password").fill(ownerPassword);
    await page.getByRole("button", { name: "Create account" }).click();

    await expect(page).toHaveURL(/\/organizations\/playwright-hvac$/);
    await expect(page.getByText("Signed in as Owner User")).toBeVisible();
    await expect(page.getByText("Add existing user (MVP)")).toBeVisible();

    await request.post("http://localhost:8000/api/v1/auth/register", {
      data: {
        email: memberEmail,
        password: memberPassword,
        display_name: "Member User",
        organization_name: "Member Org",
      },
    });

    const inviteStatus = await page.evaluate(
      async ({ email, slug }) => {
        const match = document.cookie.match(/(?:^|; )rap_csrf=([^;]+)/);
        const csrf = match ? decodeURIComponent(match[1]) : "";
        const response = await fetch(`/api/v1/organizations/${slug}/memberships`, {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            "X-CSRF-Token": csrf,
          },
          credentials: "include",
          body: JSON.stringify({ email, role: "viewer" }),
        });
        return response.status;
      },
      { email: memberEmail, slug: "playwright-hvac" },
    );
    expect(inviteStatus).toBe(201);

    await page.getByRole("button", { name: "Log out" }).click();
    await page.goto("/login");
    await page.getByLabel("Email").fill(memberEmail);
    await page.getByLabel("Password").fill(memberPassword);
    await page.getByRole("button", { name: "Sign in" }).click();

    await page.goto("/organizations/playwright-hvac");
    await expect(page.getByText("Signed in as Member User")).toBeVisible();
    await expect(page.getByText("Add existing user (MVP)")).not.toBeVisible();
    await expect(
      page.getByText("Your role (viewer) cannot manage memberships."),
    ).toBeVisible();

    await page.getByRole("button", { name: "Log out" }).click();
    await page.goto("/login");
    await expect(page.getByRole("button", { name: "Sign in" })).toBeVisible();
  });
});
