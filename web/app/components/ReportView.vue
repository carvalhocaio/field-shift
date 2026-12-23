<script setup lang="ts">
import { computed, ref, watch } from "vue";
import {
  ArrowLeft,
  Download,
  FileText,
  Maximize2,
  Minimize2,
  Printer,
} from "lucide-vue-next";
import MarkdownContent from "~/components/MarkdownContent.vue";
import RotationCard from "~/components/RotationCard.vue";
import { formatCoord, formatNumber, monthName } from "~/lib/format";
import type { AnalysisPayload } from "~/types/swath";

const props = withDefaults(
  defineProps<{
    relatorio: string;
    analise: AnalysisPayload | null;
    expanded: boolean;
    version?: string;
  }>(),
  { version: "0.3.0" }
);

const emit = defineEmits<{
  back: [];
  "toggle-expand": [];
}>();

const viewMode = ref<"visual" | "markdown">(
  props.analise ? "visual" : "markdown"
);

watch(
  () => props.analise,
  (val) => {
    if (!val) viewMode.value = "markdown";
  }
);

const worstMonth = computed(() => {
  const months = props.analise?.clima.months ?? [];
  if (!months.length) return null;
  return months.reduce((acc, cur) =>
    cur.water_balance_mm < acc.water_balance_mm ? cur : acc
  );
});

const ndviStats = computed(() => {
  const monthly = props.analise?.vegetacao?.monthly_ndvi;
  const peakMonth = props.analise?.vegetacao?.peak_month ?? null;
  if (!monthly) return { mean: null, peakMonth, peakValue: null };
  const values = Object.values(monthly).filter(
    (v): v is number => typeof v === "number" && Number.isFinite(v)
  );
  const mean = values.length
    ? values.reduce((acc, v) => acc + v, 0) / values.length
    : null;
  const peakValue =
    peakMonth !== null ? (monthly[String(peakMonth)] ?? null) : null;
  return { mean, peakMonth, peakValue };
});

const soilCarryover = computed(() => {
  const water = props.analise?.comparacao?.current?.water ?? [];
  const withCarryover = water.find(
    (item) =>
      typeof item.soil_carryover_mm === "number" && item.soil_carryover_mm > 0
  );
  if (withCarryover && typeof withCarryover.soil_carryover_mm === "number") {
    return {
      mm: withCarryover.soil_carryover_mm,
      driest: withCarryover.soil_carryover_driest_year_mm ?? null,
    };
  }
  const available = props.analise?.solo?.readily_available_mm;
  if (!available) return null;
  const keys = Object.keys(available);
  if (!keys.length) return null;
  const key = "5" in available ? "5" : keys[0]!;
  const mm = available[key];
  if (typeof mm !== "number") return null;
  return {
    mm,
    driest: props.analise?.solo?.driest_year_mm?.[key] ?? null,
  };
});

function downloadFile(filename: string, content: string, mime: string) {
  const blob = new Blob([content], { type: mime });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  a.click();
  URL.revokeObjectURL(url);
}

function downloadMd() {
  downloadFile("relatorio-swath.md", props.relatorio, "text/markdown;charset=utf-8");
}

function downloadJson() {
  if (!props.analise) return;
  downloadFile(
    "analise-swath.json",
    JSON.stringify(props.analise, null, 2),
    "application/json;charset=utf-8"
  );
}

const printedAt = ref(
  new Date().toLocaleString("pt-BR", { dateStyle: "short", timeStyle: "short" })
);

function printReport() {
  printedAt.value = new Date().toLocaleString("pt-BR", {
    dateStyle: "short",
    timeStyle: "short",
  });
  window.print();
}
</script>

