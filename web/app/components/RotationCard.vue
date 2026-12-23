<script setup lang="ts">
import { computed, ref } from "vue";
import { ChevronDown, ChevronUp } from "lucide-vue-next";
import {
  GOAL_LABELS,
  formatNumber,
  formatReais,
  formatSigned,
  formatSignedReais,
  monthName,
} from "~/lib/format";
import type { RotationAssessment, TwoYearAssessment } from "~/types/swath";

const props = defineProps<{
  assessment: RotationAssessment | TwoYearAssessment;
  badge: string;
  isCurrent?: boolean;
}>();

const showDetails = ref(false);

const scoreEntries = computed(() =>
  Object.entries(props.assessment.scores).map(([key, value]) => ({
    key,
    label: GOAL_LABELS[key] ?? key,
    value,
    pct: Math.round(Math.max(0, Math.min(1, value)) * 100),
    delta: props.assessment.versus_current?.[key] ?? null,
  }))
);

const totalDelta = computed(() => props.assessment.versus_current?.total ?? null);

const coveredSummary = computed(() => {
  if ("covered_months" in props.assessment) {
    return props.assessment.covered_months.map(monthName).join(", ");
  }
  return null;
});
</script>

<template>
  <article
    class="rounded-lg border p-3.5 transition-colors"
    :class="
      isCurrent
        ? 'border-border bg-surface-muted/50'
        : 'border-border bg-surface'
    "
    :data-testid="isCurrent ? 'rotation-card-current' : 'rotation-card-alt'"
  >
    <div class="flex flex-wrap items-start justify-between gap-2">
      <div class="min-w-0 flex-1">
        <div class="flex flex-wrap items-center gap-1.5">
          <span
            class="rounded px-1.5 py-0.5 font-mono text-[10px] font-semibold uppercase tracking-wide"
            :class="
              isCurrent
                ? 'bg-surface-muted text-muted border border-border'
                : 'bg-accent-soft text-accent'
            "
          >
            {{ badge }}
          </span>
          <span
            v-if="totalDelta !== null && !isCurrent"
            class="rounded px-1.5 py-0.5 font-mono text-[11px] font-medium tabular-nums"
            :class="
              totalDelta >= 0
                ? 'bg-accent-soft text-accent'
                : 'bg-danger-soft text-danger'
            "
          >
            {{ formatSigned(totalDelta, 2) }} pts
          </span>
          <span
            class="rounded border border-border px-1.5 py-0.5 font-mono text-[10px] text-muted tabular-nums"
          >
            Viabilidade {{ formatNumber(assessment.viability * 100, 0) }}%
          </span>
        </div>

        <h3 class="mt-1.5 font-display text-sm font-semibold text-ink">
          {{ assessment.label }}
        </h3>
      </div>

      <div class="text-right">
        <div class="font-mono text-lg font-semibold leading-none text-ink tabular-nums">
          {{ formatNumber(assessment.total, 2) }}
        </div>
        <div class="mt-0.5 text-[10px] uppercase tracking-wider text-muted">
          Nota geral
        </div>
      </div>
    </div>

    <div
      v-if="assessment.margin_r_ha !== null && assessment.margin_r_ha !== undefined"
      class="mt-2.5 flex flex-wrap items-center gap-2 rounded-md border border-border/70 bg-surface-muted/40 px-2.5 py-1.5 text-xs"
    >
      <span class="text-muted">Margem variável:</span>
      <span class="font-mono font-semibold text-ink tabular-nums">
        {{ formatReais(assessment.margin_r_ha) }}/ha/ano
      </span>
      <span
        v-if="
          assessment.margin_versus_current_r_ha !== null &&
          assessment.margin_versus_current_r_ha !== undefined &&
          !isCurrent
        "
        class="font-mono text-[11px] font-medium tabular-nums"
        :class="
          assessment.margin_versus_current_r_ha >= 0
            ? 'text-accent'
            : 'text-danger'
        "
      >
        ({{ formatSignedReais(assessment.margin_versus_current_r_ha) }}/ha)
      </span>
    </div>

    <div class="mt-3 grid grid-cols-2 gap-x-4 gap-y-2 sm:grid-cols-3">
      <div v-for="entry in scoreEntries" :key="entry.key" class="space-y-1">
        <div class="flex items-center justify-between text-[11px]">
          <span class="text-muted">{{ entry.label }}</span>
          <span class="font-mono font-medium text-ink tabular-nums">
            {{ formatNumber(entry.value, 2) }}
          </span>
        </div>
        <div class="h-1.5 overflow-hidden rounded-full bg-surface-muted">
          <div
            class="h-full rounded-full transition-all"
            :class="isCurrent ? 'bg-muted/70' : 'bg-accent'"
            :style="{ width: `${entry.pct}%` }"
          />
        </div>
      </div>
    </div>

    <div v-if="coveredSummary" class="mt-2.5 text-[11px] text-muted">
      Meses cobertos: <span class="text-ink">{{ coveredSummary }}</span>
    </div>

    <div
      v-if="assessment.evidence.length || assessment.risks.length"
      class="mt-2.5 border-t border-border/60 pt-2"
    >
      <button
        type="button"
        class="inline-flex items-center gap-1 text-xs font-medium text-accent hover:underline"
        @click="showDetails = !showDetails"
      >
        <ChevronUp v-if="showDetails" class="h-3.5 w-3.5" />
        <ChevronDown v-else class="h-3.5 w-3.5" />
        {{ showDetails ? "Ocultar evidências e riscos" : "Ver evidências e riscos" }}
      </button>

      <div v-if="showDetails" class="mt-2 space-y-2 text-xs">
        <div v-if="assessment.evidence.length">
          <p class="font-medium text-ink">Evidências:</p>
          <ul class="mt-1 list-disc space-y-0.5 pl-4 text-muted">
            <li v-for="(line, idx) in assessment.evidence" :key="idx">
              {{ line }}
            </li>
          </ul>
        </div>
        <div v-if="assessment.risks.length">
          <p class="font-medium text-warn">Riscos e atenção:</p>
          <ul class="mt-1 list-disc space-y-0.5 pl-4 text-muted">
            <li v-for="(line, idx) in assessment.risks" :key="idx">
              {{ line }}
            </li>
          </ul>
        </div>
      </div>
    </div>
  </article>
</template>
