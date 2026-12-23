<script setup lang="ts">
import L from "leaflet";
import "leaflet/dist/leaflet.css";
import "@geoman-io/leaflet-geoman-free";
import "@geoman-io/leaflet-geoman-free/dist/leaflet-geoman.css";
import type { BoundarySummary } from "~/types/swath";

const emit = defineEmits<{
  "boundary-changed": [
    payload: { ring: [number, number][]; summary: BoundarySummary },
  ];
  "boundary-error": [message: string];
  "boundary-cleared": [];
  "point-selected": [payload: { latitude: number; longitude: number }];
}>();

const containerEl = ref<HTMLElement | null>(null);

let map: L.Map | null = null;
let fieldLayer: L.Polygon | null = null;
let pinMarker: L.CircleMarker | null = null;
let pixelLayer: L.LayerGroup | null = null;

async function describeGeometry(geometry: GeoJSON.Geometry): Promise<BoundarySummary> {
  const response = await fetch("/api/talhao", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(geometry),
  });
  const data = (await response.json()) as BoundarySummary & { error?: string };
  if (!response.ok) {
    throw new Error(data.error || "Não foi possível validar o contorno.");
  }
  return data;
}

function renderPixelCenters(centers: [number, number][]) {
  if (!pixelLayer) return;
  pixelLayer.clearLayers();
  for (const center of centers) {
    L.circleMarker(center, {
      radius: 2.5,
      color: "#eab308",
      weight: 1,
      fillColor: "#fde047",
      fillOpacity: 0.9,
      interactive: false,
    }).addTo(pixelLayer);
  }
}

async function syncPolygonLayer(layer: L.Polygon) {
  try {
    const geo = layer.toGeoJSON() as GeoJSON.Feature<GeoJSON.Polygon>;
    const summary = await describeGeometry(geo.geometry);
    const ring = (geo.geometry.coordinates[0] ?? []) as [number, number][];
    renderPixelCenters(summary.pixel_centers);
    emit("boundary-changed", { ring, summary });
  } catch (error) {
    pixelLayer?.clearLayers();
    emit(
      "boundary-error",
      error instanceof Error ? error.message : "Erro ao ler o contorno."
    );
  }
}

function attachPolygonEvents(layer: L.Polygon) {
  layer.on("pm:edit", () => {
    void syncPolygonLayer(layer);
  });
  layer.on("pm:dragend", () => {
    void syncPolygonLayer(layer);
  });
  layer.on("pm:remove", () => {
    fieldLayer = null;
    pixelLayer?.clearLayers();
    emit("boundary-cleared");
  });
}

function clearPin() {
  if (pinMarker && map) {
    map.removeLayer(pinMarker);
    pinMarker = null;
  }
}

function setPin(lat: number, lon: number) {
  if (!map) return;
  clearPin();
  pinMarker = L.circleMarker([lat, lon], {
    radius: 7,
    color: "#ffffff",
    weight: 2,
    fillColor: "#2e6f40",
    fillOpacity: 1,
  }).addTo(map);
}

function clearBoundary() {
  if (fieldLayer && map) {
    map.removeLayer(fieldLayer);
    fieldLayer = null;
  }
  pixelLayer?.clearLayers();
  emit("boundary-cleared");
}

function focusPoint(lat: number, lon: number, zoom = 12, placePin = true) {
  if (!map) return;
  map.setView([lat, lon], zoom);
  if (placePin && !fieldLayer) {
    setPin(lat, lon);
  }
}

async function loadPolygon(ringLonLat: [number, number][]) {
  if (!map || ringLonLat.length < 3) return;
  if (fieldLayer) {
    map.removeLayer(fieldLayer);
    fieldLayer = null;
  }
  clearPin();
  const latLngs: L.LatLngExpression[] = ringLonLat.map(([lon, lat]) => [lat, lon]);
  const polygon = L.polygon(latLngs, {
    color: "#52b788",
    weight: 2,
    fillOpacity: 0.2,
  }).addTo(map);
  fieldLayer = polygon;
  attachPolygonEvents(polygon);
  map.fitBounds(polygon.getBounds(), { padding: [36, 36], maxZoom: 15 });
  await syncPolygonLayer(polygon);
}

function invalidateSize() {
  map?.invalidateSize();
}

defineExpose({ focusPoint, loadPolygon, clearBoundary, invalidateSize });

onMounted(() => {
  if (!containerEl.value) return;

  map = L.map(containerEl.value, { zoomControl: true }).setView([-13.5, -54.5], 5);

  const satellite = L.tileLayer(
    "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
    {
      maxZoom: 19,
      attribution: "Imagens &copy; Esri, Maxar, Earthstar Geographics",
    }
  ).addTo(map);

  const streets = L.tileLayer(
    "https://tile.openstreetmap.org/{z}/{x}/{y}.png",
    {
      maxZoom: 19,
      attribution: "&copy; colaboradores do OpenStreetMap",
    }
  );

  L.control.layers({ Satélite: satellite, Mapa: streets }).addTo(map);
  pixelLayer = L.layerGroup().addTo(map);

  const pmMap = map as L.Map & {
    pm: {
      setLang: (lang: string) => void;
      setGlobalOptions: (opts: Record<string, unknown>) => void;
      addControls: (opts: Record<string, unknown>) => void;
      globalDrawModeEnabled: () => boolean;
      globalEditModeEnabled: () => boolean;
      globalDragModeEnabled: () => boolean;
      globalRemovalModeEnabled: () => boolean;
    };
  };

  pmMap.pm.setLang("pt_br");
  pmMap.pm.setGlobalOptions({ allowSelfIntersection: false });
  pmMap.pm.addControls({
    position: "topleft",
    drawMarker: false,
    drawCircleMarker: false,
    drawPolyline: false,
    drawCircle: false,
    drawText: false,
    cutPolygon: false,
    rotateMode: false,
    drawPolygon: true,
    drawRectangle: true,
    editMode: true,
    dragMode: true,
    removalMode: true,
  });

  // Leaflet-Geoman renders <a role="button" href="#"> without aria-label.
  const buttons = containerEl.value.querySelectorAll<HTMLAnchorElement>(
    ".leaflet-buttons-control-button"
  );
  buttons.forEach((btn, idx) => {
    const label = btn.getAttribute("title")?.trim() || `Ferramenta do mapa ${idx + 1}`;
    btn.setAttribute("aria-label", label);
  });

  map.on("pm:create", (event: { layer: L.Layer }) => {
    const polygon = event.layer as L.Polygon;
    if (fieldLayer && map) {
      map.removeLayer(fieldLayer);
    }
    clearPin();
    fieldLayer = polygon;
    attachPolygonEvents(polygon);
    void syncPolygonLayer(polygon);
  });

  map.on("click", (event: L.LeafletMouseEvent) => {
    if (
      fieldLayer ||
      pmMap.pm.globalDrawModeEnabled() ||
      pmMap.pm.globalEditModeEnabled() ||
      pmMap.pm.globalDragModeEnabled() ||
      pmMap.pm.globalRemovalModeEnabled()
    ) {
      return;
    }
    const lat = Number(event.latlng.lat.toFixed(5));
    const lon = Number(event.latlng.lng.toFixed(5));
    setPin(lat, lon);
    emit("point-selected", { latitude: lat, longitude: lon });
  });
});

onBeforeUnmount(() => {
  map?.remove();
  map = null;
});
</script>

<template>
  <div ref="containerEl" class="h-full w-full" data-testid="leaflet-map" />
</template>
