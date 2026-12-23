<script setup lang="ts">
import {
  BookOpen,
  CheckCircle2,
  Code2,
  ExternalLink,
  GitPullRequest,
  Shield,
  Terminal,
} from "lucide-vue-next";
import AppFooter from "~/components/AppFooter.vue";

const catalogRules = [
  {
    title: "Somente fonte publicada e aberta",
    text: "Boletins da Embrapa (Infoteca-e / Alice), artigos revisados por pares (SciELO, PMC) ou órgãos oficiais (FAO, USDA, CONAB, IBGE) com link que qualquer pessoa consiga abrir.",
  },
  {
    title: "Número exato da página do PDF",
    text: "Informe sempre a página real do arquivo PDF (ou web: true para páginas HTML), para que quem revisa encontre o trecho diretamente.",
  },
  {
    title: "Nota fiel ao texto original",
    text: "A nota diz apenas o que a página afirma. Qualquer conta derivada ou inferência do projeto deve ficar explícita (ex.: 'Conta do projeto: ...').",
  },
  {
    title: "apoia vs. diverge",
    text: "Use stance: apoia quando a publicação sustenta o valor, ou stance: diverge quando aponta outro número (explicando por que o catálogo manteve ou ajustou o valor).",
  },
  {
    title: "Regerar docs/catalogo-fontes.md",
    text: "Depois de editar src/swath/domain/crops.yaml, rode make catalogo-fontes. Um teste automatizado falha se a documentação ficar desatualizada.",
  },
];
</script>

<template>
  <main class="mx-auto max-w-6xl space-y-12 px-4 py-8 sm:px-6">
    <!-- Hero -->
    <header class="space-y-4 border-b border-border pb-8">
      <p class="font-mono text-xs uppercase tracking-wider text-accent">
        Comunidade & Ciência Aberta
      </p>
      <h1 class="font-display text-2xl font-bold tracking-tight text-ink sm:text-4xl">
        Como contribuir com o Swath
      </h1>
      <p class="max-w-3xl text-sm leading-relaxed text-muted sm:text-base">
        O Swath é software livre (Apache 2.0) e recebe contribuições em duas
        frentes com o mesmo peso: revisão científica/agronômica do catálogo e
        evolução de código e interface.
      </p>

      <div class="flex flex-wrap gap-2.5 pt-2">
        <a
          href="https://github.com/carvalhocaio/field-shift/issues/new/choose"
          target="_blank"
          rel="noopener noreferrer"
          class="inline-flex items-center gap-1.5 rounded-md bg-accent px-3.5 py-2 text-xs font-medium text-white hover:bg-accent-hover"
        >
          Abrir issue no GitHub
          <ExternalLink class="h-3.5 w-3.5" />
        </a>
        <NuxtLink
          to="/references"
          class="inline-flex items-center gap-1.5 rounded-md border border-border bg-surface px-3.5 py-2 text-xs font-medium text-ink hover:bg-surface-muted"
        >
          Ver catálogo atual (143/143)
        </NuxtLink>
      </div>
    </header>

    <!-- Duas trilhas -->
    <section class="grid gap-4 sm:grid-cols-2">
      <article class="rounded-lg border border-border bg-surface p-5">
        <BookOpen class="h-5 w-5 text-accent" />
        <h2 class="mt-3 font-display text-lg font-semibold text-ink">
          1. Conhecimento agronômico
        </h2>
        <p class="mt-1.5 text-xs leading-relaxed text-muted">
          Não precisa saber programar. A contribuição mais valiosa hoje é revisar
          parâmetros regionais, acrescentar novas culturas do Cerrado/Sul ou
          trazer dados publicados de custo operacional.
        </p>
        <ul class="mt-3 list-disc space-y-1.5 pl-4 text-xs text-muted">
          <li>
            <strong class="text-ink">Em aberto na economia:</strong> custo
            variável por hectare do milheto cobertura em
            <code>economics_estimates.yaml</code> ainda é estimativa do projeto.
          </li>
          <li>
            <strong class="text-ink">Expansão do catálogo:</strong> novas
            culturas (ex.: arroz de terras altas, amendoim, canola, trigo) com
            fichas completas e referenciadas.
          </li>
        </ul>
      </article>

      <article class="rounded-lg border border-border bg-surface p-5">
        <Code2 class="h-5 w-5 text-accent" />
        <h2 class="mt-3 font-display text-lg font-semibold text-ink">
          2. Código, testes e interface
        </h2>
        <p class="mt-1.5 text-xs leading-relaxed text-muted">
          Backend Python 3.12 (FastAPI + domínio determinístico + ADK) e frontend
          Nuxt 4 / Vue 3 / Tailwind v4 servidos em porta única.
        </p>
        <ul class="mt-3 list-disc space-y-1.5 pl-4 text-xs text-muted">
          <li>
            <strong class="text-ink">Regra de ouro:</strong> cálculos e alertas
            ficam em <code>src/swath/domain/</code>, nunca no prompt do LLM.
          </li>
          <li>
            <strong class="text-ink">Testes offline:</strong> toda a suíte roda
            sem internet e sem chave usando fixtures gravadas em
            <code>fixtures/http/</code>.
          </li>
        </ul>
      </article>
    </section>

    <!-- Regras do catálogo + exemplo YAML -->
    <section class="grid gap-4 lg:grid-cols-2">
      <div class="min-w-0 space-y-3">
        <h2 class="font-display text-xl font-semibold text-ink">
          Regras para fontes do catálogo
        </h2>
        <div class="space-y-2.5">
          <div
            v-for="(rule, idx) in catalogRules"
            :key="rule.title"
            class="flex gap-3 rounded-lg border border-border bg-surface p-3.5 text-xs"
          >
            <span class="font-mono font-semibold text-accent">
              0{{ idx + 1 }}
            </span>
            <div>
              <div class="font-semibold text-ink">{{ rule.title }}</div>
              <p class="mt-0.5 leading-relaxed text-muted">{{ rule.text }}</p>
            </div>
          </div>
        </div>
      </div>

      <div class="min-w-0 space-y-3">
        <h2 class="font-display text-xl font-semibold text-ink">
          Exemplo de citação em <code>crops.yaml</code>
        </h2>
        <pre
          class="overflow-x-auto rounded-lg border border-border bg-surface p-4 font-mono text-[11px] leading-relaxed text-ink"
        ><code>sources:
  fao66_2012:
    citation: "STEDUTO, P. et al. Crop yield response to water. Roma: FAO, 2012."
    url: https://www.fao.org/4/i2800e/i2800e07.pdf

