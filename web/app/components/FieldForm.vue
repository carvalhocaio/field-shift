<script setup lang="ts">
import {
  CheckCircle2,
  ChevronDown,
  Loader2,
  MapPin,
  Sparkles,
  Trash2,
  XCircle,
} from "lucide-vue-next";
import {
  CollapsibleContent,
  CollapsibleRoot,
  CollapsibleTrigger,
} from "reka-ui";
import { GOAL_LABELS, STEP_LABELS, formatNumber } from "~/lib/format";
import { readNdjsonStream } from "~/lib/ndjson";
import type {
  AnalysisPayload,
  AppConfig,
  BoundarySummary,
  FarmerPricePayload,
  FieldFormPayload,
  NematodePayload,
  Priorities,
  RelatorioStreamEvent,
} from "~/types/swath";

const props = defineProps<{
  config: AppConfig;
  ring: [number, number][] | null;
  boundarySummary: BoundarySummary | null;
  boundaryError: string | null;
  selectedPoint: { latitude: number; longitude: number } | null;
}>();

const emit = defineEmits<{
  "load-demo": [];
  "clear-boundary": [];
  completed: [payload: { relatorio: string; analise: AnalysisPayload }];
}>();

const nome = ref("");
const latitude = ref<number | null>(null);
const longitude = ref<number | null>(null);
const verao = ref("");
const safrinha = ref("");
const entressafra = ref("");
const gado = ref(false);
const excluidas = ref<string[]>([]);
const observacoes = ref("");

const prioridades = reactive<Priorities>({
  renda: 0.7,
  agua: 0.5,
  solo: 0.5,
  pragas: 0.3,
  nitrogenio: 0.3,
  forragem: 0.0,
});

const soil = reactive({
  clay_pct: null as number | null,
  organic_matter_pct: null as number | null,
  ph: null as number | null,
  base_saturation_pct: null as number | null,
  p_mg_dm3: null as number | null,
  k_mg_dm3: null as number | null,
});

const NEMATODE_SPECIES = [
  { id: "pratylenchus_brachyurus", label: "Lesões (Pratylenchus brachyurus)" },
  { id: "heterodera_glycines", label: "Cisto (Heterodera glycines)" },
  { id: "meloidogyne", label: "Galhas (Meloidogyne)" },
  { id: "rotylenchulus_reniformis", label: "Reniforme (Rotylenchulus)" },
] as const;

const nematodeInputs = reactive<
  Record<string, { roots: number | null; soil: number | null }>
>(
  Object.fromEntries(
    NEMATODE_SPECIES.map((s) => [s.id, { roots: null, soil: null }])
  )
);

const priceInputs = reactive<
  Record<string, { price: number | null; unit: string }>
>({});

const advancedOpen = ref(false);
const submitting = ref(false);
const errorMessage = ref("");
const activeSteps = ref<{ id: string; label: string; done: boolean }[]>([]);
let abortController: AbortController | null = null;

watch(
  () => props.selectedPoint,
  (point) => {
    if (point && !props.ring) {
      latitude.value = point.latitude;
      longitude.value = point.longitude;
    }
  }
);

const allCrops = computed(() => {
  const map = new Map<string, string>();
  for (const slot of ["verao", "safrinha", "entressafra"] as const) {
    for (const crop of props.config?.culturas?.[slot] ?? []) {
      map.set(crop.id, crop.nome);
    }
  }
  return Array.from(map.entries()).map(([id, nome]) => ({ id, nome }));
});

const chosenPricedCrops = computed(() => {
  const ids = [verao.value, safrinha.value].filter(Boolean);
  const nameMap = new Map(allCrops.value.map((c) => [c.id, c.nome]));
  return Array.from(new Set(ids)).map((id) => {
    if (!priceInputs[id]) {
      priceInputs[id] = {
        price: null,
        unit: id.startsWith("algodao") ? "arroba de pluma" : "saca de 60 kg",
      };
    }
    return { id, nome: nameMap.get(id) ?? id };
  });
});

