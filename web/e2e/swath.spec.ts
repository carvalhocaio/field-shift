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
    await page.route("**/api/relatorio?stream=1", async (route) => {
      const payload = {
        perfil: {
          field_name: "Talhão exemplo — Lucas do Rio Verde (MT)",
          latitude: -12.8,
          longitude: -56.2,
          coordinates_source: "informado",
          priorities: {
            agua: 0.5,
            solo: 0.9,
            nitrogenio: 0.3,
            pragas: 0.8,
            renda: 0.5,
            forragem: 0,
          },
        },
        clima: {
          latitude: -12.8,
          longitude: -56.2,
          first_year: 2005,
          last_year: 2024,
          rain_source: "GPM IMERG",
          annual_rain_mm: 1915,
          longest_wet_season_dry_spell_days: 9.2,
          months: [{ month: 7, rain_mm: 8, et0_mm: 140, water_balance_mm: -132 }],
        },
        vegetacao: { source: "MODIS", mean_ndvi: 0.58, area_ha: 235.7 },
        comparacao: {
          candidates_evaluated: 10,
          regional_rules: ["Vazio sanitário da soja"],
          common_risks: [],
          data_gaps: [],
          economics: [],
          two_year_plans: [],
          current: {
            system: { verao: "soja", safrinha: "milho_safrinha", entressafra: null },
            label: "Soja → Milho safrinha → pousio",
            is_current: true,
            total: 0.62,
            scores: { agua: 0.6, solo: 0.5, nitrogenio: 0.6, pragas: 0.4, renda: 0.8, forragem: 0 },
            viability: 0.95,
            covered_months: [10, 11, 12, 1, 2, 3, 4, 5],
            bare_months: [6, 7, 8, 9],
            evidence: ["Cobertura de 8 meses."],
            risks: [],
            margin_r_ha: 3100,
          },
          alternatives: [
            {
              system: { verao: "soja", safrinha: "milho_safrinha", entressafra: "braquiaria" },
              label: "Soja → Milho safrinha → Braquiária",
              is_current: false,
              total: 0.78,
              scores: { agua: 0.65, solo: 0.88, nitrogenio: 0.62, pragas: 0.7, renda: 0.82, forragem: 0.7 },
              viability: 0.95,
              covered_months: [10, 11, 12, 1, 2, 3, 4, 5, 6, 7, 8],
              bare_months: [9],
              evidence: ["Palhada acima de 12 t/ha."],
              risks: [],
              versus_current: { total: 0.16 },
              margin_r_ha: 3350,
              margin_versus_current_r_ha: 250,
            },
          ],
        },
      };
      const ndjson =
        JSON.stringify({ etapa: "climate" }) +
        "\n" +
        JSON.stringify({ etapa: "rotations" }) +
        "\n" +
        JSON.stringify({
          relatorio: "# Relatório de rotação de culturas\n\nTeste E2E concluído.",
          analise: payload,
        }) +
        "\n";

      await route.fulfill({
        status: 200,
        contentType: "application/x-ndjson; charset=utf-8",
        body: ndjson,
      });
    });

    await page.goto("/");
    await page.getByTestId("load-demo-btn").click();
    await expect(page.getByTestId("boundary-summary")).toBeVisible();
    await expect(page.getByTestId("select-verao")).toHaveValue("soja");

    await page.getByTestId("submit-form-btn").click();
    await expect(page.getByTestId("report-view")).toBeVisible();
    await expect(page.getByTestId("rotation-card-current")).toBeVisible();
    await expect(page.getByTestId("rotation-card-alt")).toContainText("Braquiária");

    await page.getByTestId("view-markdown-btn").click();
    await expect(page.getByTestId("markdown-report-container")).toContainText(
      "Teste E2E concluído."
    );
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
