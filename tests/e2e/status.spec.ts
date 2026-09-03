import { test, expect } from "@playwright/test";

test("status page renders", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByRole("heading", { name: "System Status" })).toBeVisible();
  await expect(page.getByText("Online")).toBeVisible();
});
