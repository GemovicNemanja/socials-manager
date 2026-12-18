import { test as base } from "@playwright/test";
import { FAKE_NOW } from "./clock";

/** Every spec's page starts at the same pinned time as the test servers (see clock.ts); time then
 * moves on normally, so polling and animations behave as usual. */
export const test = base.extend<{ pinnedClock: void }>({
  pinnedClock: [
    async ({ page }, use) => {
      await page.clock.setSystemTime(new Date(FAKE_NOW));
      await use();
    },
    { auto: true },
  ],
});

export { expect, type APIRequestContext, type Page } from "@playwright/test";
