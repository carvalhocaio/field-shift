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

  test("form validation shows alert when submitted without location", async ({
    page,
  }) => {
    const errors: string[] = [];
    page.on("pageerror", (err) => errors.push(err.message));

    await page.goto("/");
    await expect(page.getByTestId("submit-form-btn")).toBeVisible();
    await page.getByTestId("submit-form-btn").click();

    const alert = page.locator("[role='alert']");
    await expect(alert).toBeVisible();
    await expect(alert).toContainText(/local|coordenada|contorno|ponto/i);
    expect(errors).toEqual([]);
  });

  test("report persists across reload, expands/collapses reading mode, and returns to form", async ({
    page,
  }) => {
    const errors: string[] = [];
    page.on("pageerror", (err) => errors.push(err.message));

    await page.goto("/");
    await page.getByTestId("load-demo-btn").click();
    await expect(page.getByTestId("boundary-summary")).toBeVisible();
    await page.getByTestId("submit-form-btn").click();
    await expect(page.getByTestId("report-view")).toBeVisible({ timeout: 20000 });

    await page.reload();
    await expect(page.getByTestId("report-view")).toBeVisible();

    await page.getByRole("button", { name: "Expandir leitura" }).click();
    await expect(
      page.getByRole("button", { name: "Mostrar mapa" })
    ).toBeVisible();
    await expect(page.getByTestId("leaflet-map")).toBeHidden();

    await page.getByRole("button", { name: "Mostrar mapa" }).click();
    await expect(page.getByTestId("leaflet-map")).toBeVisible();

    await page.getByRole("button", { name: "Editar formulário" }).click();
    await expect(page.getByTestId("submit-form-btn")).toBeVisible();
    expect(errors).toEqual([]);
  });

  test("BYOK chat streams NDJSON steps and renders formatted markdown reply", async ({
    page,
  }) => {
    const errors: string[] = [];
    page.on("pageerror", (err) => errors.push(err.message));

    await page.route("**/api/conversa/testar", async (route) => {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify({
          ok: true,
          provider: "openai",
          model: "gpt-4.1-mini",
          latency_ms: 40,
        }),
      });
    });

    await page.route("**/api/conversa", async (route) => {
      const ndjson =
        JSON.stringify({ etapa: "climate" }) +
        "\n" +
        JSON.stringify({ etapa: "rotations" }) +
        "\n" +
        JSON.stringify({
          resposta:
            "## Sugestão\n\n| Rotação | Nota |\n|---|---|\n| Soja → Crotalária | 0,66 |",
          sessao: "sess-e2e-1",
        }) +
        "\n";
      await route.fulfill({
        status: 200,
        contentType: "application/x-ndjson; charset=utf-8",
        body: ndjson,
      });
    });

    await page.goto("/");
    await page.getByTestId("tab-chat").click();
    await page.getByTestId("byok-provider").selectOption("openai");
    await page.getByTestId("byok-model-input").fill("gpt-4.1-mini");
    await page.getByTestId("byok-api-key").fill("sk-e2e-free-model");
    await page.getByTestId("byok-test-btn").click();

    const chatPanel = page.getByTestId("chat-panel");
    await expect(chatPanel).toBeVisible();
    await expect(chatPanel).toContainText("OpenAI · gpt-4.1-mini");

    await page
      .getByTestId("chat-input")
      .fill("Planto soja e milho em Lucas do Rio Verde.");
    await page.getByRole("button", { name: "Enviar mensagem" }).click();

    await expect(chatPanel.locator("table")).toBeVisible();
    await expect(chatPanel).toContainText("Soja → Crotalária");
    await expect(chatPanel).toContainText("0,66");

    await page.getByTestId("byok-disconnect-btn").click();
    await expect(page.getByTestId("byok-setup")).toBeVisible();
    expect(errors).toEqual([]);
  });

  test("mobile viewport (390x844) renders without horizontal overflow across main routes", async ({
    page,
  }) => {
    const errors: string[] = [];
    page.on("pageerror", (err) => errors.push(err.message));

    await page.setViewportSize({ width: 390, height: 844 });
    for (const route of ["/", "/references", "/about", "/contributing"]) {
      await page.goto(route);
      await expect(page.locator("main")).toBeVisible();
      const fitsWidth = await page.evaluate(
        () => document.documentElement.scrollWidth <= window.innerWidth + 1
      );
      expect(fitsWidth, `Horizontal overflow detected on ${route}`).toBe(true);
    }
    expect(errors).toEqual([]);
  });
});
