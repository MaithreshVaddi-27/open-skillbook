# Semantic Locators, Web-First Waits & Hydration Safety

## 1. Locator Hierarchy (Bonus: Catches Accessibility Bugs Automatically)

Every E2E selector must resist harmless layout/Tailwind/CSS-module changes and enforce real user visibility:

1. **Tier 1 — Accessible Role + Name (`getByRole`):** `page.getByRole('button', { name: 'Create API key' })` verifies both that the element looks/acts like a button and has an accessible label for screen readers.
2. **Tier 2 — Form Labels & Placeholder (`getByLabel` / `getByPlaceholder`):** Verifies `<label for=...>` wiring rather than placeholder-only inputs.
3. **Tier 3 — Semantic Text (`getByText`):** Best for headings, alerts, toast confirmations, and status badges (`expect(page.getByText('Saved')).toBeVisible()`).
4. **Tier 4 — Explicit Test ID (`getByTestId`):** Use when role/text is genuinely ambiguous or repeated across dynamic rows (e.g., `data-testid="invoice-row-inv_123"`). Never reuse visual CSS classes like `.card-header` or DOM structure like `div > ul > li:nth-child(2)`.

---

## 2. Deterministic Wait Rules (Never Guess Milliseconds)

| Never Write | Why It Flakes | Write Instead |
| :--- | :--- | :--- |
| `await page.waitForTimeout(1000)` / `cy.wait(1000)` | Too short on slow CI runners, wastes time when fast | `await expect(locator).toBeVisible()` / `toHaveText(...)` |
| `await page.waitForLoadState('networkidle')` | Broken by background polling, WebSockets, SSE, third-party beacons | Wait for the concrete API response (`Promise.all([page.waitForResponse(...), btn.click()])`) + target UI state |
| `expect(await loc.isVisible()).toBe(true)` | Snapshot read **does not auto-retry** while hydration finishes | `await expect(loc).toBeVisible()` (auto-retries cleanly!) |
| `await page.goto('/app'); await btn.click()` during SSR hydration | Click fires before client JS attaches event listeners | Assert an interactive/hydrated indicator or wait on web-first `toBeEnabled()` + verified action effect |

---

## 3. Verifying Persistence (Not Just Optimistic UI)

An optimistic React mutation can render `"Saved"` locally while the `POST` failed with `500` in the background. After critical mutations (create, edit, delete, permission change):
1. Wait for the mutating network response status (`response.ok()`), **and**
2. Assert the updated state survives a full `await page.reload()` on the critical journey tests.
