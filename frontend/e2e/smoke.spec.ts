import { expect, test } from "@playwright/test";

test("public home page renders through the configured base URL", async ({ page }) => {
  await page.goto("/");
  await expect(page.locator("body")).toContainText("GhuraGhuri");
  await expect(page.getByRole("link", { name: /explore tours/i }).first()).toBeVisible();
});
