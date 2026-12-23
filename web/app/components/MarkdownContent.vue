<script setup lang="ts">
import { computed } from "vue";
import MarkdownInline from "~/components/MarkdownInline.vue";
import { parseMarkdown } from "~/lib/markdown";

const props = withDefaults(
  defineProps<{
    content: string;
    tone?: "default" | "muted";
  }>(),
  {
    tone: "default",
  }
);

const blocks = computed(() => parseMarkdown(props.content));
const textClass = computed(() =>
  props.tone === "default" ? "text-ink" : "text-muted"
);
</script>

<template>
  <div class="space-y-3 text-sm leading-relaxed">
    <template v-for="(block, idx) in blocks" :key="idx">
      <hr v-if="block.type === 'hr'" class="my-4 border-t border-border" />

      <h1
        v-else-if="block.type === 'heading' && block.level === 1"
        class="font-display text-xl font-semibold tracking-tight text-ink"
      >
        <MarkdownInline :tokens="block.tokens" />
      </h1>

      <h2
        v-else-if="block.type === 'heading' && block.level === 2"
        class="border-b border-border/70 pb-1 pt-2 font-display text-base font-semibold text-ink"
      >
        <MarkdownInline :tokens="block.tokens" />
      </h2>

      <h3
        v-else-if="block.type === 'heading' && block.level === 3"
        class="pt-1 font-display text-sm font-semibold text-ink"
      >
        <MarkdownInline :tokens="block.tokens" />
      </h3>

      <h4
        v-else-if="block.type === 'heading'"
        class="pt-1 font-mono text-xs font-semibold uppercase tracking-wider text-muted"
      >
        <MarkdownInline :tokens="block.tokens" />
      </h4>

      <pre
        v-else-if="block.type === 'code'"
        class="overflow-x-auto rounded-md border border-border bg-surface-muted p-3 font-mono text-xs leading-relaxed text-ink"
      ><code>{{ block.text }}</code></pre>

      <div
        v-else-if="block.type === 'table'"
        class="overflow-x-auto rounded-md border border-border"
      >
        <table class="w-full border-collapse text-left text-xs">
          <thead class="bg-surface-muted text-ink">
            <tr>
              <th
                v-for="(cell, cIdx) in block.headers"
                :key="cIdx"
                class="border-b border-border px-2.5 py-2 font-semibold"
              >
                <MarkdownInline :tokens="cell" />
              </th>
            </tr>
          </thead>
          <tbody>
            <tr
              v-for="(row, rIdx) in block.rows"
              :key="rIdx"
              class="border-b border-border/60 last:border-b-0"
            >
              <td
                v-for="(cell, cIdx) in row"
                :key="cIdx"
                class="px-2.5 py-1.5 align-top tabular-nums"
                :class="textClass"
              >
                <MarkdownInline :tokens="cell" />
              </td>
            </tr>
          </tbody>
        </table>
      </div>

      <component
        :is="block.ordered ? 'ol' : 'ul'"
        v-else-if="block.type === 'list'"
        class="space-y-1.5 pl-5"
        :class="[block.ordered ? 'list-decimal' : 'list-disc', textClass]"
      >
        <li v-for="(itemTokens, itemIdx) in block.items" :key="itemIdx">
          <MarkdownInline :tokens="itemTokens" />
        </li>
      </component>

      <blockquote
        v-else-if="block.type === 'quote'"
        class="rounded-r-md border-l-2 border-accent/60 bg-surface-muted/60 px-3 py-2 text-xs leading-relaxed text-muted"
      >
        <MarkdownInline :tokens="block.tokens" />
      </blockquote>

      <p v-else :class="textClass">
        <MarkdownInline :tokens="block.tokens" />
      </p>
    </template>
  </div>
</template>
