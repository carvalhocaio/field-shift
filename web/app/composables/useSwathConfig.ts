import type { AppConfig } from "~/types/swath";

const DEFAULT_CONFIG: AppConfig = {
  version: "0.2.0",
  conversa: false,
  earthdata: true,
  culturas: { verao: [], safrinha: [], entressafra: [] },
  demo_field: {
    nome: "Talhão exemplo — Lucas do Rio Verde (MT)",
    contorno: [
      [-56.207, -12.793],
      [-56.193, -12.793],
      [-56.193, -12.807],
      [-56.207, -12.807],
      [-56.207, -12.793],
    ],
    rotacao: { verao: "soja", safrinha: "milho_safrinha", entressafra: null },
    prioridades: { solo: 0.9, pragas: 0.8, renda: 0.5 },
    excluidas: ["algodao_1a", "algodao_2a"],
  },
};

export function useSwathConfig() {
  const config = useState<AppConfig>("swath-config", () => DEFAULT_CONFIG);
  const loaded = useState<boolean>("swath-config-loaded", () => false);

  async function loadConfig(): Promise<AppConfig> {
    if (loaded.value) return config.value;
    try {
      const response = await fetch("/api/config");
      if (response.ok) {
        config.value = (await response.json()) as AppConfig;
        loaded.value = true;
      }
    } catch {
      // Keep default fallback when offline
    }
    return config.value;
  }

  return { config, loaded, loadConfig };
}
