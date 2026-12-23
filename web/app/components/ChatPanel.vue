<script setup lang="ts">
import { computed, nextTick, onMounted, ref, watch } from "vue";
import {
  CheckCircle2,
  Eye,
  EyeOff,
  KeyRound,
  Loader2,
  PlugZap,
  RotateCcw,
  Send,
  ShieldCheck,
} from "lucide-vue-next";
import MarkdownContent from "~/components/MarkdownContent.vue";
import { STEP_LABELS } from "~/lib/format";
import { readNdjsonStream } from "~/lib/ndjson";
import type {
  AppConfig,
  ByokProviderMeta,
  ConversaStreamEvent,
} from "~/types/swath";

interface ChatMessage {
  role: "user" | "agent" | "note" | "error";
  text: string;
}

interface StoredByok {
  provider: string;
  model: string;
  apiKey: string;
  verified: boolean;
}

const FALLBACK_PROVIDERS: ByokProviderMeta[] = [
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
];

const props = defineProps<{
  config: AppConfig;
  outlineMessage: string | null;
}>();

const STORAGE_KEY = "swath-conversa";
const BYOK_KEY = "swath-byok";

const providers = computed(() =>
  props.config.byok_providers?.length
    ? props.config.byok_providers
    : FALLBACK_PROVIDERS
);

const selectedProvider = ref(providers.value[0]?.id ?? "gemini");
const selectedModel = ref(
  providers.value[0]?.default_model ?? "gemini-2.5-flash"
);
const apiKey = ref("");
const showKey = ref(false);
const byokVerified = ref(false);
const showByokSetup = ref(false);
const testing = ref(false);
const testMessage = ref<string | null>(null);
const testError = ref<string | null>(null);

const sessionId = ref<string | null>(null);
const messages = ref<ChatMessage[]>([]);
const input = ref("");
const attachOutline = ref(true);
const sending = ref(false);
const activeSteps = ref<{ id: string; label: string; done: boolean }[]>([]);
const logEl = ref<HTMLElement | null>(null);

const currentProviderMeta = computed(
  () =>
    providers.value.find((p) => p.id === selectedProvider.value) ??
    providers.value[0]!
);

const resolvedModel = computed(() => selectedModel.value.trim());

const chatUnlocked = computed(
  () => !showByokSetup.value && (props.config.conversa || byokVerified.value)
);

const activeBadge = computed(() => {
  if (byokVerified.value) {
    return `${currentProviderMeta.value.label} · ${resolvedModel.value}`;
  }
  return "Gemini (servidor)";
});

watch(selectedProvider, (nextId) => {
  const meta = providers.value.find((p) => p.id === nextId);
  if (!meta) return;
  selectedModel.value = meta.default_model;
  testError.value = null;
  testMessage.value = null;
});

onMounted(() => {
  try {
    const rawChat = localStorage.getItem(STORAGE_KEY);
    if (rawChat) {
      const parsed = JSON.parse(rawChat) as {
        session?: string | null;
        messages?: ChatMessage[];
      };
      if (Array.isArray(parsed.messages)) {
        sessionId.value = parsed.session ?? null;
        messages.value = parsed.messages;
      }
    }
  } catch {
    // ignore corrupt storage
  }

  try {
    const rawByok = sessionStorage.getItem(BYOK_KEY);
    if (rawByok) {
      const parsed = JSON.parse(rawByok) as Partial<StoredByok>;
      if (parsed.provider && parsed.model && parsed.apiKey && parsed.verified) {
        const meta = providers.value.find((p) => p.id === parsed.provider);
        if (meta) {
          selectedProvider.value = meta.id;
          selectedModel.value = parsed.model;
          apiKey.value = parsed.apiKey;
          byokVerified.value = true;
        }
      }
    }
  } catch {
    // ignore corrupt sessionStorage
  }

  scrollToBottom();
});

function persistChat() {
  try {
    localStorage.setItem(
      STORAGE_KEY,
      JSON.stringify({ session: sessionId.value, messages: messages.value })
    );
  } catch {
    // ignore quota errors
  }
}

function persistByok() {
  try {
    if (byokVerified.value && apiKey.value.trim()) {
      const payload: StoredByok = {
        provider: selectedProvider.value,
        model: resolvedModel.value,
        apiKey: apiKey.value.trim(),
        verified: true,
      };
      sessionStorage.setItem(BYOK_KEY, JSON.stringify(payload));
    } else {
      sessionStorage.removeItem(BYOK_KEY);
    }
  } catch {
    // ignore quota errors
  }
}

function scrollToBottom() {
  nextTick(() => {
    if (logEl.value) {
      logEl.value.scrollTop = logEl.value.scrollHeight;
    }
  });
}