<template>
  <div class="space-y-4" data-testid="report-view">
    <!-- Toolbar -->
    <div
      class="no-print flex flex-col gap-2 rounded-lg border border-border bg-surface p-2.5"
      :class="expanded ? 'lg:flex-row lg:items-center lg:justify-between' : ''"
    >
      <div class="flex items-center justify-between gap-2">
        <button
          type="button"
          class="inline-flex items-center gap-1.5 rounded-md border border-border bg-surface px-2.5 py-1.5 text-xs font-medium text-ink hover:bg-surface-muted"
          @click="emit('back')"
        >
          <ArrowLeft class="h-3.5 w-3.5" />
          Editar formulário
        </button>

        <button
          type="button"
          class="hidden items-center gap-1.5 rounded-md border border-border bg-surface px-2.5 py-1.5 text-xs font-medium text-muted hover:bg-surface-muted hover:text-ink lg:inline-flex"
          @click="emit('toggle-expand')"
        >
          <Minimize2 v-if="expanded" class="h-3.5 w-3.5" />
          <Maximize2 v-else class="h-3.5 w-3.5" />
          {{ expanded ? "Mostrar mapa" : "Expandir leitura" }}
        </button>
      </div>

      <div
        class="flex items-center justify-between gap-2 border-t border-border/60 pt-2"
        :class="expanded ? 'lg:border-t-0 lg:pt-0' : ''"
      >
        <div class="flex items-center gap-1.5">
          <button
            type="button"
            class="inline-flex items-center gap-1 rounded-md border border-border bg-surface px-2.5 py-1.5 text-xs font-medium text-ink hover:bg-surface-muted"
            @click="downloadMd"
          >
            <Download class="h-3.5 w-3.5" />
            .md
          </button>
          <button
            v-if="analise"
            type="button"
            class="inline-flex items-center gap-1 rounded-md border border-border bg-surface px-2.5 py-1.5 text-xs font-medium text-ink hover:bg-surface-muted"
            @click="downloadJson"
          >
            <Download class="h-3.5 w-3.5" />
            .json
          </button>
        </div>

        <button
          type="button"
          class="inline-flex items-center gap-1.5 rounded-md bg-accent px-3 py-1.5 text-xs font-medium text-white hover:bg-accent-hover"
          @click="printReport"
        >
          <Printer class="h-3.5 w-3.5" />
          PDF / Imprimir
        </button>
      </div>
    </div>

    <!-- Switcher Visual / Markdown -->
    <div
      v-if="analise"
      class="no-print inline-flex rounded-lg border border-border bg-surface-muted p-0.5 text-xs"
    >
      <button
        type="button"
        class="rounded-md px-3 py-1 font-medium transition-colors"
        :class="
          viewMode === 'visual'
            ? 'bg-surface text-ink shadow-xs'
            : 'text-muted hover:text-ink'
        "
        data-testid="view-visual-btn"
        @click="viewMode = 'visual'"
      >
        Comparação visual
      </button>
      <button
        type="button"
        class="inline-flex items-center gap-1.5 rounded-md px-3 py-1 font-medium transition-colors"
        :class="
          viewMode === 'markdown'
            ? 'bg-surface text-ink shadow-xs'
            : 'text-muted hover:text-ink'
        "
        data-testid="view-markdown-btn"
        @click="viewMode = 'markdown'"
      >
        <FileText class="h-3.5 w-3.5" />
        Relatório completo
      </button>
    </div>

    <!-- Visual view -->
    <div v-if="analise && viewMode === 'visual'" class="no-print space-y-4">
      <!-- Telemetry strip -->
      <section class="grid grid-cols-2 gap-2 sm:grid-cols-3">
        <div class="rounded-lg border border-border bg-surface p-2.5">
          <div class="text-[10px] uppercase tracking-wider text-muted">
            Chuva anual média
          </div>
          <div class="mt-0.5 font-mono text-base font-semibold text-ink tabular-nums">
            {{ formatNumber(analise.clima.annual_rain_mm, 0) }} mm
          </div>
          <div class="truncate text-[10px] text-muted">
            {{ analise.clima.rain_source }}
          </div>
        </div>

        <div class="rounded-lg border border-border bg-surface p-2.5">
          <div class="text-[10px] uppercase tracking-wider text-muted">
            Maior déficit / Veranico
          </div>
          <div class="mt-0.5 font-mono text-base font-semibold text-ink tabular-nums">
            {{
              worstMonth
                ? `${formatNumber(worstMonth.water_balance_mm, 0)} mm`
                : "—"
            }}
          </div>
          <div class="text-[10px] text-muted">
            {{ worstMonth ? `${monthName(worstMonth.month)} · ` : "" }}veranico
            {{ formatNumber(analise.clima.longest_wet_season_dry_spell_days, 1) }}
            d
          </div>
        </div>

        <div class="rounded-lg border border-border bg-surface p-2.5">
          <div class="text-[10px] uppercase tracking-wider text-muted">
            NDVI médio (MODIS)
          </div>
          <div class="mt-0.5 font-mono text-base font-semibold text-ink tabular-nums">
            {{ formatNumber(ndviStats.mean, 2) }}
          </div>
          <div class="truncate text-[10px] text-muted">
            <template v-if="ndviStats.peakMonth !== null && ndviStats.peakValue !== null">
              pico {{ monthName(ndviStats.peakMonth) }} ({{ formatNumber(ndviStats.peakValue, 2) }})
            </template>
            <template v-if="analise.vegetacao.area_ha">
              · {{ formatNumber(analise.vegetacao.area_ha, 1) }} ha
            </template>
            <template v-else-if="ndviStats.peakMonth === null">
              ponto central
            </template>
          </div>
        </div>

        <div
          v-if="analise.manchas && analise.manchas.weak_ha !== undefined && analise.manchas.weak_ha !== null"
          class="rounded-lg border border-border bg-surface p-2.5"
        >
          <div class="text-[10px] uppercase tracking-wider text-muted">
            Manchas HLS 30 m
          </div>
          <div class="mt-0.5 font-mono text-base font-semibold text-ink tabular-nums">
            {{ formatNumber(analise.manchas.weak_ha, 1) }} ha
          </div>
          <div class="text-[10px] text-muted">
            {{ formatNumber(analise.manchas.weak_share * 100, 0) }}% do talhão
          </div>
        </div>

        <div
          v-if="soilCarryover !== null"
          class="rounded-lg border border-border bg-surface p-2.5"
        >
          <div class="text-[10px] uppercase tracking-wider text-muted">
            Reserva solo (SMAP)
          </div>
          <div class="mt-0.5 font-mono text-base font-semibold text-ink tabular-nums">
            {{ formatNumber(soilCarryover.mm, 0) }} mm
          </div>
          <div class="text-[10px] text-muted">
            {{
              soilCarryover.driest !== null
                ? `ano seco ${formatNumber(soilCarryover.driest, 0)} mm`
                : "início da safrinha"
            }}
          </div>
        </div>

        <div
          v-if="
            analise.agua_subterranea?.trend_mm_per_year !== undefined &&
            analise.agua_subterranea?.trend_mm_per_year !== null
          "
          class="rounded-lg border border-border bg-surface p-2.5"
        >
          <div class="text-[10px] uppercase tracking-wider text-muted">
            Água subterrânea
          </div>
          <div class="mt-0.5 font-mono text-base font-semibold text-ink tabular-nums">
            {{ formatNumber(analise.agua_subterranea.trend_mm_per_year, 1) }} mm/ano
          </div>
          <div class="truncate text-[10px] text-muted">
            {{
              analise.agua_subterranea.direction
                ? `${analise.agua_subterranea.direction} · GRACE-FO / GLDAS`
                : "GRACE-FO / GLDAS"
            }}
          </div>
        </div>
      </section>

      <div
        v-if="analise.aviso_calendario"
        class="rounded-md border border-warn/40 bg-warn-soft/70 px-3 py-2 text-xs text-ink"
      >
        <strong>Atenção ao calendário:</strong> {{ analise.aviso_calendario }}
      </div>

      <!-- Current + alternatives -->
      <section class="space-y-2.5">
        <div class="flex items-center justify-between">
          <h2 class="font-display text-sm font-semibold text-ink">
            Rotações comparadas
          </h2>
          <span class="font-mono text-[11px] text-muted">
            {{ analise.comparacao.candidates_evaluated }} sistemas avaliados
          </span>
        </div>

        <RotationCard
          :assessment="analise.comparacao.current"
          badge="Rotação atual"
          :is-current="true"
        />

        <RotationCard
          v-for="(alt, idx) in analise.comparacao.alternatives"
          :key="alt.label"
          :assessment="alt"
          :badge="`Alternativa #${idx + 1}`"
        />
      </section>

      <!-- Two-year plans -->
      <section
        v-if="analise.comparacao.two_year_plans.length"
        class="space-y-2.5"
      >
        <h2 class="font-display text-sm font-semibold text-ink">
          Planos de 2 anos
        </h2>
        <RotationCard
          v-for="(plan, idx) in analise.comparacao.two_year_plans"
          :key="plan.label"
          :assessment="plan"
          :badge="`2 anos #${idx + 1}`"
        />
      </section>

      <!-- Regional rules, common risks, data gaps -->
      <section
        v-if="
          analise.comparacao.regional_rules.length ||
          analise.comparacao.common_risks.length ||
          analise.comparacao.data_gaps.length
        "
        class="space-y-2.5 rounded-lg border border-border bg-surface p-3.5 text-xs"
      >
        <div v-if="analise.comparacao.regional_rules.length">
          <h3 class="font-semibold text-ink">Regras regionais</h3>
          <ul class="mt-1 list-disc space-y-0.5 pl-4 text-muted">
            <li
              v-for="(line, idx) in analise.comparacao.regional_rules"
              :key="idx"
            >
              {{ line }}
            </li>
          </ul>
        </div>

        <div v-if="analise.comparacao.common_risks.length">
          <h3 class="font-semibold text-warn">
            Riscos comuns a todas as rotações
          </h3>
          <ul class="mt-1 list-disc space-y-0.5 pl-4 text-muted">
            <li
              v-for="(line, idx) in analise.comparacao.common_risks"
              :key="idx"
            >
              {{ line }}
            </li>
          </ul>
        </div>

        <div v-if="analise.comparacao.data_gaps.length">
          <h3 class="font-semibold text-ink">Lacunas e fontes dos dados</h3>
          <ul class="mt-1 list-disc space-y-0.5 pl-4 text-muted">
            <li
              v-for="(line, idx) in analise.comparacao.data_gaps"
              :key="idx"
            >
              {{ line }}
            </li>
          </ul>
        </div>
      </section>
    </div>

    <!-- Full Markdown view (also used when printing) -->
    <div
      class="print-report rounded-lg border border-border bg-surface p-4"
      :class="analise && viewMode === 'visual' ? 'hidden print:block' : 'block'"
      data-testid="markdown-report-container"
    >
      <header
        class="hidden print:block mb-5 border-b-2 border-[#2e6f40] pb-3"
        data-testid="print-header"
      >
        <div class="flex items-start justify-between gap-4">
          <div class="flex items-center gap-2.5">
            <img src="/favicon.svg" alt="" class="h-9 w-9 rounded-md" />
            <div>
              <div class="flex items-center gap-2">
                <span class="font-display text-xl font-bold tracking-tight text-[#1a211b]">
                  Swath
                </span>
                <span class="rounded border border-gray-300 bg-gray-100 px-1.5 py-0.5 font-mono text-[10px] text-gray-700">
                  v{{ version }}
                </span>
              </div>
              <p class="text-[11px] text-[#526055]">
                Relatório Técnico de Rotação de Culturas · Dados da NASA &amp; CONAB/IBGE
              </p>
            </div>
          </div>

          <div class="text-right font-mono text-[10px] leading-snug text-[#526055]">
            <div>Emitido em {{ printedAt }}</div>
            <div v-if="analise" class="font-semibold text-[#1a211b]">
              {{ analise.perfil.field_name }}
            </div>
            <div v-if="analise">
              {{ formatCoord(analise.perfil.latitude) }},
              {{ formatCoord(analise.perfil.longitude) }}
              <template v-if="analise.vegetacao.area_ha">
                · {{ formatNumber(analise.vegetacao.area_ha, 1) }} ha
              </template>
            </div>
            <div>swath-agro.fly.dev</div>
          </div>
        </div>
      </header>

      <MarkdownContent :content="relatorio" />

      <footer
        class="hidden print:flex mt-8 items-center justify-between gap-4 border-t border-gray-300 pt-3 text-[10px] text-gray-600"
      >
        <span>
          Swath v{{ version }} (Apache 2.0) · swath-agro.fly.dev · github.com/carvalhocaio/swath
        </span>
        <span>Apoio à decisão — não substitui o produtor nem o agrônomo local.</span>
      </footer>
    </div>
  </div>
</template>
