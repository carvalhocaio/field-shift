<script setup lang="ts">
import { Compass, Cpu, Database, ShieldCheck } from "lucide-vue-next";
</script>

<template>
  <main class="mx-auto max-w-4xl space-y-8 px-4 py-8 sm:px-6">
    <header class="space-y-2 border-b border-border pb-6">
      <p class="font-mono text-xs uppercase tracking-wider text-accent">
        Sobre o projeto
      </p>
      <h1 class="font-display text-2xl font-bold tracking-tight text-ink sm:text-3xl">
        Swath: decisão agronômica com dados abertos da NASA
      </h1>
      <p class="max-w-2xl text-sm leading-relaxed text-muted">
        Um projeto open-source (Apache 2.0) que cruza 20 anos de climatologia,
        séries de satélite e custos regionais da CONAB/IBGE para comparar a sua
        rotação atual com alternativas viáveis no calendário agrícola.
      </p>
    </header>

    <section class="grid gap-4 sm:grid-cols-2">
      <article class="rounded-lg border border-border bg-surface p-5">
        <Cpu class="h-5 w-5 text-accent" />
        <h2 class="mt-3 font-display text-base font-semibold text-ink">
          Princípio: o LLM não calcula
        </h2>
        <p class="mt-1.5 text-xs leading-relaxed text-muted">
          Notas hídricas, cobertura de solo, balanço de nitrogênio, quebra de
          nematoides, viabilidade térmica e margens financeiras vêm de código
          determinístico em Python. No modo formulário, o relatório inteiro roda
          sem modelo de linguagem e sem chave de API.
        </p>
      </article>

      <article class="rounded-lg border border-border bg-surface p-5">
        <Database class="h-5 w-5 text-accent" />
        <h2 class="mt-3 font-display text-base font-semibold text-ink">
          Fontes públicas e auditáveis
        </h2>
        <p class="mt-1.5 text-xs leading-relaxed text-muted">
          Combina NASA POWER, GPM IMERG, MODIS NDVI, HLS 30 m (Landsat/Sentinel),
          SMAP L4 e GRACE-FO/GLDAS com séries de preço e custo da CONAB e IBGE
          PAM.
        </p>
      </article>

      <article class="rounded-lg border border-border bg-surface p-5">
        <Compass class="h-5 w-5 text-accent" />
        <h2 class="mt-3 font-display text-base font-semibold text-ink">
          Self-hosted ou público
        </h2>
        <p class="mt-1.5 text-xs leading-relaxed text-muted">
          Pode rodar localmente via CLI (<code>uv run swath --serve</code>), em
          contêiner Docker próprio na fazenda ou como instância pública no modo
          formulário.
        </p>
      </article>

      <article class="rounded-lg border border-border bg-surface p-5">
        <ShieldCheck class="h-5 w-5 text-accent" />
        <h2 class="mt-3 font-display text-base font-semibold text-ink">
          Apoio à decisão, não prescrição
        </h2>
        <p class="mt-1.5 text-xs leading-relaxed text-muted">
          O Swath não substitui o produtor nem o agrônomo local. Valores sem
          citação publicada ficam sinalizados como estimativas em
          <NuxtLink to="/references" class="text-accent hover:underline"
            >/references</NuxtLink
          >.
        </p>
      </article>
    </section>

    <section class="rounded-lg border border-border bg-surface p-5 text-xs leading-relaxed text-muted">
      <h2 class="font-display text-base font-semibold text-ink">
        Limitações conhecidas
      </h2>
      <ul class="mt-2 list-disc space-y-1.5 pl-5">
        <li>
          Sem <code>EARTHDATA_TOKEN</code> no servidor, pontos fora do cache
          usam apenas chuva do NASA POWER (~50 km) e ficam sem SMAP, HLS e
          GRACE-FO.
        </li>
        <li>
          Margens econômicas da CONAB/IBGE cobrem apenas talhões dentro do
          território brasileiro próximos aos painéis pesquisados.
        </li>
        <li>
          Culturas ainda não cadastradas no catálogo são sinalizadas nas lacunas
          do relatório para validação local.
        </li>
      </ul>
    </section>
  </main>
</template>
