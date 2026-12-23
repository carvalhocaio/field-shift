<script setup lang="ts">
import { Moon, Sun } from "lucide-vue-next";
import { useSwathConfig } from "~/composables/useSwathConfig";

const route = useRoute();
const colorMode = useColorMode();
const { config, loadConfig } = useSwathConfig();

onMounted(() => {
  void loadConfig();
});

const navLinks = [
  { to: "/", label: "Análise" },
  { to: "/references", label: "Referências" },
  { to: "/about", label: "Sobre" },
  { to: "/contributing", label: "Contribuir" },
];

const isDark = computed(() => colorMode.value === "dark");

function toggleTheme() {
  colorMode.preference = isDark.value ? "light" : "dark";
}
</script>

<template>
  <header
    class="no-print sticky top-0 z-30 h-14 border-b border-border bg-surface/95 backdrop-blur-sm"
  >
    <div
      class="flex h-full w-full items-center justify-between gap-1.5 px-2.5 sm:gap-4 sm:px-6"
    >
      <div class="flex items-center gap-2 sm:gap-3">
        <NuxtLink
          to="/"
          class="flex shrink-0 items-center gap-1.5 text-ink transition-opacity hover:opacity-85 sm:gap-2.5"
        >
          <img src="/favicon.svg" alt="" class="h-6 w-6 rounded-md sm:h-7 sm:w-7" />
          <span class="font-display text-base font-semibold tracking-tight sm:text-lg"
            >Swath</span
          >
        </NuxtLink>
        <span
          class="hidden rounded-full border border-border bg-surface-muted px-2 py-0.5 font-mono text-[11px] text-muted sm:inline-block"
        >
          v{{ config.version }}
        </span>
      </div>

      <nav class="flex min-w-0 items-center gap-0.5 overflow-x-auto sm:gap-2" aria-label="Principal">
        <NuxtLink
          v-for="item in navLinks"
          :key="item.to"
          :to="item.to"
          class="whitespace-nowrap rounded-md px-1.5 py-1 text-[11px] font-medium transition-colors sm:px-2.5 sm:py-1.5 sm:text-sm"
          :class="
            route.path === item.to
              ? 'bg-accent-soft text-accent'
              : 'text-muted hover:bg-surface-muted hover:text-ink'
          "
        >
          {{ item.label }}
        </NuxtLink>

        <button
          type="button"
          class="ml-0.5 inline-flex h-7 w-7 shrink-0 items-center justify-center rounded-md border border-border bg-surface text-muted transition-colors hover:bg-surface-muted hover:text-ink sm:ml-1 sm:h-8 sm:w-8"
          :aria-label="
            isDark ? 'Mudar para tema claro (Campo)' : 'Mudar para tema escuro (Orbital)'
          "
          :title="isDark ? 'Tema Campo (claro)' : 'Tema Orbital (escuro)'"
          data-testid="theme-toggle"
          @click="toggleTheme"
        >
          <Sun v-if="isDark" class="h-4 w-4" />
          <Moon v-else class="h-4 w-4" />
        </button>
      </nav>
    </div>
  </header>
</template>