function applyPreset(preset: "balanced" | "income" | "soil") {
  if (preset === "balanced") {
    Object.assign(prioridades, {
      renda: 0.7,
      agua: 0.5,
      solo: 0.5,
      pragas: 0.3,
      nitrogenio: 0.3,
      forragem: 0.0,
    });
  } else if (preset === "income") {
    Object.assign(prioridades, {
      renda: 1.0,
      agua: 0.5,
      solo: 0.4,
      pragas: 0.3,
      nitrogenio: 0.2,
      forragem: 0.0,
    });
  } else {
    Object.assign(prioridades, {
      renda: 0.5,
      agua: 0.6,
      solo: 0.9,
      pragas: 0.9,
      nitrogenio: 0.6,
      forragem: 0.0,
    });
  }
}

function toggleExcluded(cropId: string) {
  const idx = excluidas.value.indexOf(cropId);
  if (idx >= 0) {
    excluidas.value.splice(idx, 1);
  } else {
    excluidas.value.push(cropId);
  }
}

function fillDemo() {
  const demo = props.config.demo_field;
  nome.value = demo.nome;
  verao.value = demo.rotacao.verao ?? "soja";
  safrinha.value = demo.rotacao.safrinha ?? "milho_safrinha";
  entressafra.value = demo.rotacao.entressafra ?? "";
  Object.assign(prioridades, {
    renda: 0.5,
    agua: 0.5,
    solo: 0.9,
    pragas: 0.8,
    nitrogenio: 0.3,
    forragem: 0.0,
    ...demo.prioridades,
  });
  excluidas.value = [...demo.excluidas];
  errorMessage.value = "";
  emit("load-demo");
}

function validate(): string | null {
  if (!props.ring && (latitude.value === null || longitude.value === null)) {
    return "Desenhe o talhão no mapa, clique em um ponto ou informe latitude e longitude.";
  }
  if (!verao.value) {
    return "Escolha a cultura principal de verão.";
  }
  return null;
}

function buildPayload(): FieldFormPayload {
  const precos: FarmerPricePayload[] = [];
  for (const crop of chosenPricedCrops.value) {
    const entry = priceInputs[crop.id];
    if (entry && entry.price !== null && Number.isFinite(entry.price)) {
      precos.push({ crop: crop.id, price_r: entry.price, unit: entry.unit });
    }
  }

  const nematoides: NematodePayload[] = [];
  for (const sp of NEMATODE_SPECIES) {
    const entry = nematodeInputs[sp.id];
    if (
      entry &&
      ((entry.roots !== null && Number.isFinite(entry.roots)) ||
        (entry.soil !== null && Number.isFinite(entry.soil)))
    ) {
      nematoides.push({
        species: sp.id,
        roots_per_10g: entry.roots,
        soil_per_200cm3: entry.soil,
      });
    }
  }

  const payload: FieldFormPayload = {
    nome: nome.value.trim() || "Talhão",
    rotacao: {
      verao: verao.value || null,
      safrinha: safrinha.value || null,
      entressafra: entressafra.value || null,
    },
    prioridades: { ...prioridades },
    gado: gado.value,
    excluidas: [...excluidas.value],
    precos,
    nematoides,
    observacoes: observacoes.value.trim(),
  };

  if (Object.values(soil).some((v) => v !== null && Number.isFinite(v))) {
    payload.analise_solo = { ...soil };
  }

  if (props.ring) {
    payload.contorno = props.ring;
  } else {
    payload.latitude = latitude.value;
    payload.longitude = longitude.value;
  }

  return payload;
}

function cancelRun() {
  abortController?.abort();
}

