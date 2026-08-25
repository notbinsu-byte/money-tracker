// End-to-end tests for the Investments tab.
// Covers: page render, nav link, create (USD + PHP), type badges, currency
// formatting, portfolio summary, edit, dashboard tile, and delete.
const { test, expect } = require('@playwright/test');

// Force dark theme (Bolder Dark is the intended look) before any page script runs.
test.beforeEach(async ({ page }) => {
  await page.addInitScript(() => {
    try { localStorage.setItem('theme', 'dark'); } catch (e) {}
  });
});

// Helper: create an investment through the modal.
async function createInvestment(page, { name, type, value, currency, institution }) {
  await page.click('button:has-text("+ New Investment")');
  const modal = page.locator('#investment-modal');
  await expect(modal).toBeVisible();
  await page.fill('#investment-name', name);
  await page.selectOption('#investment-type', type);
  await page.fill('#investment-value', String(value));
  await page.selectOption('#investment-currency', currency);
  if (institution) await page.fill('#investment-institution', institution);
  await page.click('#investment-modal button[type="submit"]');
  await expect(modal).toBeHidden();
}

// Clean slate: delete every existing investment via the API before the suite.
test.beforeAll(async ({ request }) => {
  const resp = await request.get('/api/v1/investments');
  const items = await resp.json();
  for (const inv of items) {
    await request.delete(`/api/v1/investments/${inv.id}`);
  }
});

test('investments page renders with nav link', async ({ page }) => {
  await page.goto('/investments');
  await expect(page).toHaveTitle(/Investments/);
  await expect(page.locator('h2', { hasText: 'Investments' })).toBeVisible();
  // Active nav link present and marked active
  const navLink = page.locator('a.nav-link[href="/investments"]');
  await expect(navLink).toHaveClass(/active/);
  await expect(navLink).toContainText('Investments');
  // Empty state
  await expect(page.locator('#investments-list')).toContainText('No investments yet');
});

test('create USD and PHP investments, verify cards + summary', async ({ page }) => {
  await page.goto('/investments');

  await createInvestment(page, {
    name: 'Vanguard 500 Index', type: 'Mutual Funds', value: 12000.50,
    currency: 'USD', institution: 'Vanguard',
  });
  await createInvestment(page, {
    name: 'BPI Save Up', type: 'High Yield Savings', value: 250000,
    currency: 'PHP', institution: 'BPI',
  });

  const cards = page.locator('.investment-card');
  await expect(cards).toHaveCount(2);

  // USD card: name, type badge, currency-formatted value
  const usdCard = page.locator('.investment-card', { hasText: 'Vanguard 500 Index' });
  await expect(usdCard).toBeVisible();
  await expect(usdCard.locator('.type-badge')).toHaveText('Mutual Funds');
  await expect(usdCard.locator('.investment-value')).toContainText('$12,000.50');
  await expect(usdCard).toContainText('Vanguard');

  // PHP card: PHP currency formatting (₱ or PHP prefix depending on ICU)
  const phpCard = page.locator('.investment-card', { hasText: 'BPI Save Up' });
  await expect(phpCard).toBeVisible();
  await expect(phpCard.locator('.type-badge')).toHaveText('High Yield Savings');
  await expect(phpCard.locator('.investment-value')).toContainText('250,000');
  await expect(phpCard.locator('.investment-currency')).toHaveText('PHP');

  // Portfolio summary: separate USD and PHP totals
  const summary = page.locator('#portfolio-summary');
  await expect(summary).toContainText('USD portfolio');
  await expect(summary).toContainText('$12,000.50');
  await expect(summary).toContainText('PHP portfolio');
  await expect(summary).toContainText('250,000');

  await page.screenshot({ path: 'tests/screenshots/investments-page.png', fullPage: true });
});

test('filter by type', async ({ page }) => {
  await page.goto('/investments');
  await page.click('.filter-btn[data-type="Mutual Funds"]');
  await expect(page.locator('.investment-card')).toHaveCount(1);
  await expect(page.locator('.investment-card')).toContainText('Vanguard 500 Index');
  // Back to all
  await page.click('.filter-btn[data-type="all"]');
  await expect(page.locator('.investment-card')).toHaveCount(2);
});

