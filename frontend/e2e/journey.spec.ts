import { expect, test } from "@playwright/test";

test("comeback, log, and weekly reflection", async ({ page }) => {
  const shot = (name: string) => process.env.SCREENSHOTS
    ? page.screenshot({ path: `../docs/images/${name}.png` }) : Promise.resolve();

  await page.goto("/");
  await expect(page.getByText("One missed day is just one day.")).toBeVisible();
  await shot("today-comeback");

  await page.getByRole("button", { name: "Log Walk" }).click();
  const walk = page.getByRole("region", { name: "Walk" });
  await expect(walk.getByText("Partial")).toBeVisible();
  await expect(page.getByText("One missed day is just one day.")).toBeHidden();
  await page.getByRole("button", { name: "Log Walk" }).click();
  await expect(walk.getByText("Completed")).toBeVisible();

  await page.getByRole("button", { name: "Week", exact: true }).click();
  await page.getByRole("button", { name: "Previous week" }).click();
  await expect(page.getByText("4/5")).toBeVisible();
  await expect(page.getByText("80%")).toBeVisible();
  await page.getByRole("button", { name: "Write my reflection" }).click();
  await expect(page.getByText("came back on Thursday")).toBeVisible();
  await expect(page.getByText("Offline deterministic")).toBeVisible();
  await shot("week-reflection");

  await page.getByRole("button", { name: "Calendar" }).click();
  await page.getByText("Read as a list").click();
  await expect(page.getByText("Wednesday, December 9: missed")).toBeVisible();
  await page.getByRole("button", { name: "Dark mode" }).click();
  await shot("calendar-dark");
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(390);
});

// Runs after the journey above: it wipes the demo data.
test("delete everything, then onboard again", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("button", { name: "Settings" }).click();
  await page.getByLabel("Type DELETE to confirm").fill("DELETE");
  await page.getByRole("button", { name: "Delete everything" }).click();

  await page.getByLabel("Your first name").fill("Alex");
  await page.getByLabel("Time zone").fill("America/New_York");
  await page.getByRole("button", { name: "Continue" }).click();
  await page.getByRole("button", { name: "Add habit" }).click();
  await expect(page.getByRole("region", { name: "Walk" })).toBeVisible();
  await expect(page.getByText("Never miss two days")).toBeHidden();
});
