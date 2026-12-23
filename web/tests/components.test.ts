import { mount } from "@vue/test-utils";
import { describe, expect, it, vi } from "vitest";
import ChatPanel from "../app/components/ChatPanel.vue";
import MarkdownContent from "../app/components/MarkdownContent.vue";
import ReportView from "../app/components/ReportView.vue";
import type { AnalysisPayload, AppConfig } from "../app/types/swath";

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
    first_date: "2022-01-01",
    last_date: "2026-11-01",
    observations: 112,
    monthly_ndvi: { "1": 0.83, "4": 0.88, "8": 0.34 },
    low_cover_months: [8],
    peak_month: 4,
    pixels: 39,
    pixels_not_cropland: 0,
    area_ha: 210.5,
  },
  solo: {
    source: "SMAP L4",
    first_year: 2016,
    last_year: 2024,
    wilting_point_m3_m3: 0.165,
    readily_available_mm: { "5": 91 },
    driest_year_mm: { "5": 67 },
  },
  agua_subterranea: {
    source: "GLDAS 2.2",
    trend_mm_per_year: -5.3,
    direction: "queda",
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
    expect(wrapper.text()).toContain("0,68");
    expect(wrapper.text()).toContain("91 mm");
    expect(wrapper.text()).toContain("-5,3 mm/ano");
    expect(wrapper.find('[data-testid="rotation-card-current"]').exists()).toBe(true);
    expect(wrapper.findAll('[data-testid="rotation-card-alt"]')).toHaveLength(1);
    expect(wrapper.text()).toContain("Soja → Milho safrinha → Braquiária");

    expect(wrapper.find('[data-testid="print-header"]').text()).toContain("Swath");
    expect(wrapper.find('[data-testid="print-header"]').text()).toContain("Talhão Teste");

    await wrapper.find('[data-testid="view-markdown-btn"]').trigger("click");
    expect(
      wrapper.find('[data-testid="markdown-report-container"]').classes()
    ).not.toContain("hidden");
  });
});

describe("ChatPanel BYOK", () => {
  const BASE_CONFIG: AppConfig = {
    version: "0.2.0",
    conversa: false,
    earthdata: true,
    culturas: { verao: [], safrinha: [], entressafra: [] },
    demo_field: {
      nome: "Demo",
      contorno: [],
      rotacao: { verao: "soja", safrinha: null, entressafra: null },
      prioridades: {},
      excluidas: [],
    },
    byok_providers: [
      {
        id: "openai",
        label: "OpenAI",
        default_model: "gpt-4o-mini",
        models: ["gpt-4o-mini"],
        key_placeholder: "sk-...",
      },
    ],
  };

  it("validates BYOK connection and unlocks chat input", async () => {
    sessionStorage.clear();
    const fetchMock = vi.fn().mockResolvedValue({
      ok: true,
      json: async () => ({ ok: true, latency_ms: 120 }),
    });
    vi.stubGlobal("fetch", fetchMock);

    const wrapper = mount(ChatPanel, {
      props: { config: BASE_CONFIG, outlineMessage: null },
    });

    expect(wrapper.find('[data-testid="byok-setup"]').exists()).toBe(true);
    await wrapper.find('[data-testid="byok-api-key"]').setValue("sk-demo-key");
    await wrapper.find("form").trigger("submit.prevent");
    await new Promise((resolve) => setTimeout(resolve, 10));

    expect(fetchMock).toHaveBeenCalledWith(
      "/api/conversa/testar",
      expect.objectContaining({ method: "POST" })
    );
    expect(wrapper.find('[data-testid="chat-panel"]').exists()).toBe(true);
    expect(wrapper.text()).toContain("OpenAI · gpt-4o-mini");

    await wrapper.find('[data-testid="byok-disconnect-btn"]').trigger("click");
    expect(wrapper.find('[data-testid="byok-setup"]').exists()).toBe(true);
    vi.unstubAllGlobals();
  });
});
