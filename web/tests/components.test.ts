import { mount } from "@vue/test-utils";
import { describe, expect, it } from "vitest";
import MarkdownContent from "../app/components/MarkdownContent.vue";
import ReportView from "../app/components/ReportView.vue";
import type { AnalysisPayload } from "../app/types/swath";

const SAMPLE_ANALYSIS: AnalysisPayload = {
  perfil: {
    field_name: "Talhão Teste",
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
    months: [
      { month: 1, rain_mm: 320, et0_mm: 120, water_balance_mm: 200 },
      { month: 7, rain_mm: 8, et0_mm: 140, water_balance_mm: -132 },
    ],
  },
  vegetacao: {
    source: "MODIS",
    mean_ndvi: 0.58,
    area_ha: 210.5,
  },
  comparacao: {
    candidates_evaluated: 12,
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
      risks: ["Hospedeiro de Pratylenchus."],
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

describe("MarkdownContent", () => {
  it("renders tables safely and never creates script or img elements from raw HTML", () => {
    const wrapper = mount(MarkdownContent, {
      props: {
        content: [
          "## Resumo",
          "",
          "| Cultura | Nota |",
          "|---|---|",
          "| Soja | 0,8 |",
          "",
          "<script>window.__xss = 1</script><img src=x onerror=alert(1)>",
        ].join("\n"),
      },
    });

    expect(wrapper.find("table").exists()).toBe(true);
    expect(wrapper.find("script").exists()).toBe(false);
    expect(wrapper.find("img").exists()).toBe(false);
    expect(wrapper.text()).toContain("<script>window.__xss = 1</script>");
  });
});

describe("ReportView", () => {
  it("renders KPIs, rotation cards, and toggles to Markdown view", async () => {
    const wrapper = mount(ReportView, {
      props: {
        relatorio: "# Relatório de rotação\n\nTexto gerado.",
        analise: SAMPLE_ANALYSIS,
        expanded: false,
      },
    });

    expect(wrapper.text()).toContain("1.915 mm");
    expect(wrapper.find('[data-testid="rotation-card-current"]').exists()).toBe(true);
    expect(wrapper.findAll('[data-testid="rotation-card-alt"]')).toHaveLength(1);
    expect(wrapper.text()).toContain("Soja → Milho safrinha → Braquiária");

    await wrapper.find('[data-testid="view-markdown-btn"]').trigger("click");
    expect(
      wrapper.find('[data-testid="markdown-report-container"]').classes()
    ).not.toContain("hidden");
  });
});
