import { test, expect } from '@playwright/test';

test('truesight app shell and routing basic workflow', async ({ page }) => {
  await page.goto('/');
  await expect(page).toHaveTitle(/TruSight/i);
});