function splitUserMessage(text: string): { main: string; hasOutline: boolean } {
  const marker = "\n\nContorno do talhão desenhado no mapa";
  const idx = text.indexOf(marker);
  if (idx < 0) return { main: text, hasOutline: false };
  return {
    main: text.slice(0, idx) || "(contorno do talhão)",
    hasOutline: true,
  };
}

function resetConversation() {
  sessionId.value = null;
  messages.value = [];
  persistChat();
}

function disconnectByok() {
  byokVerified.value = false;
  apiKey.value = "";
  testMessage.value = null;
  testError.value = null;
  showByokSetup.value = false;
  persistByok();
}

async function testConnection() {
  testError.value = null;
  testMessage.value = null;
  const model = resolvedModel.value;
  const key = apiKey.value.trim();
  if (!model) {
    testError.value = "Informe o identificador do modelo.";
    return;
  }
  if (!key) {
    testError.value = "Informe a chave de API do provedor.";
    return;
  }

  testing.value = true;
  try {
    const response = await fetch("/api/conversa/testar", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        provider: selectedProvider.value,
        model,
        api_key: key,
      }),
    });
    const data = (await response.json().catch(() => ({}))) as {
      ok?: boolean;
      latency_ms?: number;
      error?: string;
    };
    if (!response.ok || !data.ok) {
      throw new Error(
        data.error || `Falha ao validar conexão (${response.status}).`
      );
    }
    byokVerified.value = true;
    showByokSetup.value = false;
    testMessage.value = `Conexão validada em ${data.latency_ms ?? 0} ms.`;
    persistByok();
    scrollToBottom();
  } catch (error) {
    byokVerified.value = false;
    persistByok();
    testError.value =
      error instanceof Error ? error.message : "Erro ao testar conexão.";
  } finally {
    testing.value = false;
  }
}

async function sendMessage() {
  const trimmed = input.value.trim();
  const withOutline = Boolean(props.outlineMessage && attachOutline.value);
  if (!trimmed && !withOutline) return;

  const fullText = withOutline
    ? trimmed
      ? `${trimmed}\n\n${props.outlineMessage}`
      : props.outlineMessage!
    : trimmed;

  messages.value.push({ role: "user", text: fullText });
  persistChat();
  input.value = "";
  if (withOutline) attachOutline.value = false;
  sending.value = true;
  activeSteps.value = [];
  scrollToBottom();

  let reply: string | null = null;
  let failure: string | null = null;

  const requestBody: Record<string, unknown> = {
    mensagem: fullText,
    sessao: sessionId.value,
  };
  if (byokVerified.value && apiKey.value.trim()) {
    requestBody.llm = {
      provider: selectedProvider.value,
      model: resolvedModel.value,
      api_key: apiKey.value.trim(),
    };
  }

  try {
    const response = await fetch("/api/conversa", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(requestBody),
    });

    if (!response.ok) {
      const data = (await response.json().catch(() => ({}))) as {
        error?: string;
      };
      throw new Error(data.error || `O servidor respondeu ${response.status}.`);
    }

    await readNdjsonStream<ConversaStreamEvent>(response, (event) => {
      if ("etapa" in event) {
        if (!activeSteps.value.some((s) => s.id === event.etapa)) {
          activeSteps.value = activeSteps.value.map((s) => ({
            ...s,
            done: true,
          }));
          activeSteps.value.push({
            id: event.etapa,
            label: STEP_LABELS[event.etapa] ?? event.etapa,
            done: false,
          });
          scrollToBottom();
        }
      } else if ("resposta" in event) {
        reply = event.resposta;
        if (sessionId.value && event.sessao !== sessionId.value) {
          messages.value.push({
            role: "note",
            text: "A conversa anterior não estava mais no servidor: o agente começou do zero.",
          });
        }
        sessionId.value = event.sessao;
      } else if ("erro" in event) {
        failure = event.erro;
      }
    });

    if (reply === null && !failure) {
      failure = "A conversa terminou sem resposta.";
    }
  } catch (error) {
    failure = error instanceof Error ? error.message : "Erro na conversa.";
  } finally {
    activeSteps.value = [];
    sending.value = false;
  }

  if (reply !== null) messages.value.push({ role: "agent", text: reply });
  if (failure) {
    messages.value.push({ role: "error", text: `Não deu certo: ${failure}` });
  }
  persistChat();
  scrollToBottom();
}
</script>

