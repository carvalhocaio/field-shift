<script setup lang="ts">
import { TabsContent, TabsList, TabsRoot, TabsTrigger } from "reka-ui";
import ChatPanel from "~/components/ChatPanel.vue";
import FieldForm from "~/components/FieldForm.vue";
import MapCanvas from "~/components/MapCanvas.client.vue";
import MunicipalitySearch from "~/components/MunicipalitySearch.vue";
import ReportView from "~/components/ReportView.vue";
import { useSwathConfig } from "~/composables/useSwathConfig";
import type { AnalysisPayload, BoundarySummary } from "~/types/swath";

const REPORT_KEY = "swath-relatorio-v2";
const TAB_KEY = "swath-aba";

const { config, loadConfig } = useSwathConfig();

const activeTab = ref<"form" | "chat">("form");
const expandedReport = ref(false);

const mapRef = ref<{
  focusPoint: (lat: number, lon: number, zoom?: number, placePin?: boolean) => void;
  loadPolygon: (ring: [number, number][]) => Promise<void>;
  clearBoundary: () => void;
  invalidateSize: () => void;
} | null>(null);

const ring = ref<[number, number][] | null>(null);
const boundarySummary = ref<BoundarySummary | null>(null);
const boundaryError = ref<string | null>(null);
const selectedPoint = ref<{ latitude: number; longitude: number } | null>(null);

const report = ref<{ relatorio: string; analise: AnalysisPayload | null } | null>(
  null
);

onMounted(async () => {
  await loadConfig();
  try {
    const savedTab = localStorage.getItem(TAB_KEY);
    if (savedTab === "chat" && config.value.conversa) {
      activeTab.value = "chat";
    }
    const savedReport = localStorage.getItem(REPORT_KEY);
    if (savedReport) {
      const parsed = JSON.parse(savedReport) as {
        relatorio?: string;
        analise?: AnalysisPayload | null;
      };
      if (typeof parsed.relatorio === "string" && parsed.relatorio) {
        report.value = {
          relatorio: parsed.relatorio,
          analise: parsed.analise ?? null,
        };
      }
    }
  } catch {
    // ignore invalid localStorage
  }
});

watch(activeTab, (tab) => {
  try {
    localStorage.setItem(TAB_KEY, tab);
  } catch {
    // ignore
  }
});

watch(expandedReport, () => {
  nextTick(() => {
    setTimeout(() => mapRef.value?.invalidateSize(), 150);
  });
});

function handleBoundaryChanged(payload: {
  ring: [number, number][];
  summary: BoundarySummary;
}) {
  ring.value = payload.ring;
  boundarySummary.value = payload.summary;
  boundaryError.value = null;
}

function handleBoundaryCleared() {
  ring.value = null;
  boundarySummary.value = null;
  boundaryError.value = null;
}

function handleBoundaryError(message: string) {
  ring.value = null;
  boundarySummary.value = null;
  boundaryError.value = message;
}

function handlePointSelected(point: { latitude: number; longitude: number }) {
  selectedPoint.value = point;
}

function handleMunicipalitySelect(item: {
  name: string;
  latitude: number;
  longitude: number;
}) {
  selectedPoint.value = {
    latitude: item.latitude,
    longitude: item.longitude,
  };
  mapRef.value?.focusPoint(item.latitude, item.longitude, 13, true);
}

async function handleLoadDemo() {
  await mapRef.value?.loadPolygon(config.value.demo_field.contorno);
}

function handleClearBoundary() {
  mapRef.value?.clearBoundary();
}

function handleCompleted(payload: {
  relatorio: string;
  analise: AnalysisPayload;
}) {
  report.value = payload;
  try {
    localStorage.setItem(REPORT_KEY, JSON.stringify(payload));
  } catch {
    // ignore quota errors
  }
}

function handleBackToForm() {
  report.value = null;
  expandedReport.value = false;
  try {
    localStorage.removeItem(REPORT_KEY);
  } catch {
    // ignore
  }
}
</script>

<template>
  <main class="lg:flex lg:h-[calc(100vh-3.5rem)] lg:overflow-hidden">
    <!-- Map Column -->
    <section
      class="no-print relative h-[44vh] w-full border-b border-border lg:h-full lg:border-b-0 lg:border-r"
      :class="expandedReport ? 'lg:hidden' : 'lg:flex-1'"
    >
      <ClientOnly>
        <MapCanvas
          ref="mapRef"
          @boundary-changed="handleBoundaryChanged"
          @boundary-error="handleBoundaryError"
          @boundary-cleared="handleBoundaryCleared"
          @point-selected="handlePointSelected"
        />
        <template #fallback>
          <div
            class="flex h-full w-full items-center justify-center bg-surface-muted text-xs text-muted"
          >
            Carregando mapa orbital...
          </div>
        </template>
      </ClientOnly>

      <div class="pointer-events-none absolute left-14 right-14 top-3 z-[400] flex justify-center">
        <div class="pointer-events-auto w-full max-w-sm">
          <MunicipalitySearch @select="handleMunicipalitySelect" />
        </div>
      </div>
    </section>

    <!-- Right Panel -->
    <aside
      class="flex flex-col bg-bg lg:h-full lg:min-h-0"
      :class="
        expandedReport
          ? 'mx-auto w-full max-w-5xl'
          : 'w-full lg:w-[480px] xl:w-[540px]'
      "
    >
      <TabsRoot v-model="activeTab" class="flex min-h-0 flex-1 flex-col">
        <TabsList
          class="no-print flex shrink-0 gap-1 border-b border-border bg-surface px-4 pt-2"
          aria-label="Modo de análise"
        >
          <TabsTrigger
            value="form"
            class="rounded-t-md border border-b-0 px-3.5 py-2 text-xs font-semibold transition-colors data-[state=active]:border-border data-[state=active]:bg-bg data-[state=active]:text-ink data-[state=inactive]:border-transparent data-[state=inactive]:text-muted"
            data-testid="tab-form"
          >
            Formulário
          </TabsTrigger>
          <TabsTrigger
            value="chat"
            class="rounded-t-md border border-b-0 px-3.5 py-2 text-xs font-semibold transition-colors data-[state=active]:border-border data-[state=active]:bg-bg data-[state=active]:text-ink data-[state=inactive]:border-transparent data-[state=inactive]:text-muted"
            data-testid="tab-chat"
          >
            Conversa
            <span
              v-if="!config.conversa"
              class="ml-1 rounded bg-surface-muted px-1 py-0.5 font-mono text-[9px] text-muted"
            >
              API key
            </span>
          </TabsTrigger>
        </TabsList>

        <TabsContent
          value="form"
          class="min-h-0 flex-1 overflow-y-auto p-4"
        >
          <ReportView
            v-if="report"
            :relatorio="report.relatorio"
            :analise="report.analise"
            :expanded="expandedReport"
            @back="handleBackToForm"
            @toggle-expand="expandedReport = !expandedReport"
          />
          <FieldForm
            v-else
            :config="config"
            :ring="ring"
            :boundary-summary="boundarySummary"
            :boundary-error="boundaryError"
            :selected-point="selectedPoint"
            @load-demo="handleLoadDemo"
            @clear-boundary="handleClearBoundary"
            @completed="handleCompleted"
          />
        </TabsContent>

        <TabsContent
          value="chat"
          class="min-h-0 flex-1 overflow-y-auto p-4"
        >
          <ChatPanel
            :config="config"
            :outline-message="boundarySummary?.message ?? null"
          />
        </TabsContent>
      </TabsRoot>
    </aside>
  </main>
</template>
