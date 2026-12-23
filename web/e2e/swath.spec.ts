import { expect, test } from "@playwright/test";

test.describe("Swath E2E", () => {
  test("home loads, searches offline municipalities, and toggles theme", async ({
    page,
  }) => {
    const errors: string[] = [];
    page.on("pageerror", (err) => errors.push(err.message));

    await page.goto("/");
    await expect(page.getByTestId("tab-form")).toBeVisible();

    const searchInput = page.getByTestId("municipality-search-input");
    await searchInput.fill("Lucas do Rio Verde");

    const results = page.getByTestId("municipality-results");
    await expect(results).toBeVisible();
    await expect(results).toContainText("Lucas do Rio Verde");
    await results.locator("button").first().click();

    await expect(page.getByTestId("input-lat")).toHaveValue(/-13\./);

    // Toggle dark mode and verify persistence across reload
    await page.getByTestId("theme-toggle").click();
    await expect(page.locator("html")).toHaveClass(/dark/);
    await page.reload();
    await expect(page.locator("html")).toHaveClass(/dark/);

    expect(errors).toEqual([]);
  });

  test("1-click demo loads polygon from /api/talhao and streams report", async ({
    page,
  }) => {
    const errors: string[] = [];
    page.on("pageerror", (err) => errors.push(err.message));

    await page.goto("/");
    await page.getByTestId("load-demo-btn").click();
    await expect(page.getByTestId("boundary-summary")).toBeVisible();
    await expect(page.getByTestId("select-verao")).toHaveValue("soja");

    await page.getByTestId("submit-form-btn").click();
    await expect(page.getByTestId("report-view")).toBeVisible({ timeout: 20000 });
    await expect(page.getByText("Erro ao renderizar o painel")).toHaveCount(0);
    await expect(page.getByTestId("rotation-card-current")).toBeVisible();
    expect(await page.getByTestId("rotation-card-alt").count()).toBeGreaterThan(0);

    const reportText = await page.getByTestId("report-view").innerText();
    expect(reportText).toContain("1.915 mm");
    expect(reportText).toContain("91 mm");
    expect(reportText).toContain("-5,3 mm/ano");
    expect(reportText).toContain("12,1 ha");

    await page.getByTestId("view-markdown-btn").click();
    await expect(page.getByTestId("markdown-report-container")).toContainText(
      "Lucas do Rio Verde"
    );

    // Leaflet-Geoman toolbar buttons must carry accessible labels
    const geomanCount = await page.locator(".leaflet-buttons-control-button").count();
    expect(geomanCount).toBeGreaterThan(0);
    const firstAria = await page
      .locator(".leaflet-buttons-control-button")
      .first()
      .getAttribute("aria-label");
    expect(firstAria).toBeTruthy();

    // Conversa tab offers BYOK setup and unlocks chat after test succeeds
    await page.route("**/api/conversa/testar", async (route) => {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify({
          ok: true,
          provider: "openai",
          model: "gpt-4o-mini",
          latency_ms: 85,
        }),
      });
    });
    await page.getByTestId("tab-chat").click();
    await expect(page.getByTestId("byok-setup")).toBeVisible();
    await page.getByTestId("byok-provider").selectOption("openai");
    await page.getByTestId("byok-api-key").fill("sk-e2e-test");
    await page.getByTestId("byok-test-btn").click();
    await expect(page.getByTestId("chat-panel")).toBeVisible();
    await expect(page.getByTestId("chat-input")).toBeVisible();

    expect(errors).toEqual([]);
  });

  test("references, about and contributing routes render cleanly", async ({
    page,
  }) => {
    await page.goto("/references");
    await expect(page.locator("h1")).toContainText("Referências");
    await expect(page.getByTestId("reference-crop-card").first()).toBeVisible();
    const allCards = await page.getByTestId("reference-crop-card").count();
    expect(allCards).toBeGreaterThan(5);

    await page.getByTestId("references-search").fill("Soja");
    await expect(page.getByTestId("reference-crop-card")).toHaveCount(1);

    await page.goto("/about");
    await expect(page.locator("h1")).toContainText("Swath");

    await page.goto("/contributing");
    await expect(page.locator("h1")).toContainText("Como contribuir");
  });
});
