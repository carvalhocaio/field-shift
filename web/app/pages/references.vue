<script setup lang="ts">
import {
  AlertTriangle,
  ChevronDown,
  ChevronUp,
  ExternalLink,
  Search,
} from "lucide-vue-next";
import AppFooter from "~/components/AppFooter.vue";
import { formatNumber } from "~/lib/format";
import type { ReferencesData } from "~/types/swath";

const data = ref<ReferencesData | null>(null);
const loading = ref(true);
const error = ref("");
const searchQuery = ref("");
const filterMode = ref<"all" | "sourced" | "estimated" | "divergences">("all");
const expandedCrops = ref<Record<string, boolean>>({});

const RULE_META: Record<
  string,
  { label: string; unit: string; description: string }
> = {
  heat_stress_c: {
    label: "Limite de estresse térmico",
    unit: "°C",
    description:
      "Temperatura máxima diária a partir da qual um dia conta como estresse por calor.",
  },
  frost_c: {
    label: "Limite de risco de geada",
    unit: "°C",
    description:
      "Temperatura mínima diária que sinaliza risco de geada para a cultura.",
  },
  effective_rain: {
    label: "Chuva efetiva",
    unit: "fração",
    description:
      "Parcela da chuva total considerada efetivamente aproveitável pela lavoura.",
  },
  water_fit_weight: {
    label: "Peso do ajuste hídrico",
    unit: "peso",
    description:
      "Peso do pior ajuste chuva/demanda dentro da nota do critério Água.",
  },
  year_water_mm: {
    label: "Referência de consumo anual",
    unit: "mm",
    description:
      "Demanda acumulada no ano que zera o componente de economia hídrica.",
  },
  full_straw_t_ha: {
    label: "Palhada de nota máxima",
    unit: "t/ha",
    description:
      "Matéria seca anual de palhada que atinge nota 1,0 no componente de solo.",
  },
  fallow_nematode_host: {
    label: "Hospedabilidade do pousio",
    unit: "0–1",
    description:
      "Pousio não é quebra limpa: plantas voluntárias e daninhas mantêm nematoides.",
  },
  best_break_weight: {
    label: "Peso da melhor quebra (2 anos)",
    unit: "peso",
    description:
      "Peso do ano com melhor quebra de nematoides nos planos bienais.",
  },
  min_base_saturation_pct: {
    label: "Alerta de saturação por bases (V%)",
    unit: "%",
    description:
      "Abaixo desse limite, o relatório alerta que a calagem vem antes da rotação.",
  },
  modis_pixel_ha: {
    label: "Área do pixel MODIS",
    unit: "ha",
    description:
      "Tamanho aproximado de 1 pixel (250 m) usado na leitura orbital de NDVI.",
  },
};

const SLOT_LABELS: Record<string, string> = {
  verao: "Verão",
  safrinha: "Safrinha",
  entressafra: "Entressafra",
};

onMounted(async () => {
  try {
    const res = await fetch("/api/references");
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    data.value = (await res.json()) as ReferencesData;
  } catch (err) {
    error.value =
      err instanceof Error ? err.message : "Erro ao carregar referências.";
  } finally {
    loading.value = false;
  }
});

const coveragePct = computed(() => {
  if (!data.value || !data.value.coverage.total) return 0;
  return Math.round(
    (data.value.coverage.sourced / data.value.coverage.total) * 100
  );
});

const sourceUrlById = computed(() => {
  const map = new Map<string, string>();
  for (const bib of data.value?.bibliography ?? []) {
    map.set(bib.id, bib.url);
  }
  return map;
});

const filteredCrops = computed(() => {
  if (!data.value) return [];
  const q = searchQuery.value.trim().toLowerCase();
  return data.value.crops.filter((crop) => {
    const matchesQuery =
      !q ||
      crop.name.toLowerCase().includes(q) ||
      crop.id.toLowerCase().includes(q);
    if (!matchesQuery) return false;

    const entries = Object.values(crop.refs);
    if (filterMode.value === "sourced") {
      return entries.some((list) => list.length > 0);
    }
    if (filterMode.value === "estimated") {
      return entries.some((list) => list.length === 0);
    }
    if (filterMode.value === "divergences") {
      return entries.some((list) => list.some((r) => r.stance === "diverge"));
    }
    return true;
  });
});

