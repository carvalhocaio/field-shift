<script setup lang="ts">
import { MapPin, Search, X } from "lucide-vue-next";
import type { MunicipalityItem } from "~/types/swath";

const emit = defineEmits<{
  select: [item: { name: string; latitude: number; longitude: number }];
}>();

const query = ref("");
const items = ref<MunicipalityItem[]>([]);
const open = ref(false);
const activeIdx = ref(-1);
const loading = ref(false);
const rootEl = ref<HTMLElement | null>(null);
let debounceTimer: ReturnType<typeof setTimeout> | null = null;

function parseCoordinates(raw: string): { lat: number; lon: number } | null {
  const parts = raw
    .trim()
    .split(/[,;\s]+/)
    .filter(Boolean)
    .map(Number);
  if (parts.length !== 2) return null;
  const [lat, lon] = parts;
  if (
    lat === undefined ||
    lon === undefined ||
    !Number.isFinite(lat) ||
    !Number.isFinite(lon)
  ) {
    return null;
  }
  if (lat < -90 || lat > 90 || lon < -180 || lon > 180) return null;
  return { lat, lon };
}

async function search(term: string) {
  const trimmed = term.trim();
  if (trimmed.length < 2 || parseCoordinates(trimmed)) {
    items.value = [];
    open.value = false;
    return;
  }
  loading.value = true;
  try {
    const res = await fetch(
      `/api/municipios?q=${encodeURIComponent(trimmed)}&limit=8`
    );
    if (!res.ok) return;
    const data = (await res.json()) as { items: MunicipalityItem[] };
    items.value = data.items ?? [];
    open.value = items.value.length > 0;
    activeIdx.value = items.value.length > 0 ? 0 : -1;
  } catch {
    items.value = [];
    open.value = false;
  } finally {
    loading.value = false;
  }
}

watch(query, (val) => {
  if (debounceTimer) clearTimeout(debounceTimer);
  debounceTimer = setTimeout(() => {
    void search(val);
  }, 150);
});

function pickItem(item: MunicipalityItem) {
  query.value = `${item.nome} (${item.uf})`;
  open.value = false;
  emit("select", {
    name: `${item.nome} (${item.uf})`,
    latitude: item.latitude,
    longitude: item.longitude,
  });
}

function handleSubmit() {
  const coords = parseCoordinates(query.value);
  if (coords) {
    open.value = false;
    emit("select", {
      name: `${coords.lat.toFixed(4)}, ${coords.lon.toFixed(4)}`,
      latitude: coords.lat,
      longitude: coords.lon,
    });
    return;
  }
  if (open.value && activeIdx.value >= 0 && items.value[activeIdx.value]) {
    pickItem(items.value[activeIdx.value]!);
  }
}

function handleKeydown(event: KeyboardEvent) {
  if (!open.value || !items.value.length) return;
  if (event.key === "ArrowDown") {
    event.preventDefault();
    activeIdx.value = (activeIdx.value + 1) % items.value.length;
  } else if (event.key === "ArrowUp") {
    event.preventDefault();
    activeIdx.value =
      (activeIdx.value - 1 + items.value.length) % items.value.length;
  } else if (event.key === "Escape") {
    open.value = false;
  }
}

function clearSearch() {
  query.value = "";
  items.value = [];
  open.value = false;
}

onMounted(() => {
  const onDocClick = (event: MouseEvent) => {
    if (rootEl.value && !rootEl.value.contains(event.target as Node)) {
      open.value = false;
    }
  };
  document.addEventListener("click", onDocClick);
  onBeforeUnmount(() => document.removeEventListener("click", onDocClick));
});
</script>

<template>
  <div ref="rootEl" class="relative w-full max-w-sm">
    <form
      class="flex items-center gap-1.5 rounded-lg border border-border bg-surface/95 px-2.5 py-1.5 shadow-md backdrop-blur-sm"
      @submit.prevent="handleSubmit"
    >
      <Search class="h-4 w-4 shrink-0 text-muted" />
      <input
        v-model="query"
        type="text"
        placeholder="Buscar município ou lat, lon (ex.: -12.8, -56.2)"
        aria-label="Buscar município ou coordenadas"
        class="w-full min-w-0 bg-transparent text-xs text-ink placeholder:text-muted focus:outline-none sm:text-sm"
        data-testid="municipality-search-input"
        @keydown="handleKeydown"
        @focus="open = items.length > 0"
      />
      <button
        v-if="query"
        type="button"
        class="rounded p-0.5 text-muted hover:bg-surface-muted hover:text-ink"
        aria-label="Limpar busca"
        @click="clearSearch"
      >
        <X class="h-3.5 w-3.5" />
      </button>
    </form>

    <ul
      v-if="open && items.length"
      role="listbox"
      class="absolute left-0 right-0 top-full z-40 mt-1.5 max-h-60 overflow-y-auto rounded-lg border border-border bg-surface py-1 shadow-lg"
      data-testid="municipality-results"
    >
      <li
        v-for="(item, idx) in items"
        :key="item.id"
        role="option"
        :aria-selected="idx === activeIdx"
      >
        <button
          type="button"
          class="flex w-full items-center justify-between gap-2 px-3 py-2 text-left text-xs transition-colors"
          :class="
            idx === activeIdx
              ? 'bg-accent-soft text-accent'
              : 'text-ink hover:bg-surface-muted'
          "
          @click="pickItem(item)"
        >
          <span class="flex items-center gap-2 font-medium">
            <MapPin class="h-3.5 w-3.5 shrink-0 text-accent" />
            {{ item.nome }}
            <span
              class="rounded bg-surface-muted px-1.5 py-0.5 font-mono text-[10px] text-muted"
            >
              {{ item.uf }}
            </span>
          </span>
          <span class="font-mono text-[11px] text-muted">
            {{ item.latitude.toFixed(2) }}, {{ item.longitude.toFixed(2) }}
          </span>
        </button>
      </li>
    </ul>
  </div>
</template>
