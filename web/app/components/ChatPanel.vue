<script setup lang="ts">
import { CheckCircle2, Loader2, RotateCcw, Send } from "lucide-vue-next";
import MarkdownContent from "~/components/MarkdownContent.vue";
import { STEP_LABELS } from "~/lib/format";
import { readNdjsonStream } from "~/lib/ndjson";
import type { AppConfig, ConversaStreamEvent } from "~/types/swath";

interface ChatMessage {
  role: "user" | "agent" | "note" | "error";
  text: string;
}

const props = defineProps<{
  config: AppConfig;
  outlineMessage: string | null;
}>();

const STORAGE_KEY = "swath-conversa";

const sessionId = ref<string | null>(null);
const messages = ref<ChatMessage[]>([]);
const input = ref("");
const attachOutline = ref(true);
const sending = ref(false);
const activeSteps = ref<{ id: string; label: string; done: boolean }[]>([]);
const logEl = ref<HTMLElement | null>(null);

onMounted(() => {
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    if (raw) {
      const parsed = JSON.parse(raw) as {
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
  scrollToBottom();
});

function persist() {
  try {
    localStorage.setItem(
      STORAGE_KEY,
      JSON.stringify({ session: sessionId.value, messages: messages.value })
    );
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
  persist();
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
  persist();
  input.value = "";
  if (withOutline) attachOutline.value = false;
  sending.value = true;
  activeSteps.value = [];
  scrollToBottom();

  let reply: string | null = null;
  let failure: string | null = null;

  try {
    const response = await fetch("/api/conversa", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ mensagem: fullText, sessao: sessionId.value }),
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
  if (failure) messages.value.push({ role: "error", text: `Não deu certo: ${failure}` });
  persist();
  scrollToBottom();
}
</script>

<template>
  <div
    v-if="!config.conversa"
    class="rounded-lg border border-border bg-surface p-4 text-xs leading-relaxed text-muted"
  >
    <p class="font-display text-sm font-semibold text-ink">
      Conversa com Gemini desativada neste servidor
    </p>
    <p class="mt-1.5">
      A aba <strong>Conversa</strong> precisa de uma chave
      <code>GOOGLE_API_KEY</code> configurada no servidor. A aba
      <strong>Formulário</strong> funciona normalmente sem chave alguma, usando
      apenas os dados públicos da NASA, do catálogo e da CONAB/IBGE.
    </p>
  </div>

  <div v-else class="flex h-full min-h-[420px] flex-col gap-3">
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
      <p v-if="!messages.length" class="text-xs leading-relaxed text-muted">
        Conte o que planta hoje no talhão, onde fica e o que mais importa
        (por exemplo: <em>"Planto soja e milho safrinha em Sorriso-MT, quero
        reduzir nematoides"</em>).
      </p>

      <div
        v-for="(msg, idx) in messages"
        :key="idx"
        class="text-xs"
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
            class="mt-1 text-[11px] text-muted"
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
        class="min-w-0 flex-1 resize-y rounded-md border border-border bg-surface px-2.5 py-2 text-xs text-ink placeholder:text-muted focus:border-accent focus:outline-none"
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