const allExpanded = computed(() => {
  if (!filteredCrops.value.length) return false;
  return filteredCrops.value.every((c) => isCropExpanded(c.id));
});

function isCropExpanded(cropId: string): boolean {
  if (expandedCrops.value[cropId] !== undefined) {
    return expandedCrops.value[cropId]!;
  }
  return (
    searchQuery.value.trim().length > 0 ||
    filterMode.value !== "all" ||
    filteredCrops.value.length <= 2
  );
}

function toggleCrop(cropId: string) {
  expandedCrops.value[cropId] = !isCropExpanded(cropId);
}

function toggleAllCrops() {
  const next = !allExpanded.value;
  for (const crop of filteredCrops.value) {
    expandedCrops.value[crop.id] = next;
  }
}

function cropSourcedCount(crop: ReferencesData["crops"][number]): {
  sourced: number;
  total: number;
  divergences: number;
} {
  const fields = Object.keys(data.value?.field_names ?? {});
  let sourced = 0;
  let divergences = 0;
  for (const key of fields) {
    const list = crop.refs[key] ?? [];
    if (list.length > 0) sourced++;
    divergences += list.filter((r) => r.stance === "diverge").length;
  }
  return { sourced, total: fields.length, divergences };
}

function formatFieldVal(val: unknown): string {
  if (val === null || val === undefined) return "—";
  if (Array.isArray(val)) return val.join(", ");
  if (typeof val === "object") return JSON.stringify(val);
  if (typeof val === "number") return String(val).replace(".", ",");
  return String(val);
}
</script>

