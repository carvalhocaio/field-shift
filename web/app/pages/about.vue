<script setup lang="ts">
import {
  ArrowRight,
  Compass,
  Cpu,
  Database,
  Droplets,
  Layers,
  Leaf,
  Satellite,
  ShieldAlert,
  ShieldCheck,
  Sprout,
  TrendingUp,
} from "lucide-vue-next";
import AppFooter from "~/components/AppFooter.vue";

const pipelineSteps = [
  {
    step: "01",
    title: "Talhão no mapa",
    description:
      "Você desenha o polígono, marca um ponto ou busca o município. A área e os pixels MODIS dentro do contorno são calculados no backend.",
  },
  {
    step: "02",
    title: "6 fontes NASA + CONAB/IBGE",
    description:
      "Em paralelo, o servidor consulta 20 anos de clima (POWER e GPM IMERG), 3 anos de NDVI (MODIS e HLS 30 m), umidade do solo (SMAP), água subterrânea (GRACE-FO) e custos/preços regionais.",
  },
  {
    step: "03",
    title: "Motor determinístico",
    description:
      "Todas as rotações viáveis do calendário agrícola são filtradas e pontuadas por código Python auditável — sem estimativas inventadas por IA.",
  },
  {
    step: "04",
    title: "Relatório ou conversa",
    description:
      "O modo Formulário gera o relatório direto dos números calculados. Com GOOGLE_API_KEY, o modo Conversa usa agentes Gemini apenas para extrair o pedido e redigir o texto.",
  },
];

const criteria = [
  {
    icon: Droplets,
    title: "Água",
    text: "Cruza a demanda hídrica de cada cultura com a chuva efetiva do talhão, reserva do solo (SMAP) e veranicos históricos.",
  },
  {
    icon: Layers,
    title: "Solo e palha",
    text: "Avalia cobertura nos meses erosivos, total de meses protegidos no ano e toneladas de matéria seca de palhada.",
  },
  {
    icon: Sprout,
    title: "Nitrogênio",
    text: "Mede o balanço entre fixação/crédito biológico (ex.: soja, crotalária, caupi) e extração por gramíneas e oleaginosas.",
  },
  {
    icon: ShieldAlert,
    title: "Pragas e nematoides",
    text: "Considera rotação de famílias botânicas, hospedabilidade de Pratylenchus, Heterodera (cisto) e Meloidogyne (galhas) e planos bienais.",
  },
  {
    icon: TrendingUp,
    title: "Renda (CONAB / IBGE)",
    text: "Calcula margem sobre custo variável (R$/ha/ano) usando painéis da CONAB, preços estaduais/municipais (IBGE PAM) ou o preço informado pelo produtor.",
  },
  {
    icon: Leaf,
    title: "Forragem (ILP)",
    text: "Quando a fazenda possui gado, pontua o potencial de integração lavoura-pecuária com braquiária, sorgo, milheto e milho.",
  },
];
</script>