test('edit an investment updates its value', async ({ page }) => {
  await page.goto('/investments');
  const usdCard = page.locator('.investment-card', { hasText: 'Vanguard 500 Index' });
  await usdCard.locator('button:has-text("Edit")').click();
  const modal = page.locator('#investment-modal');
  await expect(modal).toBeVisible();
  await expect(page.locator('#investment-modal-title')).toHaveText('Edit Investment');
  await page.fill('#investment-value', '15000');
  await page.click('#investment-modal button[type="submit"]');
  await expect(modal).toBeHidden();
  await expect(usdCard.locator('.investment-value')).toContainText('$15,000.00');
});

test('dashboard shows Total Investments tile with both currencies', async ({ page }) => {
  await page.goto('/');
  const tile = page.locator('#investments-summary');
  await expect(tile).toContainText('Total Investments');
  await expect(tile).toContainText('USD');
  await expect(tile).toContainText('PHP');
  await expect(tile).toContainText('$15,000.00');
  await page.screenshot({ path: 'tests/screenshots/dashboard-tile.png', fullPage: true });
});

test('delete an investment removes its card', async ({ page }) => {
  await page.goto('/investments');
  await expect(page.locator('.investment-card')).toHaveCount(2);
  // Auto-accept the confirm() dialog
  page.on('dialog', d => d.accept());
  const phpCard = page.locator('.investment-card', { hasText: 'BPI Save Up' });
  await phpCard.locator('button:has-text("Del")').click();
  await expect(page.locator('.investment-card')).toHaveCount(1);
  await expect(page.locator('.investment-card', { hasText: 'BPI Save Up' })).toHaveCount(0);
});

// API-level coverage for behavior not exercised through the UI above.
test.describe('investments API', () => {
  let createdId;

  test.afterEach(async ({ request }) => {
    if (createdId) {
      await request.delete(`/api/v1/investments/${createdId}`);
      createdId = undefined;
    }
  });

  test('rejects an invalid investment_type with 400', async ({ request }) => {
    const resp = await request.post('/api/v1/investments', {
      data: { name: 'Bad Type', investment_type: 'NotARealType', current_value: 10 },
    });
    expect(resp.status()).toBe(400);
    const body = await resp.json();
    expect(body.detail).toContain('Invalid investment type');
  });

  test('omitting currency falls back to the base currency', async ({ request }) => {
    const resp = await request.post('/api/v1/investments', {
      data: { name: 'No Currency Given', investment_type: 'Other', current_value: 10 },
    });
    expect(resp.status()).toBe(201);
    const body = await resp.json();
    createdId = body.id;
    expect(body.currency).toBe('PHP');
  });

  test('filters the list by currency', async ({ request }) => {
    const created = await request.post('/api/v1/investments', {
      data: { name: 'USD Filter Test', investment_type: 'Stocks', current_value: 500, currency: 'USD' },
    });
    createdId = (await created.json()).id;

    const usdOnly = await request.get('/api/v1/investments', { params: { currency: 'USD' } });
    expect(usdOnly.status()).toBe(200);
    const usdItems = await usdOnly.json();
    expect(usdItems.every(i => i.currency === 'USD')).toBe(true);
    expect(usdItems.some(i => i.name === 'USD Filter Test')).toBe(true);

    const phpOnly = await request.get('/api/v1/investments', { params: { currency: 'PHP' } });
    const phpItems = await phpOnly.json();
    expect(phpItems.some(i => i.name === 'USD Filter Test')).toBe(false);
  });

  test('update on a missing investment returns 404', async ({ request }) => {
    const resp = await request.put('/api/v1/investments/999999', { data: { name: 'Ghost' } });
    expect(resp.status()).toBe(404);
  });

  test('delete on a missing investment returns 404', async ({ request }) => {
    const resp = await request.delete('/api/v1/investments/999999');
    expect(resp.status()).toBe(404);
  });
});
