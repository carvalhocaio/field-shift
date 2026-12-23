<script setup lang="ts">
import { ExternalLink, Search } from "lucide-vue-next";
import { formatNumber } from "~/lib/format";
import type { ReferencesData } from "~/types/swath";

const data = ref<ReferencesData | null>(null);
const loading = ref(true);
const error = ref("");
const searchQuery = ref("");
const filterMode = ref<"all" | "sourced" | "estimated" | "divergences">("all");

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

function formatFieldVal(val: unknown): string {
  if (val === null || val === undefined) return "—";
  if (Array.isArray(val)) return val.join(", ");
  if (typeof val === "object") return JSON.stringify(val);
  return String(val);
}
</script>

<template>
  <main class="mx-auto max-w-5xl space-y-8 px-4 py-8 sm:px-6">
    <header class="space-y-2 border-b border-border pb-6">
      <p class="font-mono text-xs uppercase tracking-wider text-accent">
        Transparência científica
      </p>
      <h1 class="font-display text-2xl font-bold tracking-tight text-ink sm:text-3xl">
        Referências, fontes e regras do Swath
      </h1>
      <p class="max-w-2xl text-sm text-muted">
        Cada peso, constante agronômica e parâmetro de cultura utilizado pelo
        motor determinístico de rotação fica auditável aqui.
      </p>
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
      <section class="rounded-lg border border-border bg-surface p-5">
        <div class="flex flex-wrap items-center justify-between gap-2">
          <div>
            <h2 class="font-display text-base font-semibold text-ink">
              Cobertura de fontes no catálogo
            </h2>
            <p class="text-xs text-muted">
              {{ data.coverage.sourced }} de {{ data.coverage.total }} valores
              agronômicos com citação aberta publicada.
            </p>
          </div>
          <span class="font-mono text-xl font-bold text-accent tabular-nums">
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
      <section class="space-y-3">
        <h2 class="font-display text-lg font-semibold text-ink">
          Produtos de satélite e clima
        </h2>
        <div class="grid gap-3 sm:grid-cols-2">
          <div
            v-for="prod in data.products"
            :key="prod.source"
            class="rounded-lg border border-border bg-surface p-4 text-xs"
          >
            <div class="font-semibold text-ink">{{ prod.source }}</div>
            <p class="mt-1 text-muted">{{ prod.measures }}</p>
            <p class="mt-1.5 font-medium text-accent">{{ prod.role }}</p>
          </div>
        </div>
      </section>

      <!-- Regras numéricas -->
      <section class="space-y-3">
        <h2 class="font-display text-lg font-semibold text-ink">
          Constantes do motor de pontuação
        </h2>
        <div class="grid grid-cols-2 gap-2.5 sm:grid-cols-3 md:grid-cols-5">
          <div
            v-for="(val, key) in data.rules"
            :key="key"
            class="rounded-lg border border-border bg-surface p-3"
          >
            <div class="truncate font-mono text-[11px] text-muted">
              {{ key }}
            </div>
            <div class="mt-1 font-mono text-sm font-semibold text-ink tabular-nums">
              {{ formatNumber(val, val % 1 === 0 ? 0 : 2) }}
            </div>
          </div>
        </div>
      </section>

      <!-- Catálogo filtrável -->
      <section class="space-y-4">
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
                class="w-36 bg-transparent text-xs text-ink placeholder:text-muted focus:outline-none"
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
          </div>
        </div>

        <div class="space-y-3">
          <article
            v-for="crop in filteredCrops"
            :key="crop.id"
            class="rounded-lg border border-border bg-surface p-4"
            data-testid="reference-crop-card"
          >
            <div class="flex flex-wrap items-center justify-between gap-2">
              <h3 class="font-display text-base font-semibold text-ink">
                {{ crop.name }}
              </h3>
              <div class="flex gap-1.5">
                <span
                  v-for="slot in crop.slots"
                  :key="slot"
                  class="rounded bg-surface-muted px-2 py-0.5 font-mono text-[10px] text-muted"
                >
                  {{ slot }}
                </span>
              </div>
            </div>

            <div class="mt-3 grid gap-2 sm:grid-cols-2">
              <div
                v-for="(label, fieldKey) in data.field_names"
                :key="fieldKey"
                class="rounded-md border border-border/70 bg-bg/40 p-2.5 text-xs"
              >
                <div class="flex items-center justify-between gap-2">
                  <span class="font-medium text-ink">{{ label }}</span>
                  <span class="font-mono text-ink">
                    {{ formatFieldVal(crop.values[fieldKey]) }}
                  </span>
                </div>
                <div
                  v-if="crop.refs[fieldKey]?.length"
                  class="mt-1.5 space-y-1"
                >
                  <div
                    v-for="(ref, idx) in crop.refs[fieldKey]"
                    :key="idx"
                    class="text-[11px] text-muted"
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
                    <strong class="text-ink">{{ ref.source }}</strong>
                    ({{ ref.where }}): {{ ref.note }}
                  </div>
                </div>
                <div v-else class="mt-1 text-[11px] italic text-warn">
                  Estimativa do projeto (sem fonte publicada ainda)
                </div>
              </div>
            </div>
          </article>
        </div>
      </section>

      <!-- Bibliografia -->
      <section class="space-y-3 border-t border-border pt-6">
        <h2 class="font-display text-lg font-semibold text-ink">
          Bibliografia ({{ data.bibliography.length }})
        </h2>
        <ol class="list-decimal space-y-2 pl-5 text-xs text-muted">
          <li v-for="bib in data.bibliography" :key="bib.id">
            <span class="font-mono text-[11px] text-ink">[{{ bib.id }}]</span>
            {{ bib.citation }}
            <a
              v-if="bib.url"
              :href="bib.url"
              target="_blank"
              rel="noopener noreferrer"
              class="ml-1 inline-flex items-center gap-0.5 text-accent hover:underline"
            >
              Abrir <ExternalLink class="h-3 w-3" />
            </a>
          </li>
        </ol>
      </section>
    </template>
  </main>
</template>