<template>
  <main class="mx-auto max-w-6xl space-y-12 px-4 py-8 sm:px-6">
    <!-- Hero -->
    <header class="space-y-4 border-b border-border pb-8">
      <p class="font-mono text-xs uppercase tracking-wider text-accent">
        Sobre o projeto
      </p>
      <h1 class="font-display text-2xl font-bold tracking-tight text-ink sm:text-4xl">
        Swath: comparação agronômica de rotações com dados abertos da NASA
      </h1>
      <p class="max-w-3xl text-sm leading-relaxed text-muted sm:text-base">
        Do inglês <em>swath</em> — a faixa de varredura de um satélite em órbita
        e a faixa de corte na colheita. O projeto nasceu da exploração do desafio
        <em>Field Shift (NASA Space Apps Challenge)</em> e evoluiu para uma
        ferramenta open-source (Apache 2.0) para uso próprio na fazenda ou
        consulta pública.
      </p>

      <div class="flex flex-wrap gap-2.5 pt-2">
        <NuxtLink
          to="/"
          class="inline-flex items-center gap-1.5 rounded-md bg-accent px-3.5 py-2 text-xs font-medium text-white hover:bg-accent-hover"
        >
          Abrir análise no mapa
          <ArrowRight class="h-3.5 w-3.5" />
        </NuxtLink>
        <NuxtLink
          to="/references"
          class="inline-flex items-center gap-1.5 rounded-md border border-border bg-surface px-3.5 py-2 text-xs font-medium text-ink hover:bg-surface-muted"
        >
          Auditar fontes (100% do catálogo)
        </NuxtLink>
      </div>
    </header>

    <!-- Pipeline: O LLM não calcula -->
    <section class="space-y-4">
      <div class="space-y-1">
        <h2 class="font-display text-xl font-semibold text-ink">
          Como funciona: o LLM não calcula
        </h2>
        <p class="text-sm text-muted">
          Separamos o cálculo científico (100% determinístico e testado offline) da
          camada opcional de linguagem natural.
        </p>
      </div>

      <div class="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <article
          v-for="item in pipelineSteps"
          :key="item.step"
          class="rounded-lg border border-border bg-surface p-4"
        >
          <div class="font-mono text-xs font-semibold text-accent">
            Etapa {{ item.step }}
          </div>
          <h3 class="mt-1.5 font-display text-base font-semibold text-ink">
            {{ item.title }}
          </h3>
          <p class="mt-1.5 text-xs leading-relaxed text-muted">
            {{ item.description }}
          </p>
        </article>
      </div>
    </section>

    <!-- 6 critérios -->
    <section class="space-y-4">
      <div class="space-y-1">
        <h2 class="font-display text-xl font-semibold text-ink">
          Os 6 critérios avaliados em cada rotação
        </h2>
        <p class="text-sm text-muted">
          Cada objetivo recebe peso de 0 a 1 conforme a sua prioridade, ajustado
          pela viabilidade térmica (calor e geada) e hídrica da região.
        </p>
      </div>

      <div class="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        <article
          v-for="crit in criteria"
          :key="crit.title"
          class="rounded-lg border border-border bg-surface p-4"
        >
          <component :is="crit.icon" class="h-5 w-5 text-accent" />
          <h3 class="mt-2.5 font-display text-base font-semibold text-ink">
            {{ crit.title }}
          </h3>
          <p class="mt-1 text-xs leading-relaxed text-muted">
            {{ crit.text }}
          </p>
        </article>
      </div>
    </section>

    <!-- Modos e Arquitetura -->
    <section class="grid gap-4 sm:grid-cols-2">
      <article class="rounded-lg border border-border bg-surface p-5">
        <div class="flex items-center gap-2">
          <Cpu class="h-5 w-5 text-accent" />
          <h2 class="font-display text-base font-semibold text-ink">
            Formulário determinístico vs. Conversa
          </h2>
        </div>
        <ul class="mt-3 list-disc space-y-2 pl-4 text-xs leading-relaxed text-muted">
          <li>
            <strong class="text-ink">Modo Formulário (padrão):</strong> roda
            sem nenhuma chave de IA, com progresso ao vivo por fonte NASA, cards
            comparativos e exportação em PDF, Markdown e JSON.
          </li>
          <li>
            <strong class="text-ink">Modo Conversa (opcional):</strong> quando
            <code>GOOGLE_API_KEY</code> está configurada no servidor, um grafo
            ADK conversa sobre o talhão, reutiliza o cache da sessão e responde
            perguntas de acompanhamento.
          </li>
        </ul>
      </article>

      <article class="rounded-lg border border-border bg-surface p-5">
        <div class="flex items-center gap-2">
          <Compass class="h-5 w-5 text-accent" />
          <h2 class="font-display text-base font-semibold text-ink">
            Uso local, self-hosted ou público
          </h2>
        </div>
        <ul class="mt-3 list-disc space-y-2 pl-4 text-xs leading-relaxed text-muted">
          <li>
            <strong class="text-ink">Local / Fazenda:</strong> suba com
            <code>uv run swath --serve</code> ou
            <code>docker compose up --build</code> na porta única
            <code>8765</code>, com cache local persistido em volume.
          </li>
          <li>
            <strong class="text-ink">Instância pública:</strong> preparada para
            rodar em contêiner único sem Node.js no runtime, com rate limit por
            IP e modo formulário aberto.
          </li>
        </ul>
      </article>
    </section>

    <!-- Fontes & Limitações -->
    <section class="grid gap-4 lg:grid-cols-2">
      <article class="rounded-lg border border-border bg-surface p-5">
        <div class="flex items-center gap-2">
          <Satellite class="h-5 w-5 text-accent" />
          <h2 class="font-display text-base font-semibold text-ink">
            Fontes de dados integradas
          </h2>
        </div>
        <ul class="mt-3 space-y-2 text-xs leading-relaxed text-muted">
          <li>
            <strong class="text-ink">Clima:</strong> NASA POWER (20 anos diários)
            + GPM IMERG (precipitação diária/mensal em grade ~10 km).
          </li>
          <li>
            <strong class="text-ink">Vegetação e talhão:</strong> MODIS
            MOD13Q1 (250 m) e HLS v2.0 Landsat/Sentinel (30 m) para detectar
            manchas recorrentes dentro do polígono.
          </li>
          <li>
            <strong class="text-ink">Solo e aquífero:</strong> SMAP L4 (umidade
            na zona radicular 0–100 cm) e GLDAS / GRACE-FO (tendência regional
            de água subterrânea).
          </li>
          <li>
            <strong class="text-ink">Economia agrícola:</strong> planilhas de
            custo variável da CONAB, preços estaduais/municipais (IBGE PAM) e
            estimativas documentadas.
          </li>
        </ul>
      </article>

      <article class="rounded-lg border border-warn/30 bg-surface p-5">
        <div class="flex items-center gap-2">
          <ShieldCheck class="h-5 w-5 text-warn" />
          <h2 class="font-display text-base font-semibold text-ink">
            Limitações honestas e aviso agronômico
          </h2>
        </div>
        <ul class="mt-3 list-disc space-y-2 pl-4 text-xs leading-relaxed text-muted">
          <li>
            <strong class="text-ink">Apoio à decisão:</strong> o Swath é uma
            ferramenta exploratória e não substitui o produtor nem o agrônomo
            local.
          </li>
          <li>
            <strong class="text-ink">Token Earthdata:</strong> sem
            <code>EARTHDATA_TOKEN</code> no servidor, locais inéditos usam
            apenas chuva do NASA POWER (~50 km) e ficam sem SMAP, HLS e GRACE-FO.
          </li>
          <li>
            <strong class="text-ink">Cobertura econômica:</strong> custos e
            preços da CONAB/IBGE aplicam-se apenas a talhões dentro do Brasil
            próximos aos painéis pesquisados.
          </li>
          <li>
            <strong class="text-ink">Cultivares e raças:</strong> a reação a
            nematoides varia por cultivar/híbrido; ressalvas específicas ficam
            listadas em <NuxtLink to="/references" class="text-accent hover:underline">/references</NuxtLink>.
          </li>
        </ul>
      </article>
    </section>

    <AppFooter />
  </main>
</template>
