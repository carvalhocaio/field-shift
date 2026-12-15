# 🌱 Field Shift

**Um agente que compara rotações de culturas usando dados de satélite e clima da NASA.**

Exploração do desafio [*Field Shift: Adapting Farms with NASA Data*](https://www.spaceappschallenge.org/2026/challenges/adapting-farms-with-nasa-data/)
(NASA Space Apps Challenge 2026), refeito fora da competição como um workflow de agentes com o
[Google Agent Development Kit (ADK)](https://github.com/google/adk-python).

O produtor descreve o talhão em linguagem natural: onde fica, o que planta hoje e o que mais importa para ele.
O Field Shift busca 20 anos de clima e 3 anos de NDVI daquele ponto, avalia todas as rotações viáveis do
calendário do Cerrado e entrega um relatório que compara a **rotação atual com três alternativas**. Para cada uma,
o relatório explica por que ela foi sugerida, que evidência a sustenta, quais benefícios e riscos ela tem e o que
ainda precisa ser validado em campo.

> [!IMPORTANT]
> É uma ferramenta de **apoio à decisão**, feita para explorar a ideia. Ela não substitui o produtor nem o
> agrônomo local. Os valores agronômicos do catálogo são indicativos.

---

## Sumário

- [Como funciona](#como-funciona)
- [O princípio: o LLM não calcula](#o-princípio-o-llm-não-calcula)
- [Dados da NASA](#dados-da-nasa)
- [Como as rotações são pontuadas](#como-as-rotações-são-pontuadas)
- [Exemplo de relatório](#exemplo-de-relatório)
- [Começando](#começando)
- [Configuração](#configuração)
- [Estrutura do projeto](#estrutura-do-projeto)
- [Testes](#testes)
- [Limitações conhecidas](#limitações-conhecidas)
- [Próximos passos](#próximos-passos)

---

## Como funciona

O grafo usa a **Workflow API** do ADK 2.x. Ela substitui o `SequentialAgent` e o `ParallelAgent`, que estão
marcados como *deprecated*.

```mermaid
flowchart LR
    U([Mensagem do produtor]) --> I[intake<br/><i>LLM · extrai o perfil</i>]
    I --> C[climate<br/><i>NASA POWER</i>]
    I --> V[vegetation<br/><i>MODIS NDVI</i>]
    C --> J{{nasa_data<br/>join}}
    V --> J
    J --> R[rotations<br/><i>pontuação determinística</i>]
    R --> S[strategist<br/><i>LLM · escreve o relatório</i>]
    S --> RV[reviewer<br/><i>LLM · confere contra os dados</i>]
    RV --> O([Relatório])

    classDef llm fill:#e8f0fe,stroke:#4285f4,color:#1a1a1a
    classDef det fill:#e6f4ea,stroke:#34a853,color:#1a1a1a
    class I,S,RV llm
    class C,V,J,R det
```

| Nó | Tipo | O que faz |
|---|---|---|
| `intake` | LLM, `temperature=0` | Transforma o texto livre em um `FieldProfile`: coordenadas, rotação atual mapeada para o catálogo, pesos de prioridade de 0 a 1 e restrições como "sem gado" ou "não quero algodão". |
| `climate` | função | Busca o diário do NASA POWER de 2005 a 2024 e calcula a climatologia mensal e as tendências. |
| `vegetation` | função | Busca o NDVI do MODIS e identifica os meses verdes e os de solo descoberto. Roda em paralelo com `climate`. |
| `rotations` | função | Enumera as rotações viáveis, dá nota a cada uma, ranqueia pelas prioridades e escolhe 3 alternativas diversas. |
| `strategist` | LLM | Escreve o relatório para o produtor a partir do JSON calculado. |
| `reviewer` | LLM | Confere cada número contra os dados, corta promessas e linguagem otimista demais e devolve a versão final. |

## O princípio: o LLM não calcula

O maior risco de um "agente agrônomo" é ele gerar conselhos plausíveis e errados. Por isso o Field Shift separa
as responsabilidades:

- **Números** vêm só dos nós determinísticos (`domain/`), que são testados e reproduzíveis.
- **Conhecimento agronômico** vem de um catálogo curado e versionado ([`crops.yaml`](src/field_shift/domain/crops.yaml)),
  nunca da memória do modelo.
- **Os LLMs** fazem o que fazem bem: entendem o pedido, explicam com clareza e revisam o texto. O estrategista
  tem uma regra inegociável: *usar apenas números que estão no JSON*. O revisor recebe o mesmo JSON e confere o
  rascunho contra ele.

## Dados da NASA

| Fonte | Resolução | O que vira no modelo | Acesso |
|---|---|---|---|
| [NASA POWER](https://power.larc.nasa.gov/) (MERRA-2), diário de 2005 a 2024 | ~0,5° (~50 km) | Chuva mensal, ET₀ de Hargreaves (FAO-56), balanço hídrico, dias com máxima ≥ 35 °C, dias com mínima ≤ 2 °C, umidade da zona radicular, maior veranico de dez a mar, início da estação chuvosa e sua tendência | API aberta |
| [MODIS MOD13Q1](https://modis.ornl.gov/data/modis_webservice.html) NDVI (ORNL DAAC) | 250 m, 16 dias | Meses com cobertura baixa (NDVI < 0,45), pico de verde, checagem do calendário declarado e de que o pixel é mesmo lavoura | API aberta |

Duas checagens usam o satélite contra o que o produtor declarou:

- **Calendário:** os meses no meio de cada ciclo precisam aparecer verdes no NDVI e os meses de pousio declarados
  precisam aparecer descobertos. Divergências viram um risco para o produtor conferir as datas de plantio e colheita.
- **É lavoura?** Um pixel que nunca fica verde (cidade, estrada) ou nunca seca (mata) não tem o ciclo de uma
  lavoura anual. Isso vira uma lacuna de informação no relatório.

As respostas HTTP são gravadas em [`fixtures/http`](fixtures/http). No modo `live` o projeto grava, no modo
`replay` só lê. Assim os testes e o talhão de exemplo rodam sem rede.

## Como as rotações são pontuadas

Cada rotação é um ano agrícola com até três slots no calendário do Cerrado:

```
verão (set–jan) → safrinha (jan–jul) → entressafra (cobertura que atravessa a seca)
```

O catálogo tem 13 culturas: soja, milho verão, milho safrinha, algodão de 1ª e de 2ª safra, sorgo, milheto,
crotalária, feijão-caupi, gergelim, girassol, nabo forrageiro e braquiária em consórcio. As combinações passam
por regras de calendário e de consórcio. Por exemplo: algodão de 1ª safra não deixa espaço para safrinha, e
braquiária só entra em consórcio com milho ou sorgo. As combinações que sobram recebem uma nota de 0 a 1 em seis
objetivos:

| Objetivo | Como é calculado |
|---|---|
| **Água** | Razão entre a chuva efetiva nos meses da cultura (mais a reserva do solo, para a safrinha) e a necessidade hídrica da cultura, atenuada pela tolerância à seca e pela demanda total do sistema. |
| **Solo** | Cobertura viva ponderada pela chuva (protege contra chuva erosiva), meses cobertos e palha (t/ha). |
| **Nitrogênio** | Fornecimento de N (leguminosas) menos a demanda (milho, algodão). |
| **Pragas** | Diversidade de famílias, presença de cultura supressora e, principalmente, a **hospedabilidade a *Pratylenchus*** do que cresce na entressafra (o pousio conta como 0,5). |
| **Renda** | Índice relativo de valor por hectare do catálogo. |
| **Forragem** | Só conta se o produtor tem gado. |

A **nota total** é a média ponderada pelas prioridades do produtor, multiplicada por uma **viabilidade climática**
que penaliza déficit hídrico, calor e geada na janela de cada cultura. As três alternativas mostradas têm segundas
safras diferentes entre si, para a comparação ser diversa. Riscos que valem para todas as rotações comparadas e as
regras regionais, como o vazio sanitário da soja em MT, aparecem uma vez só no relatório.

## Exemplo de relatório

Talhão de exemplo perto de Lucas do Rio Verde (MT), em (-12,8, -56,2). O produtor planta soja e milho safrinha,
quer mais palhada, os nematoides estão aumentando e ele não tem estrutura para algodão.

| Rotação | Viabilidade | Nota | Água | Solo | Nitrogênio | Pragas | Renda |
|---|:-:|:-:|:-:|:-:|:-:|:-:|:-:|
| Soja → Milho safrinha → pousio *(atual)* | 0,90 | 0,559 | 0,71 | 0,79 | 0,35 | 0,32 | 0,85 |
| Milho verão → Crotalária → pousio | 0,88 | **0,673** | 0,74 | 0,89 | 0,55 | 1,00 | 0,40 |
| Soja → Gergelim → pousio | 0,91 | 0,596 | 0,76 | 0,71 | 0,50 | 0,49 | 0,80 |
| Soja → Sorgo → Braquiária (consórcio) | 0,87 | 0,565 | 0,65 | 1,00 | 0,35 | 0,28 | 0,80 |

O que os dados da NASA mostram nesse ponto:

- O NDVI tem a assinatura clássica de soja seguida de milho safrinha: verde em janeiro, queda na colheita em
  fevereiro, verde de novo em abril e solo descoberto de julho a outubro.
- A chuva anual da metade recente da série é 23% menor que a da primeira metade, e o início das chuvas atrasou
  cerca de 3 dias. Como a grade do POWER é de ~50 km, isso é um indício a confirmar, não um fato.

O relatório completo gerado pelo agente está em [`docs/exemplo-relatorio.md`](docs/exemplo-relatorio.md).

## Começando

**Pré-requisitos:** Python 3.12+, [uv](https://docs.astral.sh/uv/) e uma chave do Gemini
([Google AI Studio](https://aistudio.google.com/apikey)).

```bash
git clone https://github.com/carvalhocaio/field-shift.git
cd field-shift
make sync
cp .env.example .env   # preencha GOOGLE_API_KEY
```

Rode o talhão de exemplo de ponta a ponta:

```bash
make demo
```

Ou descreva o seu próprio talhão:

```bash
uv run python -m field_shift.cli "Tenho 300 ha em Rio Verde, GO (-17.8, -50.9). Planto soja e milho safrinha, tenho gado e quero economizar água."
```

Ou explore o grafo, os eventos e o estado de cada nó na Dev UI do ADK:

```bash
make web
```

> [!NOTE]
> A primeira consulta de um ponto novo leva cerca de 2 minutos, porque a API do MODIS é lenta e o NDVI vem em
> várias páginas. As respostas ficam gravadas em `fixtures/http`, então as próximas consultas do mesmo ponto são
> instantâneas.

| Comando | O que faz |
|---|---|
| `make sync` | Instala as dependências com uv |
| `make test` | Roda os testes offline |
| `make lint` / `make format` | Ruff |
| `make demo` | Roda o talhão de exemplo com o Gemini |
| `make web` | Abre a Dev UI do ADK |

## Configuração

As variáveis ficam no `.env` (veja [`.env.example`](.env.example)):

| Variável | Padrão | Descrição |
|---|---|---|
| `GOOGLE_API_KEY` | | Chave do Gemini |
| `FIELD_SHIFT_MODEL` | `gemini-flash-latest` | Modelo dos três nós LLM |
| `FIELD_SHIFT_DATA_MODE` | `live` | `live` chama a NASA e grava as respostas; `replay` só lê as gravações |
| `FIELD_SHIFT_CLIMATE_START_YEAR` / `_END_YEAR` | `2005` / `2024` | Janela do NASA POWER |
| `FIELD_SHIFT_NDVI_YEARS` | `3` | Anos de NDVI, contados até o fim da janela climática |
| `FIELD_SHIFT_HTTP_TIMEOUT_SECONDS` | `90` | Timeout das chamadas à NASA |

## Estrutura do projeto

```
src/field_shift/
├── agent.py              # root_agent para a CLI e a Dev UI do ADK
├── cli.py                # roda uma vez pelo terminal
├── profile.py            # FieldProfile: o que o intake extrai
├── settings.py
├── agents/
│   ├── workflow.py       # o grafo (Workflow + JoinNode)
│   └── prompts.py        # intake, strategist, reviewer
├── data/
│   ├── http.py           # cliente JSON com gravação/replay
│   ├── power.py          # NASA POWER diário
│   └── modis.py          # MODIS NDVI via ORNL DAAC
└── domain/
    ├── climate.py        # climatologia, ET₀, veranicos, início das chuvas
    ├── vegetation.py     # resumo do NDVI
    ├── crops.yaml        # catálogo curado + regras regionais
    ├── crops.py
    └── rotations.py      # enumeração, regras de calendário, pontuação, comparação
```

## Testes

```bash
make test
```

A suíte roda **sem rede e sem chave**:

- **Dados:** gravação e replay do cliente HTTP, parsing do POWER e do MODIS.
- **Domínio:** ET₀ conferida com a tabela da FAO-56, climatologia do talhão gravado, regras de calendário e de
  consórcio, efeito das prioridades no ranking, penalidade de hospedeiras de nematoide, riscos comuns declarados
  uma vez e checagem de pixel que não é lavoura.
- **Workflow:** o grafo inteiro roda com LLMs roteirizados (`ScriptedLlm`). O teste verifica que o estrategista
  recebe exatamente o JSON calculado e que o revisor recebe os mesmos dados nas instruções.

## Limitações conhecidas

- **Calendário fixo do Cerrado**, só para o hemisfério sul. Outras regiões precisariam de slots derivados da
  própria climatologia.
- **Catálogo indicativo.** Necessidade hídrica, palha, hospedabilidade e renda precisam ser validados com
  pesquisa local, como Embrapa e Fundação MT.
- **Um ponto, não um talhão.** O POWER tem grade de ~50 km e o NDVI de 250 m mistura talhões vizinhos.
- **Sem análise de solo** (textura, MO, P/K, laudo nematológico) **e sem preços ou custos.**
- **Intake de um turno.** A mensagem precisa trazer local, rotação e prioridades de uma vez.

## Próximos passos

- [ ] Casos de avaliação com `adk eval` (prioriza água, tem gado, recusa algodão…) e medida da variação entre rodadas
- [ ] Intake em vários turnos, que pergunta o que faltar
- [ ] SMAP (umidade do solo), GPM IMERG (chuva) e GRACE-FO (água subterrânea) via `earthaccess`
- [ ] Polígono do talhão no lugar de um ponto, com a média de vários pixels de NDVI
- [ ] Análise de solo e laudo nematológico informados pelo produtor
- [ ] Rotações de dois anos (por exemplo, soja → milho + braquiária → soja → crotalária)

---

<sub>Dados: NASA POWER (NASA Langley Research Center) e MODIS MOD13Q1 (ORNL DAAC). Projeto de estudo, sem vínculo com a NASA nem com o Space Apps Challenge.</sub>