async function handleSubmit() {
  const problem = validate();
  if (problem) {
    errorMessage.value = problem;
    return;
  }

  errorMessage.value = "";
  submitting.value = true;
  activeSteps.value = [];
  abortController = new AbortController();

  let result: { relatorio: string; analise: AnalysisPayload } | null = null;
  let failure: string | null = null;

  try {
    const response = await fetch("/api/relatorio?stream=1", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        Accept: "application/x-ndjson",
      },
      body: JSON.stringify(buildPayload()),
      signal: abortController.signal,
    });

    if (!response.ok) {
      const data = (await response.json().catch(() => ({}))) as {
        error?: string;
      };
      throw new Error(data.error || `O servidor respondeu ${response.status}.`);
    }

    await readNdjsonStream<RelatorioStreamEvent>(response, (event) => {
      if ("etapa" in event) {
        if (!activeSteps.value.some((s) => s.id === event.etapa)) {
          if (event.etapa === "rotations") {
            activeSteps.value = activeSteps.value.map((s) => ({
              ...s,
              done: true,
            }));
          }
          activeSteps.value.push({
            id: event.etapa,
            label: STEP_LABELS[event.etapa] ?? event.etapa,
            done: false,
          });
        }
      } else if ("relatorio" in event) {
        activeSteps.value = activeSteps.value.map((s) => ({
          ...s,
          done: true,
        }));
        result = { relatorio: event.relatorio, analise: event.analise };
      } else if ("erro" in event) {
        failure = event.erro;
      }
    });

    if (failure) {
      errorMessage.value = failure;
    } else if (result) {
      emit("completed", result);
    } else {
      errorMessage.value = "A análise terminou sem retornar relatório.";
    }
  } catch (error) {
    if (error instanceof DOMException && error.name === "AbortError") {
      errorMessage.value = "Análise cancelada.";
    } else {
      errorMessage.value =
        error instanceof Error ? error.message : "Erro ao gerar análise.";
    }
  } finally {
    submitting.value = false;
    abortController = null;
  }
}
</script>

