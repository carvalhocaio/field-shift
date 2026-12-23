<script setup lang="ts">
import type { InlineToken } from "~/lib/markdown";

defineProps<{
  tokens: InlineToken[];
}>();
</script>

<template>
  <template v-for="(token, idx) in tokens" :key="idx">
    <code
      v-if="token.type === 'code'"
      class="rounded bg-surface-muted px-1.5 py-0.5 font-mono text-[0.85em] text-ink"
    >{{ token.value }}</code>
    <strong v-else-if="token.type === 'strong'" class="font-semibold text-ink">
      {{ token.value }}
    </strong>
    <em v-else-if="token.type === 'em'" class="italic">
      {{ token.value }}
    </em>
    <a
      v-else-if="token.type === 'link'"
      :href="token.href"
      target="_blank"
      rel="noopener noreferrer"
      class="font-medium text-accent underline decoration-accent/40 underline-offset-2 hover:decoration-accent"
    >
      {{ token.label }}
    </a>
    <template v-else>{{ token.value }}</template>
  </template>
</template>