<template>
  <div
    v-if="!chatUnlocked"
    class="space-y-4 rounded-lg border border-border bg-surface p-4 text-xs"
    data-testid="byok-setup"
  >
    <div class="flex items-start justify-between gap-2">
      <div>
        <h2 class="flex items-center gap-1.5 font-display text-sm font-semibold text-ink">
          <KeyRound class="h-4 w-4 text-accent" />
          Conectar seu modelo (BYOK)
        </h2>
        <p class="mt-1 leading-relaxed text-muted">
          Informe o provedor, o modelo e a sua chave de API. Testamos a conexão
          e liberamos a conversa — os cálculos da NASA e da CONAB continuam 100%
          determinísticos.
        </p>
      </div>
      <button
        v-if="config.conversa && showByokSetup"
        type="button"
        class="shrink-0 rounded border border-border px-2 py-1 text-[11px] text-muted hover:bg-surface-muted hover:text-ink"
        @click="showByokSetup = false"
      >
        Voltar
      </button>
    </div>

    <form class="space-y-3" @submit.prevent="testConnection">
      <label class="block space-y-1">
        <span class="font-medium text-ink">Provedor</span>
        <select
          v-model="selectedProvider"
          data-testid="byok-provider"
          class="w-full rounded-md border border-border bg-bg px-2.5 py-2 text-xs text-ink focus:border-accent focus:outline-none"
        >
          <option v-for="p in providers" :key="p.id" :value="p.id">
            {{ p.label }}
          </option>
        </select>
      </label>

      <div class="space-y-1.5">
        <label class="block space-y-1">
          <span class="font-medium text-ink">Modelo</span>
          <input
            v-model="selectedModel"
            type="text"
            autocomplete="off"
            spellcheck="false"
            :placeholder="currentProviderMeta.default_model"
            data-testid="byok-model-input"
            class="w-full rounded-md border border-border bg-bg px-2.5 py-2 font-mono text-xs text-ink placeholder:text-muted focus:border-accent focus:outline-none"
          />
        </label>
        <div class="flex flex-wrap items-center gap-1">
          <span class="text-[11px] text-muted">Sugestões:</span>
          <button
            v-for="m in currentProviderMeta.models"
            :key="m"
            type="button"
            class="rounded border px-1.5 py-0.5 font-mono text-[10px] transition-colors"
            :class="
              selectedModel === m
                ? 'border-accent bg-accent-soft text-accent'
                : 'border-border bg-bg text-muted hover:text-ink'
            "
            @click="selectedModel = m"
          >
            {{ m }}
          </button>
        </div>
      </div>

      <label class="block space-y-1">
        <span class="font-medium text-ink">API Key</span>
        <div class="flex gap-1.5">
          <input
            v-model="apiKey"
            :type="showKey ? 'text' : 'password'"
            autocomplete="off"
            spellcheck="false"
            :placeholder="currentProviderMeta.key_placeholder"
            data-testid="byok-api-key"
            class="min-w-0 flex-1 rounded-md border border-border bg-bg px-2.5 py-2 font-mono text-xs text-ink placeholder:text-muted focus:border-accent focus:outline-none"
          />
          <button
            type="button"
            class="inline-flex items-center justify-center rounded-md border border-border bg-bg px-2.5 text-muted hover:text-ink"
            :aria-label="showKey ? 'Ocultar chave' : 'Mostrar chave'"
            @click="showKey = !showKey"
          >
            <EyeOff v-if="showKey" class="h-3.5 w-3.5" />
            <Eye v-else class="h-3.5 w-3.5" />
          </button>
        </div>
      </label>

      <div
        v-if="testError"
        role="alert"
        class="rounded-md border border-danger/40 bg-danger-soft px-3 py-2 text-danger"
      >
        {{ testError }}
      </div>

      <div
        v-if="testMessage"
        class="rounded-md border border-accent/40 bg-accent-soft px-3 py-2 text-accent"
      >
        {{ testMessage }}
      </div>

      <button
        type="submit"
        :disabled="testing"
        data-testid="byok-test-btn"
        class="inline-flex w-full items-center justify-center gap-1.5 rounded-md bg-accent px-3 py-2 text-xs font-semibold text-white transition-colors hover:bg-accent-hover disabled:opacity-60"
      >
        <Loader2 v-if="testing" class="h-3.5 w-3.5 animate-spin" />
        <PlugZap v-else class="h-3.5 w-3.5" />
        {{ testing ? "Testando conexão..." : "Testar conexão e liberar conversa" }}
      </button>
    </form>

    <div
      class="flex items-start gap-2 rounded-md border border-border/70 bg-surface-muted/50 p-2.5 text-[11px] leading-relaxed text-muted"
    >
      <ShieldCheck class="mt-0.5 h-3.5 w-3.5 shrink-0 text-accent" />
      <span>
        Sua chave fica somente na sessão deste navegador (<code>sessionStorage</code>)
        e é enviada via HTTPS apenas para repassar a chamada ao provedor escolhido
        — nunca é salva nem registrada no servidor.
      </span>
    </div>
  </div>

  <div v-else class="flex h-full min-h-[420px] flex-col gap-3" data-testid="chat-panel">
    <div
      class="flex flex-wrap items-center justify-between gap-2 rounded-md border border-border bg-surface px-2.5 py-1.5 text-[11px]"
    >
      <div class="flex items-center gap-1.5 font-mono text-ink">
        <span class="h-2 w-2 rounded-full bg-accent" />
        <span>{{ activeBadge }}</span>
      </div>
      <div class="flex items-center gap-1.5">
        <button
          v-if="byokVerified"
          type="button"
          class="rounded border border-border px-2 py-0.5 text-muted hover:bg-surface-muted hover:text-ink"
          data-testid="byok-disconnect-btn"
          @click="disconnectByok"
        >
          Trocar / desconectar
        </button>
        <button
          v-else
          type="button"
          class="rounded border border-border px-2 py-0.5 text-muted hover:bg-surface-muted hover:text-ink"
          @click="showByokSetup = true"
        >
          Usar minha chave
        </button>
      </div>
    </div>

    <div class="flex items-center justify-between gap-2">
      <label
        v-if="outlineMessage"
        class="inline-flex items-center gap-1.5 text-xs text-ink"
      >
        <input
          v-model="attachOutline"
          type="checkbox"
          class="h-3.5 w-3.5 accent-accent"
        />
        Anexar contorno do talhão
      </label>
      <span v-else class="text-[11px] text-muted">
        Desenhe um talhão no mapa ou diga o município.
      </span>

      <button
        v-if="messages.length"
        type="button"
        class="inline-flex items-center gap-1 rounded border border-border px-2 py-1 text-[11px] text-muted hover:bg-surface-muted hover:text-ink"
        @click="resetConversation"
      >
        <RotateCcw class="h-3 w-3" />
        Nova conversa
      </button>
    </div>

    <div
      ref="logEl"
      class="flex-1 space-y-3 overflow-y-auto rounded-lg border border-border bg-surface p-3"
      aria-live="polite"
    >
      <p v-if="!messages.length" class="text-sm leading-relaxed text-muted">
        Conte o que planta hoje no talhão, onde fica e o que mais importa
        (por exemplo: <em>"Planto soja e milho safrinha em Sorriso-MT, quero
        reduzir nematoides"</em>).
      </p>

      <div
        v-for="(msg, idx) in messages"
        :key="idx"
        class="text-sm leading-relaxed"
        :class="
          msg.role === 'user'
            ? 'ml-auto max-w-[85%] rounded-lg bg-accent-soft px-3 py-2 text-ink'
            : msg.role === 'error'
              ? 'rounded-md border border-danger/40 bg-danger-soft px-3 py-2 text-danger'
              : msg.role === 'note'
                ? 'text-muted italic'
                : 'text-ink'
        "
      >
        <template v-if="msg.role === 'user'">
          <p class="whitespace-pre-wrap">{{ splitUserMessage(msg.text).main }}</p>
          <p
            v-if="splitUserMessage(msg.text).hasOutline"
            class="mt-1 text-xs text-muted"
          >
            + contorno do talhão desenhado no mapa
          </p>
        </template>
        <MarkdownContent v-else-if="msg.role === 'agent'" :content="msg.text" />
        <p v-else>{{ msg.text }}</p>
      </div>

      <ol v-if="activeSteps.length" class="space-y-1 text-xs text-muted">
        <li
          v-for="step in activeSteps"
          :key="step.id"
          class="flex items-center gap-1.5"
        >
          <CheckCircle2
            v-if="step.done"
            class="h-3.5 w-3.5 shrink-0 text-accent"
          />
          <Loader2
            v-else
            class="h-3.5 w-3.5 shrink-0 animate-spin text-accent"
          />
          <span>{{ step.label }}</span>
        </li>
      </ol>
    </div>

    <form class="flex gap-2" @submit.prevent="sendMessage">
      <textarea
        v-model="input"
        rows="2"
        :disabled="sending"
        placeholder="Mensagem sobre o talhão..."
        data-testid="chat-input"
        class="min-w-0 flex-1 resize-y rounded-md border border-border bg-surface px-3 py-2.5 text-sm leading-relaxed text-ink placeholder:text-muted focus:border-accent focus:outline-none"
        @keydown.enter.exact.prevent="sendMessage"
      />
      <button
        type="submit"
        :disabled="sending"
        class="inline-flex items-center justify-center rounded-md bg-accent px-3 text-white transition-colors hover:bg-accent-hover disabled:opacity-60"
        aria-label="Enviar mensagem"
      >
        <Send class="h-4 w-4" />
      </button>
    </form>
  </div>
</template>