<template>
  <form class="space-y-4" novalidate @submit.prevent="handleSubmit">
    <!-- 1-click demo banner -->
    <div
      class="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-accent/30 bg-accent-soft/60 px-3 py-2.5"
    >
      <div class="min-w-0 flex-1">
        <p class="text-xs font-semibold text-ink">
          Quer testar rápido sem desenhar?
        </p>
        <p class="text-[11px] text-muted">
          Carrega o talhão exemplo de Lucas do Rio Verde (MT) direto no mapa.
        </p>
      </div>
      <button
        type="button"
        class="inline-flex items-center gap-1.5 rounded-md bg-accent px-2.5 py-1.5 text-xs font-medium text-white transition-colors hover:bg-accent-hover"
        data-testid="load-demo-btn"
        @click="fillDemo"
      >
        <Sparkles class="h-3.5 w-3.5" />
        Carregar exemplo
      </button>
    </div>

    <!-- Talhão / Localização -->
    <fieldset class="space-y-3 rounded-lg border border-border bg-surface p-3.5">
      <legend class="px-1 font-display text-xs font-semibold uppercase tracking-wider text-muted">
        Talhão e localização
      </legend>

      <label class="block space-y-1 text-xs">
        <span class="font-medium text-ink">Nome do talhão</span>
        <input
          v-model="nome"
          type="text"
          maxlength="80"
          placeholder="Ex.: Talhão 7 — Pivô Norte"
          class="w-full rounded-md border border-border bg-bg/50 px-2.5 py-1.5 text-sm text-ink placeholder:text-muted focus:border-accent focus:outline-none"
        />
      </label>

      <div
        v-if="ring && boundarySummary"
        class="space-y-1.5 rounded-md border border-accent/30 bg-accent-soft/40 p-2.5 text-xs"
        data-testid="boundary-summary"
      >
        <div class="flex items-center justify-between gap-2">
          <span class="font-medium text-ink">
            Contorno no mapa:
            <strong class="font-mono">
              {{ formatNumber(boundarySummary.area_ha, 1) }} ha
            </strong>
            ·
            {{
              boundarySummary.pixels
                ? `${boundarySummary.pixels} pixels MODIS`
                : "sem pixel inteiro dentro"
            }}
          </span>
          <button
            type="button"
            class="inline-flex items-center gap-1 rounded px-1.5 py-0.5 text-[11px] font-medium text-danger hover:bg-danger-soft"
            @click="emit('clear-boundary')"
          >
            <Trash2 class="h-3 w-3" />
            Limpar
          </button>
        </div>
        <p
          v-for="(warn, idx) in boundarySummary.warnings"
          :key="idx"
          class="text-[11px] text-warn"
        >
          {{ warn }}
        </p>
      </div>

      <div v-else class="space-y-2">
        <div
          v-if="boundaryError"
          class="rounded-md border border-danger/30 bg-danger-soft px-2.5 py-1.5 text-xs text-danger"
        >
          {{ boundaryError }}
        </div>
        <div class="grid grid-cols-2 gap-2">
          <label class="block space-y-1 text-xs">
            <span class="font-medium text-ink">Latitude</span>
            <input
              v-model.number="latitude"
              type="number"
              step="any"
              min="-90"
              max="90"
              placeholder="-12.80"
              class="w-full rounded-md border border-border bg-bg/50 px-2.5 py-1.5 font-mono text-xs text-ink focus:border-accent focus:outline-none"
              data-testid="input-lat"
            />
          </label>
          <label class="block space-y-1 text-xs">
            <span class="font-medium text-ink">Longitude</span>
            <input
              v-model.number="longitude"
              type="number"
              step="any"
              min="-180"
              max="180"
              placeholder="-56.20"
              class="w-full rounded-md border border-border bg-bg/50 px-2.5 py-1.5 font-mono text-xs text-ink focus:border-accent focus:outline-none"
              data-testid="input-lon"
            />
          </label>
        </div>
        <p class="flex items-center gap-1.5 text-[11px] text-muted">
          <MapPin class="h-3.5 w-3.5 shrink-0 text-accent" />
          Desenhe o contorno na barra do mapa, busque o município ou clique no mapa para marcar um ponto.
        </p>
      </div>
    </fieldset>

    <!-- Rotação atual -->
    <fieldset class="space-y-2.5 rounded-lg border border-border bg-surface p-3.5">
      <legend class="px-1 font-display text-xs font-semibold uppercase tracking-wider text-muted">
        O que planta hoje
      </legend>

      <label class="block space-y-1 text-xs">
        <span class="font-medium text-ink">No verão (chuvas) *</span>
        <select
          v-model="verao"
          required
          class="w-full rounded-md border border-border bg-bg/50 px-2.5 py-1.5 text-sm text-ink focus:border-accent focus:outline-none"
          data-testid="select-verao"
        >
          <option value="">Escolha a cultura</option>
          <option
            v-for="crop in config.culturas.verao"
            :key="crop.id"
            :value="crop.id"
          >
            {{ crop.nome }}
          </option>
        </select>
      </label>

      <div class="grid grid-cols-1 gap-2 sm:grid-cols-2">
        <label class="block space-y-1 text-xs">
          <span class="font-medium text-ink">Na safrinha</span>
          <select
            v-model="safrinha"
            class="w-full rounded-md border border-border bg-bg/50 px-2.5 py-1.5 text-xs text-ink focus:border-accent focus:outline-none"
          >
            <option value="">Pousio (nada plantado)</option>
            <option
              v-for="crop in config.culturas.safrinha"
              :key="crop.id"
              :value="crop.id"
            >
              {{ crop.nome }}
            </option>
          </select>
        </label>

        <label class="block space-y-1 text-xs">
          <span class="font-medium text-ink">Na entressafra</span>
          <select
            v-model="entressafra"
            class="w-full rounded-md border border-border bg-bg/50 px-2.5 py-1.5 text-xs text-ink focus:border-accent focus:outline-none"
          >
            <option value="">Pousio (nada plantado)</option>
            <option
              v-for="crop in config.culturas.entressafra"
              :key="crop.id"
              :value="crop.id"
            >
              {{ crop.nome }}
            </option>
          </select>
        </label>
      </div>
    </fieldset>

    <!-- Prioridades -->
    <fieldset class="space-y-2.5 rounded-lg border border-border bg-surface p-3.5">
      <legend class="px-1 font-display text-xs font-semibold uppercase tracking-wider text-muted">
        Prioridades (0 a 1)
      </legend>

      <div class="flex flex-wrap gap-1.5">
        <button
          type="button"
          class="rounded-full border border-border bg-surface-muted px-2.5 py-0.5 text-[11px] font-medium text-ink hover:border-accent hover:text-accent"
          @click="applyPreset('balanced')"
        >
          Equilibrado
        </button>
        <button
          type="button"
          class="rounded-full border border-border bg-surface-muted px-2.5 py-0.5 text-[11px] font-medium text-ink hover:border-accent hover:text-accent"
          @click="applyPreset('income')"
        >
          Foco em renda
        </button>
        <button
          type="button"
          class="rounded-full border border-border bg-surface-muted px-2.5 py-0.5 text-[11px] font-medium text-ink hover:border-accent hover:text-accent"
          @click="applyPreset('soil')"
        >
          Solo & nematoides
        </button>
      </div>

      <div class="space-y-2 pt-1">
        <div
          v-for="(label, key) in GOAL_LABELS"
          :key="key"
          class="grid grid-cols-[100px_1fr_36px] items-center gap-2 text-xs"
        >
          <label :for="`w-${key}`" class="font-medium text-ink">
            {{ label }}
          </label>
          <input
            :id="`w-${key}`"
            v-model.number="prioridades[key as keyof Priorities]"
            type="range"
            min="0"
            max="1"
            step="0.1"
            class="accent-accent"
          />
          <output class="text-right font-mono text-xs text-muted tabular-nums">
            {{ formatNumber(prioridades[key as keyof Priorities], 1) }}
          </output>
        </div>
      </div>
    </fieldset>

    <!-- Restrições -->
    <fieldset class="space-y-2.5 rounded-lg border border-border bg-surface p-3.5">
      <legend class="px-1 font-display text-xs font-semibold uppercase tracking-wider text-muted">
        Restrições
      </legend>

      <label class="flex items-center gap-2 text-xs text-ink">
        <input
          v-model="gado"
          type="checkbox"
          class="h-4 w-4 rounded border-border accent-accent"
        />
        Tenho gado (integração lavoura-pecuária)
      </label>

      <div class="space-y-1.5">
        <span class="block text-[11px] text-muted">
          Culturas que não posso ou não quero plantar:
        </span>
        <div class="flex flex-wrap gap-1.5">
          <button
            v-for="crop in allCrops"
            :key="crop.id"
            type="button"
            class="rounded-full border px-2.5 py-1 text-[11px] transition-colors"
            :class="
              excluidas.includes(crop.id)
                ? 'border-danger/50 bg-danger-soft font-medium text-danger'
                : 'border-border bg-surface-muted/60 text-muted hover:text-ink'
            "
            @click="toggleExcluded(crop.id)"
          >
            {{ excluidas.includes(crop.id) ? `✕ ${crop.nome}` : crop.nome }}
          </button>
        </div>
      </div>
    </fieldset>

    <!-- Opcionais (reka-ui Collapsible) -->
    <CollapsibleRoot
      v-model:open="advancedOpen"
      class="rounded-lg border border-border bg-surface"
    >
      <CollapsibleTrigger
        class="flex w-full items-center justify-between px-3.5 py-2.5 text-left text-xs font-semibold text-ink hover:bg-surface-muted/50"
      >
        <span>Preços, análise de solo e laudo de nematoides (opcional)</span>
        <ChevronDown
          class="h-4 w-4 text-muted transition-transform"
          :class="advancedOpen ? 'rotate-180' : ''"
        />
      </CollapsibleTrigger>

      <CollapsibleContent class="space-y-4 border-t border-border p-3.5 text-xs">
        <!-- Preços -->
        <div class="space-y-2">
          <p class="font-semibold text-ink">Preço que você recebe</p>
          <p class="text-[11px] text-muted">
            Sem preço informado, o cálculo usa a média da CONAB ou do IBGE.
          </p>
          <div
            v-for="crop in chosenPricedCrops"
            :key="crop.id"
            class="grid grid-cols-2 gap-2"
          >
            <label class="block space-y-1">
              <span class="text-muted">{{ crop.nome }}</span>
              <input
                v-model.number="priceInputs[crop.id]!.price"
                type="number"
                min="0"
                step="any"
                placeholder="Ex.: 120"
                class="w-full rounded-md border border-border bg-bg/50 px-2 py-1 font-mono text-xs text-ink focus:border-accent focus:outline-none"
              />
            </label>
            <label class="block space-y-1">
              <span class="text-muted">Unidade</span>
              <select
                v-model="priceInputs[crop.id]!.unit"
                class="w-full rounded-md border border-border bg-bg/50 px-2 py-1 text-xs text-ink focus:border-accent focus:outline-none"
              >
                <option value="saca de 60 kg">R$ / saca 60 kg</option>
                <option value="arroba de pluma">R$ / arroba pluma</option>
                <option value="tonelada">R$ / tonelada</option>
              </select>
            </label>
          </div>
          <p v-if="!chosenPricedCrops.length" class="text-[11px] text-muted">
            Escolha a cultura de verão ou safrinha para informar preços.
          </p>
        </div>

        <!-- Solo -->
        <div class="space-y-2 border-t border-border/70 pt-3">
          <p class="font-semibold text-ink">Análise de solo (0–20 cm)</p>
          <div class="grid grid-cols-3 gap-2">
            <label class="space-y-1">
              <span class="text-[11px] text-muted">Argila (%)</span>
              <input
                v-model.number="soil.clay_pct"
                type="number"
                step="any"
                min="0"
                max="100"
                class="w-full rounded-md border border-border bg-bg/50 px-2 py-1 font-mono text-xs"
              />
            </label>
            <label class="space-y-1">
              <span class="text-[11px] text-muted">MO (%)</span>
              <input
                v-model.number="soil.organic_matter_pct"
                type="number"
                step="any"
                min="0"
                max="100"
                class="w-full rounded-md border border-border bg-bg/50 px-2 py-1 font-mono text-xs"
              />
            </label>
            <label class="space-y-1">
              <span class="text-[11px] text-muted">pH</span>
              <input
                v-model.number="soil.ph"
                type="number"
                step="any"
                min="2"
                max="10"
                class="w-full rounded-md border border-border bg-bg/50 px-2 py-1 font-mono text-xs"
              />
            </label>
            <label class="space-y-1">
              <span class="text-[11px] text-muted">V (%)</span>
              <input
                v-model.number="soil.base_saturation_pct"
                type="number"
                step="any"
                min="0"
                max="100"
                class="w-full rounded-md border border-border bg-bg/50 px-2 py-1 font-mono text-xs"
              />
            </label>
            <label class="space-y-1">
              <span class="text-[11px] text-muted">P (mg/dm³)</span>
              <input
                v-model.number="soil.p_mg_dm3"
                type="number"
                step="any"
                min="0"
                class="w-full rounded-md border border-border bg-bg/50 px-2 py-1 font-mono text-xs"
              />
            </label>
            <label class="space-y-1">
              <span class="text-[11px] text-muted">K (mg/dm³)</span>
              <input
                v-model.number="soil.k_mg_dm3"
                type="number"
                step="any"
                min="0"
                class="w-full rounded-md border border-border bg-bg/50 px-2 py-1 font-mono text-xs"
              />
            </label>
          </div>
          <p class="text-[11px] text-muted">
            MO em g/dm³: divida por 10. K em cmolc/dm³: multiplique por 391.
          </p>
        </div>

        <!-- Nematoides -->
        <div class="space-y-2 border-t border-border/70 pt-3">
          <p class="font-semibold text-ink">Laudo nematológico</p>
          <div
            v-for="sp in NEMATODE_SPECIES"
            :key="sp.id"
            class="space-y-1 rounded border border-border/60 bg-bg/40 p-2"
          >
            <span class="block font-medium text-ink">{{ sp.label }}</span>
            <div class="grid grid-cols-2 gap-2">
              <label class="space-y-0.5">
                <span class="text-[11px] text-muted">por 10 g raízes</span>
                <input
                  v-model.number="nematodeInputs[sp.id]!.roots"
                  type="number"
                  min="0"
                  step="any"
                  class="w-full rounded border border-border bg-surface px-2 py-1 font-mono text-xs"
                />
              </label>
              <label class="space-y-0.5">
                <span class="text-[11px] text-muted">por 200 cm³ solo</span>
                <input
                  v-model.number="nematodeInputs[sp.id]!.soil"
                  type="number"
                  min="0"
                  step="any"
                  class="w-full rounded border border-border bg-surface px-2 py-1 font-mono text-xs"
                />
              </label>
            </div>
          </div>
        </div>

        <!-- Observações -->
        <div class="space-y-1 border-t border-border/70 pt-3">
          <label class="block space-y-1">
            <span class="font-semibold text-ink">Observações</span>
            <textarea
              v-model="observacoes"
              rows="2"
              maxlength="2000"
              placeholder="Algo relevante sobre histórico ou manejo do talhão"
              class="w-full rounded-md border border-border bg-bg/50 px-2.5 py-1.5 text-xs text-ink focus:border-accent focus:outline-none"
            />
          </label>
        </div>
      </CollapsibleContent>
    </CollapsibleRoot>

    <div
      v-if="!config.earthdata"
      class="rounded-md border border-warn/30 bg-warn-soft/70 px-3 py-2 text-[11px] text-ink"
    >
      Sem <code>EARTHDATA_TOKEN</code> no servidor, a chuva de pontos inéditos
      vem apenas do NASA POWER (~50 km), e SMAP, HLS e GRACE-FO só entram se já
      estiverem em cache.
    </div>

    <div
      v-if="errorMessage"
      role="alert"
      class="rounded-md border border-danger/40 bg-danger-soft px-3 py-2 text-xs text-danger"
    >
      {{ errorMessage }}
    </div>

    <!-- Timeline NDJSON ao vivo -->
    <ol
      v-if="activeSteps.length"
      class="space-y-1.5 rounded-lg border border-border bg-surface p-3 text-xs"
      data-testid="analysis-timeline"
    >
      <li
        v-for="step in activeSteps"
        :key="step.id"
        class="flex items-center gap-2"
      >
        <CheckCircle2
          v-if="step.done || !submitting"
          class="h-3.5 w-3.5 shrink-0 text-accent"
        />
        <Loader2
          v-else
          class="h-3.5 w-3.5 shrink-0 animate-spin text-accent"
        />
        <span :class="step.done ? 'text-muted' : 'font-medium text-ink'">
          {{ step.label }}
        </span>
      </li>
    </ol>

    <div class="flex items-center gap-2">
      <button
        type="submit"
        :disabled="submitting"
        class="inline-flex flex-1 items-center justify-center gap-2 rounded-md bg-accent px-4 py-2 text-sm font-medium text-white transition-colors hover:bg-accent-hover disabled:cursor-not-allowed disabled:opacity-60"
        data-testid="submit-form-btn"
      >
        <Loader2 v-if="submitting" class="h-4 w-4 animate-spin" />
        {{ submitting ? "Analisando talhão..." : "Comparar rotações" }}
      </button>

      <button
        v-if="submitting"
        type="button"
        class="inline-flex items-center gap-1 rounded-md border border-border bg-surface px-3 py-2 text-xs font-medium text-muted hover:text-ink"
        @click="cancelRun"
      >
        <XCircle class="h-3.5 w-3.5" />
        Cancelar
      </button>
    </div>
  </form>
</template>
