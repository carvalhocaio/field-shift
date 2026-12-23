<script setup lang="ts">
import { BookOpen, Code2, ExternalLink } from "lucide-vue-next";
</script>

<template>
  <main class="mx-auto max-w-4xl space-y-8 px-4 py-8 sm:px-6">
    <header class="space-y-2 border-b border-border pb-6">
      <p class="font-mono text-xs uppercase tracking-wider text-accent">
        Comunidade & Ciência Aberta
      </p>
      <h1 class="font-display text-2xl font-bold tracking-tight text-ink sm:text-3xl">
        Como contribuir com o Swath
      </h1>
      <p class="max-w-2xl text-sm leading-relaxed text-muted">
        O projeto aceita contribuições tanto de quem entende de agronomia
        (sem precisar escrever código) quanto de quem desenvolve software.
      </p>
    </header>

    <section class="grid gap-4 sm:grid-cols-2">
      <article class="rounded-lg border border-border bg-surface p-5">
        <BookOpen class="h-5 w-5 text-accent" />
        <h2 class="mt-3 font-display text-base font-semibold text-ink">
          1. Conhecimento agronômico
        </h2>
        <p class="mt-1.5 text-xs leading-relaxed text-muted">
          Ajude a substituir estimativas do catálogo por valores com fonte
          publicada e aberta (boletins Embrapa, FAO, USDA, CONAB, IBGE ou
          artigos revisados por pares).
        </p>
        <ul class="mt-3 list-disc space-y-1 pl-4 text-xs text-muted">
          <li>Cite sempre publicação, página do PDF e link público.</li>
          <li>
            Consulte o que ainda falta em
            <NuxtLink to="/references" class="text-accent hover:underline"
              >Referências → Estimativas</NuxtLink
            >.
          </li>
        </ul>
      </article>

      <article class="rounded-lg border border-border bg-surface p-5">
        <Code2 class="h-5 w-5 text-accent" />
        <h2 class="mt-3 font-display text-base font-semibold text-ink">
          2. Código e interface
        </h2>
        <p class="mt-1.5 text-xs leading-relaxed text-muted">
          Correções no motor determinístico, novos testes offline ou melhorias no
          frontend Nuxt 4 / FastAPI.
        </p>
        <ul class="mt-3 list-disc space-y-1 pl-4 text-xs text-muted">
          <li>Testes Python rodam 100% offline com fixtures gravadas.</li>
          <li>Mantenha a regra: cálculo determinístico no domínio, nunca no LLM.</li>
        </ul>
      </article>
    </section>

    <section class="space-y-3 rounded-lg border border-border bg-surface p-5">
      <h2 class="font-display text-base font-semibold text-ink">
        Setup local rápido
      </h2>
      <pre
        class="overflow-x-auto rounded-md border border-border bg-surface-muted p-3 font-mono text-xs text-ink"
      ><code>uv sync
uv run pytest
pnpm --dir web install && pnpm --dir web test</code></pre>

      <div class="pt-2">
        <a
          href="https://github.com/carvalhocaio/field-shift"
          target="_blank"
          rel="noopener noreferrer"
          class="inline-flex items-center gap-1.5 rounded-md bg-accent px-3.5 py-2 text-xs font-medium text-white hover:bg-accent-hover"
        >
          Abrir repositório no GitHub
          <ExternalLink class="h-3.5 w-3.5" />
        </a>
      </div>
    </section>
  </main>
</template>
