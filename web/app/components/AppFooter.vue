<script setup lang="ts">
import { useSwathConfig } from "~/composables/useSwathConfig";

const { config } = useSwathConfig();
</script>

<template>
  <footer
    class="mt-12 border-t border-border pt-6 text-xs text-muted"
  >
    <div
      class="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between"
    >
      <div class="flex flex-wrap items-center gap-2">
        <span class="font-display font-semibold text-ink">Swath</span>
        <span class="font-mono text-[11px]">v{{ config.version }}</span>
        <span>·</span>
        <span>Apache 2.0</span>
        <span>·</span>
        <span>Apoio à decisão, não substitui o agrônomo local.</span>
      </div>

      <nav class="flex flex-wrap items-center gap-4" aria-label="Rodapé">
        <NuxtLink to="/" class="hover:text-ink">Análise</NuxtLink>
        <NuxtLink to="/references" class="hover:text-ink">Referências</NuxtLink>
        <NuxtLink to="/about" class="hover:text-ink">Sobre</NuxtLink>
        <NuxtLink to="/contributing" class="hover:text-ink">Contribuir</NuxtLink>
        <a
          href="https://github.com/carvalhocaio/field-shift"
          target="_blank"
          rel="noopener noreferrer"
          class="hover:text-ink"
        >
          GitHub
        </a>
      </nav>
    </div>
  </footer>
</template>
