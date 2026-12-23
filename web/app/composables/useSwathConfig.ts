import type { AppConfig } from "~/types/swath";

const DEFAULT_CONFIG: AppConfig = {
  version: "0.3.0",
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
  byok_providers: [
    {
      id: "gemini",
      label: "Google Gemini",
      default_model: "gemini-2.5-flash",
      models: ["gemini-2.5-flash", "gemini-2.5-pro", "gemini-flash-latest"],
      key_placeholder: "AIza...",
    },
    {
      id: "openai",
      label: "OpenAI",
      default_model: "gpt-4o-mini",
      models: ["gpt-4o-mini", "gpt-4o", "gpt-5-mini"],
      key_placeholder: "sk-...",
    },
    {
      id: "anthropic",
      label: "Anthropic (Claude)",
      default_model: "claude-sonnet-4-5",
      models: ["claude-sonnet-4-5", "claude-3-5-haiku-latest"],
      key_placeholder: "sk-ant-...",
    },
    {
      id: "openrouter",
      label: "OpenRouter",
      default_model: "openai/gpt-4o-mini",
      models: [
        "openai/gpt-4o-mini",
        "anthropic/claude-sonnet-4.5",
        "google/gemini-2.5-flash",
      ],
      key_placeholder: "sk-or-...",
    },
    {
      id: "groq",
      label: "Groq",
      default_model: "llama-3.3-70b-versatile",
      models: ["llama-3.3-70b-versatile", "openai/gpt-oss-120b"],
      key_placeholder: "gsk_...",
    },
  ],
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