crops:
  soja:
    heat_sensitivity: 0.4
    refs:
      heat_sensitivity:
        - source: fao66_2012
          page: 41
          stance: apoia
          note: "Ótimo entre 20 e 30 °C; a 35 °C há aborto de flores."</code></pre>
      </div>
    </section>

    <!-- Setup e CI -->
    <section class="grid gap-4 lg:grid-cols-2">
      <article class="min-w-0 space-y-3 rounded-lg border border-border bg-surface p-5">
        <div class="flex items-center gap-2">
          <Terminal class="h-5 w-5 text-accent" />
          <h2 class="font-display text-base font-semibold text-ink">
            Setup local e comandos úteis
          </h2>
        </div>
        <pre
          class="overflow-x-auto rounded-md border border-border bg-surface-muted p-3 font-mono text-xs leading-relaxed text-ink"
        ><code># Backend Python + testes offline
uv sync
make check        # ruff + mypy + pytest

# Frontend Nuxt 4 + Vitest + Playwright E2E
pnpm --dir web install
pnpm --dir web test
pnpm --dir web generate
pnpm --dir web test:e2e

# Subir localmente (porta única 8765)
uv run swath --serve</code></pre>
      </article>

      <article class="min-w-0 space-y-3 rounded-lg border border-border bg-surface p-5">
        <div class="flex items-center gap-2">
          <GitPullRequest class="h-5 w-5 text-accent" />
          <h2 class="font-display text-base font-semibold text-ink">
            O que o CI valida em cada Pull Request
          </h2>
        </div>
        <ul class="space-y-2 text-xs text-muted">
          <li class="flex items-start gap-2">
            <CheckCircle2 class="mt-0.5 h-3.5 w-3.5 shrink-0 text-accent" />
            <span>
              <strong class="text-ink">Python:</strong> Ruff lint/format, Mypy
              strict e Pytest offline em modo <code>replay</code>.
            </span>
          </li>
          <li class="flex items-start gap-2">
            <CheckCircle2 class="mt-0.5 h-3.5 w-3.5 shrink-0 text-accent" />
            <span>
              <strong class="text-ink">Frontend:</strong> <code>nuxt typecheck</code>,
              testes unitários Vitest e build estático (<code>nuxt generate</code>).
            </span>
          </li>
          <li class="flex items-start gap-2">
            <CheckCircle2 class="mt-0.5 h-3.5 w-3.5 shrink-0 text-accent" />
            <span>
              <strong class="text-ink">E2E:</strong> Playwright Chromium contra o
              FastAPI servindo o bundle estático real.
            </span>
          </li>
          <li class="flex items-start gap-2">
            <Shield class="mt-0.5 h-3.5 w-3.5 shrink-0 text-accent" />
            <span>
              <strong class="text-ink">Segurança:</strong> workflow com
              <a
                href="https://github.com/carvalhocaio/trespass"
                target="_blank"
                rel="noopener noreferrer"
                class="text-accent hover:underline"
                >Trespass</a
              >
              (segredos, SAST e CVEs via OSV.dev). Para falhas de segurança, siga
              <code>SECURITY.md</code> sem abrir issue pública.
            </span>
          </li>
        </ul>
      </article>
    </section>

    <AppFooter />
  </main>
</template>