<template>
  <main class="mx-auto max-w-6xl space-y-10 px-4 py-8 sm:px-6">
    <header class="space-y-4 border-b border-border pb-6">
      <div class="space-y-2">
        <p class="font-mono text-xs uppercase tracking-wider text-accent">
          Transparência científica
        </p>
        <h1 class="font-display text-2xl font-bold tracking-tight text-ink sm:text-3xl">
          Referências, fontes e regras do Swath
        </h1>
        <p class="max-w-3xl text-sm leading-relaxed text-muted">
          Cada peso, constante agronômica, produto orbital da NASA e parâmetro
          do catálogo de culturas usado pelo motor determinístico fica
          auditável aqui, com citação aberta e número exato da página do PDF.
        </p>
      </div>

      <nav
        v-if="data"
        class="flex flex-wrap gap-2 text-xs"
        aria-label="Seções de referências"
      >
        <a
          href="#cobertura"
          class="rounded-md border border-border bg-surface px-2.5 py-1 text-muted hover:text-ink"
        >
          Cobertura
        </a>
        <a
          href="#produtos"
          class="rounded-md border border-border bg-surface px-2.5 py-1 text-muted hover:text-ink"
        >
          Produtos NASA
        </a>
        <a
          href="#regras"
          class="rounded-md border border-border bg-surface px-2.5 py-1 text-muted hover:text-ink"
        >
          Regras do motor
        </a>
        <a
          v-if="data.divergences.length"
          href="#divergencias"
          class="rounded-md border border-border bg-surface px-2.5 py-1 text-muted hover:text-ink"
        >
          Divergências ({{ data.divergences.length }})
        </a>
        <a
          href="#catalogo"
          class="rounded-md border border-border bg-surface px-2.5 py-1 text-muted hover:text-ink"
        >
          Catálogo ({{ data.crops.length }})
        </a>
        <a
          href="#bibliografia"
          class="rounded-md border border-border bg-surface px-2.5 py-1 text-muted hover:text-ink"
        >
          Bibliografia ({{ data.bibliography.length }})
        </a>
      </nav>
    </header>

    <div v-if="loading" class="text-sm text-muted">
      Carregando catálogo e citações...
    </div>

    <div
      v-else-if="error"
      class="rounded-md border border-danger/40 bg-danger-soft p-4 text-sm text-danger"
    >
      Não foi possível carregar `/api/references`: {{ error }}
    </div>

    <template v-else-if="data">
      <!-- Cobertura -->
      <section
        id="cobertura"
        class="rounded-lg border border-border bg-surface p-5"
      >
        <div class="flex flex-wrap items-center justify-between gap-4">
          <div class="space-y-1">
            <h2 class="font-display text-base font-semibold text-ink">
              Cobertura de fontes no catálogo
            </h2>
            <p class="text-xs text-muted">
              <strong class="text-ink">{{ data.coverage.sourced }}</strong> de
              <strong class="text-ink">{{ data.coverage.total }}</strong>
              valores agronômicos com fonte aberta publicada ·
              {{ data.divergences.length }} divergências documentadas ·
              {{ data.bibliography.length }} referências bibliográficas.
            </p>
          </div>
          <span class="font-mono text-2xl font-bold text-accent tabular-nums">
            {{ coveragePct }}%
          </span>
        </div>
        <div class="mt-3 h-2 overflow-hidden rounded-full bg-surface-muted">
          <div
            class="h-full rounded-full bg-accent transition-all"
            :style="{ width: `${coveragePct}%` }"
          />
        </div>
      </section>

      <!-- Produtos NASA -->
      <section id="produtos" class="space-y-3">
        <h2 class="font-display text-lg font-semibold text-ink">
          Produtos de satélite e clima
        </h2>
        <div class="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
          <div
            v-for="prod in data.products"
            :key="prod.source"
            class="rounded-lg border border-border bg-surface p-4 text-xs"
          >
            <div class="font-semibold text-ink">{{ prod.source }}</div>
            <p class="mt-1.5 leading-relaxed text-muted">
              {{ prod.measures }}
            </p>
            <p class="mt-2 font-medium text-accent">{{ prod.role }}</p>
          </div>
        </div>
      </section>

      <!-- Regras numéricas -->
      <section id="regras" class="space-y-3">
        <h2 class="font-display text-lg font-semibold text-ink">
          Constantes e regras do motor de pontuação
        </h2>
        <div class="grid gap-3 sm:grid-cols-2 lg:grid-cols-5">
          <div
            v-for="(val, key) in data.rules"
            :key="key"
            class="flex flex-col justify-between rounded-lg border border-border bg-surface p-3.5"
          >
            <div>
              <div class="text-xs font-semibold text-ink">
                {{ RULE_META[key]?.label ?? key }}
              </div>
              <p class="mt-1 text-[11px] leading-relaxed text-muted">
                {{ RULE_META[key]?.description ?? "" }}
              </p>
            </div>
            <div class="mt-3 flex items-baseline justify-between gap-2 border-t border-border/60 pt-2">
              <span class="font-mono text-base font-semibold text-ink tabular-nums">
                {{ formatNumber(val, val % 1 === 0 ? 0 : 2) }}
              </span>
              <span class="font-mono text-[10px] text-muted">
                {{ RULE_META[key]?.unit ?? "" }}
              </span>
            </div>
          </div>
        </div>
      </section>

      <!-- Divergências documentadas -->
      <section
        v-if="data.divergences.length"
        id="divergencias"
        class="space-y-3"
      >
        <div class="space-y-1">
          <h2 class="flex items-center gap-2 font-display text-lg font-semibold text-ink">
            <AlertTriangle class="h-4 w-4 text-warn" />
            Divergências documentadas ({{ data.divergences.length }})
          </h2>
          <p class="text-xs text-muted">
            Casos em que uma publicação aponta para outro valor, mas o catálogo
            manteve o número atual com justificativa explícita.
          </p>
        </div>

        <div class="grid gap-3 sm:grid-cols-2">
          <article
            v-for="(div, idx) in data.divergences"
            :key="idx"
            class="rounded-lg border border-warn/30 bg-surface p-4 text-xs"
          >
            <div class="flex items-center justify-between gap-2">
              <span class="font-display text-sm font-semibold text-ink">
                {{ div.crop_name }} · {{ div.field_label }}
              </span>
              <span class="rounded bg-warn-soft px-2 py-0.5 font-mono text-[11px] font-medium text-warn">
                mantido: {{ formatFieldVal(div.value) }}
              </span>
            </div>
            <p class="mt-2 leading-relaxed text-muted">{{ div.note }}</p>
            <div class="mt-2 flex items-center gap-1.5 text-[11px] text-muted">
              <a
                v-if="sourceUrlById.get(div.source)"
                :href="sourceUrlById.get(div.source)"
                target="_blank"
                rel="noopener noreferrer"
                class="inline-flex items-center gap-1 font-medium text-accent hover:underline"
              >
                {{ div.source }} <ExternalLink class="h-3 w-3" />
              </a>
              <span v-else class="font-medium text-ink">{{ div.source }}</span>
              <span>({{ div.where }})</span>
            </div>
          </article>
        </div>
      </section>

      <!-- Catálogo filtrável -->
      <section id="catalogo" class="space-y-4">
        <div class="flex flex-wrap items-center justify-between gap-3">
          <h2 class="font-display text-lg font-semibold text-ink">
            Catálogo de culturas ({{ filteredCrops.length }})
          </h2>

          <div class="flex flex-wrap items-center gap-2">
            <div
              class="flex items-center gap-1.5 rounded-md border border-border bg-surface px-2.5 py-1.5"
            >
              <Search class="h-3.5 w-3.5 text-muted" />
              <input
                v-model="searchQuery"
                type="text"
                placeholder="Filtrar cultura..."
                class="w-40 bg-transparent text-xs text-ink placeholder:text-muted focus:outline-none"
                data-testid="references-search"
              />
            </div>

            <div class="flex flex-wrap gap-1 text-xs">
              <button
                v-for="tab in [
                  { id: 'all', label: 'Todas' },
                  { id: 'sourced', label: 'Com fonte' },
                  { id: 'estimated', label: 'Estimativas' },
                  { id: 'divergences', label: 'Divergências' },
                ]"
                :key="tab.id"
                type="button"
                class="rounded-md border px-2.5 py-1 font-medium transition-colors"
                :class="
                  filterMode === tab.id
                    ? 'border-accent bg-accent-soft text-accent'
                    : 'border-border bg-surface text-muted hover:text-ink'
                "
                :data-testid="`filter-${tab.id}`"
                @click="filterMode = tab.id as typeof filterMode"
              >
                {{ tab.label }}
              </button>
            </div>

            <button
              v-if="filteredCrops.length"
              type="button"
              class="rounded-md border border-border bg-surface px-2.5 py-1 text-xs font-medium text-muted hover:bg-surface-muted hover:text-ink"
              @click="toggleAllCrops"
            >
              {{ allExpanded ? "Recolher todas" : "Expandir todas" }}
            </button>
          </div>
        </div>

        <div class="space-y-3">
          <article
            v-for="crop in filteredCrops"
            :key="crop.id"
            class="overflow-hidden rounded-lg border border-border bg-surface"
            data-testid="reference-crop-card"
          >
            <button
              type="button"
              class="flex w-full flex-wrap items-center justify-between gap-3 p-4 text-left transition-colors hover:bg-surface-muted/40"
              :aria-expanded="isCropExpanded(crop.id)"
              @click="toggleCrop(crop.id)"
            >
              <div class="flex flex-wrap items-center gap-2">
                <h3 class="font-display text-base font-semibold text-ink">
                  {{ crop.name }}
                </h3>
                <span
                  v-for="slot in crop.slots"
                  :key="slot"
                  class="rounded bg-surface-muted px-2 py-0.5 font-mono text-[10px] text-muted"
                >
                  {{ SLOT_LABELS[slot] ?? slot }}
                </span>
              </div>

              <div class="flex flex-wrap items-center gap-2 text-[11px]">
                <span class="hidden font-mono text-muted sm:inline">
                  {{ formatFieldVal(crop.values.water_need_mm) }} mm ·
                  {{ formatFieldVal(crop.values.residue_t_ha) }} t/ha palha
                </span>
                <span
                  class="rounded px-2 py-0.5 font-mono font-medium"
                  :class="
                    cropSourcedCount(crop).sourced === cropSourcedCount(crop).total
                      ? 'bg-accent-soft text-accent'
                      : 'bg-warn-soft text-warn'
                  "
                >
                  {{ cropSourcedCount(crop).sourced }}/{{ cropSourcedCount(crop).total }} fontes
                </span>
                <span
                  v-if="cropSourcedCount(crop).divergences"
                  class="rounded bg-warn-soft px-2 py-0.5 font-mono text-warn"
                >
                  {{ cropSourcedCount(crop).divergences }} diverge
                </span>
                <ChevronUp
                  v-if="isCropExpanded(crop.id)"
                  class="h-4 w-4 text-muted"
                />
                <ChevronDown v-else class="h-4 w-4 text-muted" />
              </div>
            </button>

            <div
              v-if="isCropExpanded(crop.id)"
              class="border-t border-border p-4"
            >
              <div class="grid gap-2.5 sm:grid-cols-2 lg:grid-cols-3">
                <div
                  v-for="(label, fieldKey) in data.field_names"
                  :key="fieldKey"
                  class="rounded-md border border-border/70 bg-bg/40 p-3 text-xs"
                >
                  <div class="flex items-center justify-between gap-2">
                    <span class="font-medium text-ink">{{ label }}</span>
                    <span class="font-mono font-semibold text-ink">
                      {{ formatFieldVal(crop.values[fieldKey]) }}
                    </span>
                  </div>
                  <div
                    v-if="crop.refs[fieldKey]?.length"
                    class="mt-2 space-y-1.5"
                  >
                    <div
                      v-for="(ref, idx) in crop.refs[fieldKey]"
                      :key="idx"
                      class="text-[11px] leading-relaxed text-muted"
                    >
                      <span
                        class="mr-1 rounded px-1 py-0.5 font-mono text-[10px]"
                        :class="
                          ref.stance === 'diverge'
                            ? 'bg-warn-soft text-warn'
                            : 'bg-accent-soft text-accent'
                        "
                      >
                        {{ ref.stance }}
                      </span>
                      <a
                        v-if="sourceUrlById.get(ref.source)"
                        :href="sourceUrlById.get(ref.source)"
                        target="_blank"
                        rel="noopener noreferrer"
                        class="inline-flex items-center gap-0.5 font-semibold text-ink hover:text-accent hover:underline"
                      >
                        {{ ref.source }}
                        <ExternalLink class="h-2.5 w-2.5" />
                      </a>
                      <strong v-else class="text-ink">{{ ref.source }}</strong>
                      ({{ ref.where }}): {{ ref.note }}
                    </div>
                  </div>
                  <div v-else class="mt-1.5 text-[11px] italic text-warn">
                    Estimativa do projeto (sem fonte publicada ainda)
                  </div>
                </div>
              </div>

              <div
                v-if="crop.host_caveats && Object.keys(crop.host_caveats).length"
                class="mt-3 rounded-md border border-warn/30 bg-warn-soft/40 p-3 text-xs"
              >
                <p class="font-semibold text-ink">
                  Ressalvas de nematoides por cultivar/espécie:
                </p>
                <ul class="mt-1 list-disc space-y-1 pl-4 text-[11px] text-muted">
                  <li
                    v-for="(caveat, nem) in crop.host_caveats"
                    :key="nem"
                  >
                    <strong class="text-ink">{{ nem }}:</strong> {{ caveat }}
                  </li>
                </ul>
              </div>
            </div>
          </article>
        </div>
      </section>

      <!-- Bibliografia -->
      <section
        id="bibliografia"
        class="space-y-3 border-t border-border pt-6"
      >
        <h2 class="font-display text-lg font-semibold text-ink">
          Bibliografia completa ({{ data.bibliography.length }})
        </h2>
        <ol class="list-decimal space-y-2 pl-5 text-xs leading-relaxed text-muted">
          <li v-for="bib in data.bibliography" :key="bib.id">
            <span class="font-mono text-[11px] text-ink">[{{ bib.id }}]</span>
            {{ bib.citation }}
            <a
              v-if="bib.url"
              :href="bib.url"
              target="_blank"
              rel="noopener noreferrer"
              class="ml-1 inline-flex items-center gap-0.5 font-medium text-accent hover:underline"
            >
              Abrir fonte <ExternalLink class="h-3 w-3" />
            </a>
          </li>
        </ol>
      </section>
    </template>

    <AppFooter />
  </main>
</template>
