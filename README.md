# Field Shift

[![CI](https://github.com/carvalhocaio/field-shift/actions/workflows/ci.yml/badge.svg)](https://github.com/carvalhocaio/field-shift/actions/workflows/ci.yml)

**Um agente que compara rotações de culturas usando dados de satélite e clima da NASA.**

*In English: [short summary](README.en.md).*

Exploração do desafio [*Field Shift: Adapting Farms with NASA Data*](https://www.spaceappschallenge.org/2026/challenges/adapting-farms-with-nasa-data/)
(NASA Space Apps Challenge 2026), refeito fora da competição como um workflow de agentes com o
[Google Agent Development Kit (ADK)](https://github.com/google/adk-python).

O produtor diz onde fica o talhão, o que planta hoje e o que mais importa para ele: num **formulário**, que não
precisa de chave nenhuma, ou numa **conversa** em linguagem natural, com a sua chave do Gemini. O Field Shift busca 20 anos de clima e 3 anos de NDVI daquele ponto, avalia todas as rotações viáveis do
calendário do Cerrado e entrega um relatório que compara a **rotação atual com três alternativas**. Para cada uma,
o relatório explica por que ela foi sugerida, que evidência a sustenta, quais benefícios e riscos ela tem e o que
ainda precisa ser validado em campo.

> [!IMPORTANT]
> É uma ferramenta de **apoio à decisão**, feita para explorar a ideia. Ela não substitui o produtor nem o
> agrônomo local. Os valores agronômicos do catálogo são indicativos: a página `/references` do `make mapa` e
> [`docs/catalogo-fontes.md`](docs/catalogo-fontes.md) mostram quais têm fonte publicada e quais são estimativas
> do projeto.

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
- [Avaliação com `adk eval`](#avaliação-com-adk-eval)
- [Limitações conhecidas](#limitações-conhecidas)
- [Roadmap](#roadmap)
- [Contribuindo](#contribuindo)
- [Licença](#licença)

---

## Como funciona

O grafo usa a **Workflow API** do ADK 2.x. Ela substitui o `SequentialAgent` e o `ParallelAgent`, que estão
marcados como *deprecated*.

```mermaid
flowchart LR
    U([Mensagem do produtor]) --> I[intake<br/><i>LLM · já dá para analisar?</i>]
    I --> G{gate}
    G -- perguntar --> Q([Pergunta ao produtor])
    G -- pronto --> X[extract<br/><i>LLM · extrai o perfil</i>]
    X --> K{check<br/><i>perfil pontuável?</i>}
    K -- perguntar --> Q
    K -- pronto --> A[analyze]
    A --> C[climate<br/><i>NASA POWER + GPM IMERG</i>]
    A --> V[vegetation<br/><i>MODIS NDVI + HLS 30 m</i>]
    A --> SO[soil<br/><i>SMAP L4</i>]
    A --> GW[groundwater<br/><i>GLDAS + GRACE-FO</i>]
    C --> J{{nasa_data<br/>join}}
    V --> J
    SO --> J
    GW --> J
    J --> R[rotations<br/><i>pontuação determinística</i>]
    R --> S[strategist<br/><i>LLM · escreve o relatório</i>]
    S --> RV[reviewer<br/><i>LLM · confere contra os dados</i>]
    RV --> O([Relatório])

    classDef llm fill:#e8f0fe,stroke:#4285f4,color:#1a1a1a
    classDef det fill:#e6f4ea,stroke:#34a853,color:#1a1a1a
    class I,X,S,RV llm
    class C,V,SO,GW,J,R,G,K,A det
```

| Nó | Tipo | O que faz |
|---|---|---|
| `intake` | LLM, `temperature=0` | Lê a conversa inteira e decide (`IntakeTurn`): ou pergunta o que falta (local, rotação atual ou objetivos), numa só mensagem, ou segue. |
| `gate` | função | Roteia: `perguntar` encerra o turno com a pergunta; `pronto` segue para a extração. |
| `extract` | LLM, `temperature=0` | Lê a conversa inteira e monta o `FieldProfile`: coordenadas, rotação mapeada para o catálogo, pesos de prioridade de 0 a 1 e restrições como "sem gado" ou "não quero algodão". Quando o produtor muda de ideia, vale o que disse por último. |
| `check` | função | Barra perfis que o pontuador não consegue usar (cultura fora do catálogo, calendário que se sobrepõe) e os transforma em pergunta. |
| `climate` | função | Busca o diário do NASA POWER de 2005 a 2024 e calcula a climatologia mensal e as tendências. Se o talhão é o mesmo de um turno anterior da sessão, reaproveita o que já está no estado. |
| `vegetation` | função | Busca o NDVI do MODIS e identifica os meses verdes e os de solo descoberto. Com contorno, lê também o HLS de 30 m dentro do talhão e procura manchas menos verdes. Roda em paralelo com `climate`. |
| `soil` | função | Busca a umidade da zona radicular do SMAP L4 e o ponto de murcha, e calcula a água que o solo guarda para a safrinha. Também roda em paralelo. |
| `groundwater` | função | Busca a água subterrânea do GLDAS, que assimila o GRACE/GRACE-FO, e calcula a tendência de 2005 a 2024. É contexto para irrigação e não entra nas notas. Também roda em paralelo. |
| `rotations` | função | Enumera as rotações viáveis, dá nota a cada uma, ranqueia pelas prioridades e escolhe 3 alternativas diversas. |
| `strategist` | LLM | Escreve o relatório para o produtor a partir do JSON calculado. |
| `reviewer` | LLM | Confere cada número contra os dados, corta promessas e linguagem otimista demais e devolve a versão final. |

### O modo formulário: o relatório sem LLM

A página do `make mapa` abre num formulário: o talhão desenhado no mapa (ou um ponto), o que se planta no verão,
na safrinha e na entressafra, os pesos de cada objetivo e as restrições. Preços, análise de solo, laudo
nematológico e observações são opcionais. O formulário monta o mesmo `FieldProfile` que o `extract` tira da
conversa ([`form.py`](src/field_shift/form.py)) e passa pelas mesmas checagens do `check`, então os erros são as
mesmas perguntas da conversa. A análise roda os mesmos passos dos nós `climate`, `vegetation`, `soil`,
`groundwater` e `rotations`, sem o grafo e sem modelo ([`analysis.py`](src/field_shift/analysis.py)); um teste
confere que, para o mesmo perfil, ela dá o mesmo JSON que a conversa entrega ao `strategist`.

O relatório é montado direto desse JSON ([`report.py`](src/field_shift/report.py)), nas mesmas seções que o
`strategist` escreve, com frases fixas em volta dos números. Um teste faz a conferência do `reviewer`: todo número
do texto precisa existir no JSON. O texto é menos fluido que o do Gemini (as frases de evidência e de risco vêm do
domínio como estão, e "por que foi sugerida" só lista as prioridades que a alternativa melhora), mas não tem como
citar um número que a análise não tenha. O botão "Imprimir ou salvar em PDF" imprime só o relatório.

Sem a chave do Gemini no servidor, a aba "Conversa" fica desativada e só o formulário aparece.

### A conversa

Cada mensagem do produtor roda o grafo de novo na mesma sessão. O `intake` e o `extract` usam
`include_contents="default"` para ler o histórico (nós LLM de um `Workflow` só veem a própria entrada por padrão),
então o agente não pergunta o que já foi dito e, depois do relatório, entende pedidos como *"e se renda for o que mais importa?"*: atualiza o perfil e
o grafo refaz a pontuação e o relatório sem buscar os dados da NASA de novo. Uma pergunta sobre o relatório (*"por
que a crotalária ficou à frente?"*) não refaz nada: o `intake` responde `responder` e o nó `answer` responde direto,
em poucas linhas, lendo a análise e o último relatório. O relatório completo só volta quando o produtor pede.

```
você> Quero ideias de rotação para minha fazenda.
agente> Para analisar com dados da NASA, me conte o município (para o clima local), o que você planta no
        verão e depois dele, e o que mais quer melhorar: renda, palhada, água...
você> Fica em Sorriso, MT. Soja e depois milho safrinha. Quero mais renda e menos nematoide.
agente> (relatório)
você> E se eu não puder plantar milho na safrinha?
agente> (relatório refeito, sem chamar a NASA de novo)
você> Por que a crotalária ficou à frente?
agente> (resposta curta, com os números da análise)
```

A conversa fica guardada num SQLite local, o mesmo do `adk web` (`src/field_shift/.adk/session.db`), e pode ser
retomada em outro dia, no terminal ou na Dev UI. `make sessoes` lista as conversas com a data e o talhão, e
`make retomar` continua a mais recente, com o perfil e os dados da NASA já buscados:

```
$ make retomar
Retomando a conversa 94da2616-...  17/12/2026 09:17  Lucas do Rio Verde.
você> E se renda for o que mais importa?
```

Para guardar em outro banco, `FIELD_SHIFT_SESSION_URI` aceita os mesmos endereços que `adk web
--session_service_uri` (`sqlite:///caminho.db`, `memory://` ou, instalando o SQLAlchemy e o driver, outro banco); `make web` repassa a
variável quando ela está no ambiente.

## O princípio: o LLM não calcula

O maior risco de um "agente agrônomo" é ele gerar conselhos plausíveis e errados. Por isso o Field Shift separa
as responsabilidades:

- **Números** vêm só dos nós determinísticos (`domain/`), que são testados e reproduzíveis.
- **Conhecimento agronômico** vem de um catálogo curado e versionado ([`crops.yaml`](src/field_shift/domain/crops.yaml)),
  nunca da memória do modelo.
- **Os LLMs** fazem o que fazem bem: entendem o pedido, explicam com clareza e revisam o texto. O estrategista
  tem uma regra inegociável: *usar apenas números que estão no JSON*. O revisor recebe o mesmo JSON e confere o
  rascunho contra ele.
- **Sem LLM nenhum**, o formulário chega ao mesmo JSON e o relatório é montado direto dele: o LLM melhora o texto e
  a conversa, mas nenhum número depende dele.

## Dados da NASA

| Fonte | Resolução | O que vira no modelo | Acesso |
|---|---|---|---|
| [NASA POWER](https://power.larc.nasa.gov/) (MERRA-2), diário de 2005 a 2024 | ~0,5° (~50 km) | ET₀ de Hargreaves (FAO-56), dias com máxima ≥ 35 °C, dias com mínima ≤ 2 °C, umidade da zona radicular. Chuva, veranicos e início das chuvas só quando o IMERG não está disponível | API aberta |
| [GPM IMERG](https://gpm.nasa.gov/data/imerg) Final Run V07, diário de 2005 a 2024 (GES DISC) | 0,1° (~10 km) | Chuva mensal e anual, balanço hídrico (chuva − ET₀), tendência da chuva anual, maior veranico de dez a mar, início da estação chuvosa e sua tendência | [API de séries do Giovanni](https://api.giovanni.earthdata.nasa.gov/), com o IMERG mensal por OPeNDAP como reserva; [conta Earthdata](https://urs.earthdata.nasa.gov/users/new) |
| [SMAP L4](https://nsidc.org/data/spl4smgp) SPL4SMGP V8, umidade da zona radicular (0–100 cm), dias 1, 11 e 21 de fev a jun, 2016 a 2024 (NSIDC) | 9 km | Água prontamente disponível para a safrinha quando as chuvas acabam (média e ano mais seco), no lugar de uma reserva fixa | OPeNDAP na nuvem do Earthdata, mesma conta |
| [GLDAS 2.2 CLSM](https://disc.gsfc.nasa.gov/datasets/GLDAS_CLSM025_DA1_D_2.2/summary) com assimilação do [GRACE/GRACE-FO](https://grace.jpl.nasa.gov/), água subterrânea diária de 2005 a 2024 (GES DISC) | 0,25° (~28 km); o GRACE vê ~300 km | Tendência da água subterrânea da região (mm de água por ano), comparada à oscilação de cada ano entre as chuvas e a seca. Contexto para irrigação, fora das notas | API de séries do Giovanni, mesma conta |
| [HLS v2.0](https://www.earthdata.nasa.gov/data/projects/hls) (HLSL30 + HLSS30: Landsat 8/9 e Sentinel-2), cenas de 2024 com até 30% de nuvem (LP DAAC) | 30 m | Só com contorno: NDVI de cada pixel do talhão com a lavoura fechada e as manchas que ficam menos verdes (área, lado do talhão, se formam uma mancha contínua). Contexto para ir a campo, fora das notas | COGs na nuvem do Earthdata, lidos por faixa de bytes; mesma conta, com o aplicativo *LP DAAC Data Pool* autorizado |
| [MODIS MOD13Q1](https://modis.ornl.gov/data/modis_webservice.html) NDVI (ORNL DAAC) | 250 m, 16 dias | Meses com cobertura baixa (NDVI < 0,45), pico de verde, checagem do calendário declarado e de que o pixel é mesmo lavoura | API aberta |

**Por que o IMERG.** O IMERG combina satélites de micro-ondas e infravermelho com pluviômetros numa grade cinco
vezes mais fina que a do POWER. No talhão de exemplo, a chuva média anual sobe de 1.495 mm (POWER) para 1.917 mm
(IMERG), mais perto das normais da região. A "queda de 23% na chuva" que o POWER mostrava some com o IMERG
(−0,5%): era um artefato da grade grossa, e o relatório deixou de alertar para ela.

Com o IMERG diário, os indicadores diários também saem da grade de ~10 km. No talhão de exemplo, o POWER mostrava o
início das chuvas atrasando 3 dias na segunda metade da série (30/09 para 03/10); com o IMERG, ele fica em 24/09
nas duas metades. O maior veranico de dezembro a março quase não muda (3,6 dias no POWER, 3,8 no IMERG).

A série diária vem da API de séries do Giovanni: os 7.305 dias de um pixel numa única requisição, com o mesmo token
do Earthdata. O serviço de séries da própria GES DISC (data rods) continua fora do ar. Pontos na mesma célula de 0,1°
usam a mesma série gravada. Se o Giovanni falhar, o agente usa o IMERG mensal por OPeNDAP (uma requisição por mês,
até seis em paralelo, com novas tentativas quando a GES DISC responde 503), e aí o início das chuvas e os veranicos
voltam a vir do POWER. Sem `EARTHDATA_TOKEN`, ou com os dois serviços fora do ar, o agente segue só com o POWER e
avisa nas lacunas do relatório.

**Por que o SMAP.** A safrinha é plantada no fim das chuvas e termina o ciclo com a água que ficou no solo. O
modelo usava uma reserva fixa de 80 mm para todo talhão. Agora ela vem do SMAP L4, que assimila as medidas do
satélite SMAP num modelo de solo: a umidade da zona radicular menos o ponto de murcha do próprio modelo
(SPL4SMLM), vezes 1.000 mm, vezes 0,5 (a fração que a planta usa sem estresse, pela FAO-56). O valor usado é o do
primeiro mês da safrinha com balanço hídrico negativo. No talhão de exemplo são cerca de 91 mm em maio, na média,
e 67 mm no ano mais seco. Sem o SMAP, o agente volta aos 80 mm e avisa nas lacunas.

**Por que o GRACE-FO, e por que pelo GLDAS.** Os satélites GRACE e GRACE-FO pesam a água guardada no solo e nos
aquíferos pela variação da gravidade, mas enxergam blocos de ~300 km e não separam a água subterrânea da umidade
do solo. O GLDAS 2.2 (modelo Catchment) assimila o total medido por eles e o reparte em camadas numa grade de
0,25°. A camada de água subterrânea (GWS) vem da API de séries do Giovanni, com o mesmo token e numa única
requisição. O agente tira a média de cada ano e ajusta uma reta: com |inclinação / erro padrão| ≥ 2, a tendência
é de queda ou de alta; abaixo disso, estável. No talhão de exemplo, a água subterrânea cai 5,3 mm por ano (cerca
de 100 mm de 2005 a 2024), contra uma oscilação de 343 mm entre as chuvas e a seca a cada ano, e 2024 foi o ano
mais baixo. O relatório diz que o número vale para o aquífero da região, não para o poço do talhão, e sugere
conferir a outorga e o nível do poço antes de contar com essa água. Sem o dado, o relatório não fala de água
subterrânea.

**Ponto ou contorno.** O produtor pode dar um ponto, o município ou o contorno do talhão (os cantos, ou um
GeoJSON exportado do GPS ou do Google Earth). Com contorno, o agente pede ao MODIS uma grade em volta do talhão e
faz a média, data a data, dos pixels de 250 m cujo centro cai dentro do polígono. No talhão de teste de 236 ha são
39 pixels. Ele também conta os pixels de dentro que não têm ciclo de lavoura (uma reserva, a sede ou um contorno
largo demais) e avisa nas lacunas. Chuva (IMERG, 10 km), solo (SMAP, 9 km), água subterrânea (GLDAS, 28 km) e temperatura (POWER, 50 km) usam o
centroide do polígono, calculado pelo código e não pelo LLM: um talhão típico cabe num único pixel desses
produtos.

**Por que o HLS.** O pixel do MODIS tem 5,4 ha: diz se o talhão segue o calendário de soja e safrinha, mas não
mostra o que acontece dentro dele. O HLS junta Landsat 8/9 e Sentinel-2 na mesma grade de 30 m (0,09 ha), com a
mesma correção de reflectância, e vê o talhão a cada 2 ou 3 dias quando não há nuvem. Os arquivos são GeoTIFFs
otimizados para leitura parcial (COG): o agente lê o cabeçalho e só os blocos de 256 × 256 pixels que cobrem o
talhão, nas bandas do vermelho e do infravermelho próximo e na máscara de nuvem (Fmask), sem GDAL. Ele usa as
cenas em que pelo menos 70% do talhão está sem nuvem e, entre elas, as com a lavoura fechada (NDVI mediano do
talhão ≥ 0,6). Um pixel é fraco quando o seu NDVI nessas cenas fica 0,10 ou mais abaixo da mediana do talhão; o
agente diz em que lado do talhão estão os pixels fracos e se formam uma mancha contínua ou pontos espalhados. No
talhão de teste de 236 ha (2.625 pixels), 2024 teve 47 cenas limpas e 6 com o milho safrinha fechado, de março a
maio. O NDVI típico foi 0,83, e 12,1 ha (5%) ficaram em 0,44: uma faixa contínua na borda norte, para o noroeste.
O satélite não diz a causa (compactação, faixa arenosa, nematoide, falha de plantio, outra lavoura ou estrada);
diz onde caminhar primeiro. A primeira leitura de um talhão leva cerca de 2 minutos: o LP DAAC demora ~10 s para
validar o token e depois responde em ~1 s com o cookie da sessão, e mais de 6 cenas em paralelo só o deixam mais
lento. Depois, a janela de NDVI de cada cena fica gravada (não os bytes da imagem).

**Mapa e conversa na mesma página.** `make mapa` abre uma página local com imagem de satélite de um lado e a
conversa com o agente do outro. O produtor vai até a fazenda, desenha o talhão (polígono ou retângulo) e escreve o
que planta: o contorno em GeoJSON vai junto com a mensagem, sem copiar e colar. A página mostra a área, o centro e, como pontos amarelos, os pixels de 250 m do NDVI que caem dentro do
contorno. Assim dá para ver, antes da análise, se o desenho pegou reserva, sede ou estrada. Ela também avisa quando
o talhão é menor que um pixel ou passa de 10 km do centro. A conta é feita pelo mesmo código do agente: a grade
global do MODIS é calculada localmente, sem chamar a NASA, e um teste confere que ela é a mesma que o serviço da
ORNL devolve. A página usa Leaflet e Leaflet-Geoman (jsDelivr, com hash de integridade) e imagens da Esri.

**Referências.** O link "Referências" da página abre `/references`, com todo o conhecimento agronômico que o
agente usa, escrito para o produtor e o agrônomo, não para o programador: o que cada produto de satélite mede e
para que serve, como cada nota é calculada (água, solo, nitrogênio, pragas, renda, forragem, viabilidade e o plano
de dois anos), cada valor do catálogo com a sua fonte ou marcado como estimativa, as divergências registradas e a
bibliografia completa. A página é gerada das mesmas constantes, do mesmo catálogo e dos mesmos arquivos de preço
que o agente usa ([`references.py`](src/field_shift/references.py)): quando uma regra ou um valor muda, ela muda
junto, e um teste confere que cada valor e cada fonte do catálogo aparece nela.

Enquanto o agente trabalha, a página mostra cada etapa assim que ela começa (clima, vegetação, solo, água
subterrânea, comparação, relatório, revisão). O servidor roda um turno do agente por mensagem e devolve uma linha
JSON por etapa e, no fim, a resposta. A resposta aparece formatada: títulos, listas e tabelas, com o HTML do texto
escapado antes. A conversa fica no mesmo banco do `make chat`, então aparece no `make sessoes` e pode ser retomada
no terminal com `make retomar`. O navegador guarda o id da sessão e o histórico, e o botão "Nova conversa" começa
outra. A conversa precisa da chave do Gemini no `.env`, como o `make chat`; o formulário, ao lado, funciona sem
ela (veja [O modo formulário](#o-modo-formulário-o-relatório-sem-llm)).

Duas checagens usam o satélite contra o que o produtor declarou:

- **Calendário:** os meses no meio de cada ciclo precisam aparecer verdes no NDVI e os meses de pousio declarados
  precisam aparecer descobertos. Divergências viram um risco para o produtor conferir as datas de plantio e colheita.
- **É lavoura?** Um pixel que nunca fica verde (cidade, estrada) ou nunca seca (mata) não tem o ciclo de uma
  lavoura anual. Isso vira uma lacuna de informação no relatório.

As respostas HTTP são gravadas em [`fixtures/http`](fixtures/http). No modo `live` o projeto grava, no modo
`replay` só lê. Assim os testes e o talhão de exemplo rodam sem rede.

## Como as rotações são pontuadas

Cada rotação é um ano agrícola com até três slots no calendário do Cerrado (os planos de dois anos, mais abaixo,
alternam duas delas):

```
verão (set–jan) → safrinha (jan–jul) → entressafra (cobertura que atravessa a seca)
```

Esses meses são os do Cerrado de Mato Grosso e Goiás, onde as chuvas começam em média no fim de setembro. Em outro
lugar, as janelas seguem a chuva do ponto: o início médio das chuvas dos 20 anos (o primeiro dia com 30 mm em 5
dias e 60 mm nos 30 seguintes) desloca todas elas em meses inteiros, até dois. Em Luís Eduardo Magalhães, BA, as
chuvas começam em média em 26/10, então a soja fica de novembro a fevereiro e a safrinha de março a julho, já na
seca. No hemisfério norte tropical, como em Roraima, as janelas andam mais seis meses. O deslocamento só vale onde
há inverno seco (menos de 40 mm por mês nos três meses mais secos): onde chove o ano todo, quem marca o plantio é
a temperatura, as janelas ficam as do catálogo e o relatório abre com um aviso. Acima de 23° N o agente não
analisa, porque lá o limite é o inverno frio.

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
| **Pragas** | Diversidade de famílias, presença de cultura supressora e, principalmente, a **hospedabilidade aos nematoides** do que cresce depois do verão (o pousio conta como 0,5). Sem laudo, vale o nematoide das lesões (*Pratylenchus*); com laudo, as espécies confirmadas. |
| **Renda** | Margem por hectare no ano (receita menos custo variável), como fração da maior margem entre as rotações avaliadas para o talhão: 1 é a mais lucrativa dali. Veja [Preços e custos](#preços-e-custos). |
| **Forragem** | Só conta se o produtor tem gado. |

A **nota total** é a média ponderada pelas prioridades do produtor, multiplicada por uma **viabilidade climática**
que penaliza déficit hídrico, calor e geada na janela de cada cultura. As três alternativas mostradas têm segundas
safras diferentes entre si, para a comparação ser diversa. Riscos que valem para todas as rotações comparadas e as
regras regionais, como o vazio sanitário da soja em MT, aparecem uma vez só no relatório.

Cada alternativa também carrega `versus_current`: a diferença de cada nota, e da nota total, em relação à rotação
atual. Assim o relatório diz explicitamente o que a alternativa ganha e o que ela **perde** em relação ao que o
produtor já faz. Por exemplo, trocar o algodão safrinha por crotalária melhora pragas e nitrogênio, mas custa renda.

### Preços e custos

A renda de cada cultura é uma margem em reais: produtividade esperada vezes o preço, menos o custo variável da
lavoura (semente, adubo, defensivos, operações, juros do custeio). Custos fixos, como depreciação e arrendamento,
ficam de fora porque não mudam com a rotação escolhida.

| Dado | Fonte |
|---|---|
| Produtividade esperada e custo variável | Planilhas de custo de produção da [CONAB](https://www.gov.br/conab/pt-br/atuacao/informacoes-agropecuarias/custos-de-producao/planilhas-de-custos-de-producao), do painel mais próximo do talhão que tem a cultura (Sorriso, Rio Verde, Barreiras, Primavera do Leste...), safra 2024 em diante; a mais de 1.500 km, a cultura fica sem margem |
| Preço | O que o produtor informar na conversa; se não informar, a média das últimas 52 semanas do preço recebido pelo produtor no estado do talhão (ou, se ele não tem cotação da cultura, no do painel da CONAB mais próximo, com aviso no relatório), da série semanal de [Preços Agropecuários da CONAB](https://portaldeinformacoes.conab.gov.br/precos-agropecuarios.html), com a semana mais barata e a mais cara; para girassol e gergelim, que a CONAB não cota, o preço médio do último ano da [Produção Agrícola Municipal do IBGE](https://sidra.ibge.gov.br/tabela/5457) (valor da produção dividido pela quantidade). Os dois são levados ao município do talhão pela diferença entre o preço do município e o do estado na mesma tabela do IBGE |
| Culturas sem planilha da CONAB | Gergelim: custo da Embrapa Amazônia Oriental (Paragominas, PA, 2023) e produtividade conferida com a CONAB. Feijão-caupi: produtividade de 1.080 kg/ha do painel de feijão de 2ª safra da CONAB em Sorriso (2021) e custo desse painel levado a 2026 pela alta do milho safrinha da CONAB em Sorriso. Crotalária e braquiária: custo da Embrapa Agropecuária Oeste (Dourados, 2020), levado a 2026 do mesmo jeito pelo painel de Dourados. Nabo forrageiro: custo de um ensaio da Embrapa Trigo na Região Sul (notícia de 2025). Milheto: custo estimado pelo projeto. Os custos levados a 2026 e os estimados ficam marcados no relatório ([`economics_estimates.yaml`](src/field_shift/domain/economics_estimates.yaml)) |

Custos e preços são do Brasil, então um talhão fora do país fica sem margem, e a renda não entra na nota. O contorno
é a [malha territorial do IBGE](https://servicodados.ibge.gov.br/api/docs/malhas?versao=3) de qualidade máxima
([`brazil_outline.json`](src/field_shift/domain/brazil_outline.json), gerado por `make fronteira`): as malhas mais
simples põem cidades gêmeas da fronteira, como Santana do Livramento e Rivera, do lado errado. Sem isso, um talhão
na Bolívia a 360 km de Campo Novo do Parecis recebia preços e custos de Mato Grosso. O estado do talhão vem da
malha dos estados do IBGE, de qualidade intermediária
([`brazil_states.json`](src/field_shift/domain/brazil_states.json)): antes o preço era o do estado do painel mais
próximo, e um talhão em Vilhena (RO) recebia o preço de Mato Grosso. A malha intermediária tem um quarto do tamanho
da máxima, então um talhão a cerca de um quilômetro da divisa pode receber o preço do vizinho.

`make economia` baixa as planilhas e a série de preços da CONAB, consulta o IBGE e grava
[`economics.yaml`](src/field_shift/domain/economics.yaml), com o painel, a safra e o mês de referência de cada
custo e o período de cada preço. O agente só lê esse arquivo, então uma análise não depende de a CONAB ou o IBGE
estarem no ar. Com o preço da CONAB vem também a margem na semana mais barata e na mais cara do ano: em MT, a soja
foi de R$ 102 a R$ 142 a saca nas 52 semanas até 11/12/2026, e a margem da soja de R$ 1,8 mil a R$ 4,2 mil por
hectare.

O preço vai do estado para o município. A CONAB tem série semanal só por estado (a de preço recebido por
município só tem dezembro de 2025), e os preços regionais do IMEA para Mato Grosso não são publicados para
download. Mas o IBGE publica todo ano, para cada município, quanto se colheu de cada cultura e quanto isso valeu,
e a divisão dá o preço médio recebido ali. `make economia` grava em
[`municipal_prices.yaml`](src/field_shift/domain/municipal_prices.yaml) a razão entre esse preço e o do estado,
para os municípios que colheram ao menos 500 t da cultura, e descarta razões mais de 30% longe de 1, que são
erro de dado. A análise aplica a razão do município mais próximo do talhão (até 40 km do centro dele, no mesmo
estado) à média de 52 semanas da CONAB, que guarda a semana mais recente e ganha a diferença local. Em MT, a soja
vai de 0,92 a 1,18 vez o preço do estado conforme o município; em Lucas do Rio Verde fica 1% acima, e o algodão, 5%
acima. A diferença é a média do último ano do IBGE (2025), e o relatório avisa que a de outra safra pode ser
outra.

Um preço de milho dito pelo produtor vale para milho verão e safrinha. Algodão é cotado em arroba de pluma, com a
produtividade de pluma da CONAB, venha o preço do produtor ou da CONAB; a receita do caroço fica de fora. Só no
preço de reserva do IBGE o algodão entra em caroço, com a produtividade de caroço do próprio IBGE.
Quando um custo vem de painel a mais de 400 km ou de estimativa, o relatório põe isso nas lacunas.

### Planos de dois anos

O produtor raramente troca a rotação inteira; o mais comum é intercalar um ano de quebra. Por isso o comparador
também monta **planos de dois anos**: a rotação atual no ano 1 e outra rotação do catálogo no ano 2, alternando.
Cada objetivo é a média dos dois anos, exceto pragas: o ano com a melhor quebra pesa 70% e o pior, 30%. A Embrapa
Soja ([Circular Técnica 202](https://www.infoteca.cnptia.embrapa.br/infoteca/bitstream/doc/1164703/1/Circ-Tec-202.pdf))
registra que uma safra de verão sem hospedeira do nematoide de cisto já permite voltar com a soja no ano seguinte,
então um ano de quebra a cada dois vale quase tanto quanto quebrar todo ano.

O relatório mostra até dois planos, com segundas safras diferentes, e só os que superam repetir a rotação atual
todo ano. Cada plano traz `versus_current` e `versus_best_one_year`; quando uma alternativa repetida todo ano tem
nota maior, o relatório diz isso, e o plano aparece como o meio-termo que mantém a rotação atual em metade dos
anos. No talhão de exemplo, o plano padrão põe soja → crotalária no ano 2; com nematoide de cisto no laudo, o ano 2
vira milho verão → crotalária, porque o milho não hospeda o cisto.

### Análise de solo e laudo nematológico

O produtor pode colar na conversa os resultados da análise de solo e do laudo nematológico. O `extract` converte
as unidades (MO em g/dm³ vira %, K em cmolc/dm³ vira mg/dm³) e nunca registra nematoide que o produtor só suspeita.

| Dado | O que muda |
|---|---|
| **Laudo nematológico** | A nota de pragas usa as espécies confirmadas: nematoide das lesões (*Pratylenchus brachyurus*), de cisto (*Heterodera glycines*) e de galhas (*Meloidogyne*). O milho multiplica o das lesões, mas não o de cisto; com cisto no laudo, a soja ganha o aviso de cultivar resistente. Espécie confirmada vira risco mesmo sem ser prioridade. O reniforme e outras espécies vão para as lacunas. |
| **Argila** | Confere o solo que o SMAP supõe: se o ponto de murcha do modelo não bate com a textura da análise, o relatório avisa que a reserva de água da safrinha pode não representar o talhão. |
| **V%** | Abaixo de 50%, um aviso para o talhão todo: a correção da acidez vem antes da escolha da rotação e é definida com o agrônomo. O relatório nunca traz doses. |
| **MO, P, K, pH** | Contexto citado no relatório, sem mudar a pontuação. |

A hospedabilidade de cada cultura a cada nematoide é **indicativa**, como o resto do catálogo, e varia com a
cultivar (há soja resistente a raças do nematoide de cisto e milheto, como o ADR 300, que hospeda mal o de galhas).

### Fontes do catálogo

Cada valor que pontua uma rotação tem fonte publicada ou fica marcado como estimativa do projeto. As fontes ficam
registradas uma vez no topo do [`crops.yaml`](src/field_shift/domain/crops.yaml), e cada cultura diz, campo a
campo, qual publicação sustenta o valor, em que página do PDF e se a fonte **apoia** ou **diverge**. Quando
diverge, a nota explica por que o valor foi mantido. `make catalogo-fontes` gera
[`docs/catalogo-fontes.md`](docs/catalogo-fontes.md), e um teste falha se o documento ficar defasado.

Hoje 134 de 143 valores têm fonte: hospedabilidade a nematoides (Embrapa Soja, Embrapa Agropecuária Oeste, Embrapa
Gado de Corte), água no ciclo das culturas de grão e sensibilidade à seca, ao calor e à geada de milho, soja,
algodão, sorgo e girassol (FAO Irrigation and Drainage Paper 66), palha das plantas de cobertura (Embrapa Cerrados
e o ensaio de Pacheco et al. em Goiás), palha e nitrogênio do milho (Embrapa Milho e Sorgo), água, seca, clima, palha e
nematoides do feijão-caupi (Embrapa Meio-Norte), palha do girassol (Embrapa Soja), água, clima e nematoides do gergelim (Embrapa Algodão, um ensaio
na Chapada do Apodi e Notarantonio et al., PAB 2026), seca, clima e forragem do milheto (Embrapa Milho e Sorgo),
nitrogênio exigido pelo feijão-caupi (Embrapa Rondônia e Embrapa Amazônia Ocidental) e pelo gergelim (Embrapa
Algodão), seca da crotalária (Embrapa Agropecuária Oeste) e nematoides de cisto e de galhas, seca e forragem da
braquiária (Embrapa Agropecuária Oeste e Embrapa Algodão), calor e geada da braquiária (capítulo da UFMG) e
nematoide das lesões no nabo forrageiro (Tavares-Silva et al., Summa Phytopathologica 2017), calor, geada e
nitrogênio deixado pelo nabo (USDA NRCS e Silva et al., Revista Brasileira de Milho e Sorgo 2006), seca do nabo
(Moura et al., Plants 2024, em Rio Verde), água no ciclo do nabo (Fietz et al., Embrapa Agropecuária Oeste, num
lisímetro em Dourados), calor e geada da crotalária (Patterson, Weed Science 1982), calor da soja, do milho, do
algodão, do girassol e do caupi (FAO 66, Embrapa Soja, Embrapa Milho e Sorgo e Embrapa Meio-Norte), nitrogênio
exigido pela soja, pelo algodão e pelo girassol (Embrapa Soja, Embrapa Algodão e Embrapa Cerrados), nitrogênio
preso pela palha das gramíneas e do milho (Embrapa Algodão), palha do algodão (Embrapa Algodão), seca da soja e
geada do girassol (FAO 66), galhas na soja (Embrapa Soja), nematoide de cisto no caupi e no nabo (Embrapa Clima
Temperado) e na crotalária (Schidlowski, UEL 2016), nitrogênio deixado pelo caupi (Embrapa Meio-Norte) e forragem
do milho, do sorgo, do girassol, do caupi e da crotalária, que é tóxica ao gado (Embrapa Milho e Sorgo, Embrapa
Soja, Embrapa Meio-Norte e Pesquisa Veterinária Brasileira 2024), galhas no girassol (Embrapa Soja), nitrogênio
exigido pela crotalária (Embrapa Agrobiologia), nitrogênio deixado pelo girassol (Embrapa Clima Temperado) e água
no ciclo da crotalária (C. juncea em lisímetro, Irriga 2016), nitrogênio exigido pelo nabo (Ageitec, Embrapa) e
forragem do gergelim e do nabo (Embrapa Agrossilvipastoril, anuário COMIGO 2020) e nitrogênio exigido pela
braquiária (Consórcio milho-braquiária, Embrapa Agropecuária Oeste 2013). Os 9 valores restantes são estimativas:
forragem de soja e algodão (3), nitrogênio deixado pelo algodão e pelo gergelim (3), palha do gergelim (1), água no
ciclo da braquiária (1) e nematoide de cisto no gergelim (1). O catálogo não tem mais um índice de renda: a renda vem só da margem em reais, e sem
margem não entra na nota. A fonte confirma a direção e a ordem de grandeza; a escala de 0 a 1 é do projeto.

Sem um agrônomo para revisar o catálogo, a regra é seguir a fonte publicada: onde ela contradiz o valor, o valor
muda para o que ela mediu. Foram dezenove mudanças:

| Cultura | Valor | Antes | Agora | Por quê |
|---|---|---|---|---|
| Milheto | Pratylenchus | 0,8 | 0,5 | Hospeda menos que milho e braquiária; o ADR 300 serve de testemunha resistente |
| Algodão (1ª e 2ª) | Pratylenchus | 0,4 | 0,7 | A Embrapa o lista, junto com o milho, entre as boas hospedeiras |
| Nabo forrageiro | Meloidogyne | 0,6 | 0,2 | A Embrapa o indica para reduzir M. javanica e M. incognita |
| Sorgo | Água no ciclo | 380 mm | 450 mm | A FAO dá de 450 a 750 mm para o sorgo de 110 a 130 dias |
| Braquiária | Palha | 8 t/ha | 7 t/ha | A U. ruziziensis após a soja chegou a 6,2 e 7,0 t/ha em Goiás; 11 t/ha só com U. brizantha |
| Nabo forrageiro | Palha | 3 t/ha | 2 t/ha | A Embrapa Cerrados mediu 1,9 t/ha na entressafra |
| Soja | Palha | 3 t/ha | 5 t/ha | A Embrapa Milho e Sorgo registra 5,4 t/ha de palhada de soja |
| Sorgo | Palha | 5 t/ha | 3 t/ha | A Embrapa Cerrados mediu 2,8 t/ha na entressafra |
| Crotalária | Palha | 6 t/ha | 2 t/ha | A Embrapa Cerrados mediu 2,3 t/ha na entressafra, com reciclagem lenta |
| Crotalária | N deixado | 0,8 | 0,5 | O milho seguinte ainda precisa de N em cobertura |
| Milheto | N exigido | 0,2 | 0,5 | O milheto exige mais N e compete pelo nitrogênio com o milho seguinte |
| Gergelim | Água no ciclo | 300 mm | 500 mm | Consumiu 502 mm na Chapada do Apodi; a Embrapa Algodão dá o máximo com 500 a 650 mm |
| Gergelim | Meloidogyne | 0,7 | 0,1 | Oito genótipos foram maus hospedeiros de M. javanica, com menos de 10% da reprodução na soja |
| Gergelim | Pratylenchus | 0,3 | 0,2 | Predominantemente mau hospedeiro; a BRS Anahí chegou a 10-17% da reprodução na soja |
| Nabo forrageiro | Água no ciclo | 250 mm | 340 mm | Um lisímetro em Dourados (MS) mediu 108 dias sem déficit; somando as fases da tabela, cerca de 340 mm |
| Nabo forrageiro | Tolerância à seca | 0,5 | 0,7 | Tolerante à seca na fase vegetativa com 33% da capacidade de campo, na safrinha seca de Rio Verde (GO) |
| Girassol | N exigido | 0,4 | 0,5 | A Embrapa Cerrados recomenda 70 a 100 kg/ha de N na safrinha, perto do milho safrinha |
| Feijão-caupi | Sensível a calor | 0,3 | 0,4 | Florescimento acima de 35 °C aborta flores e reduz a produção, o mesmo limite da soja |
| Feijão-caupi | Cisto (Heterodera) | 0,3 | 0,8 | A Embrapa Clima Temperado o põe entre as hospedeiras que mantêm o nematoide de cisto sem a soja; 0,8 é o limite de risco do projeto |

A mesma regra mudou o modelo em um ponto. Com o nematoide de cisto confirmado no laudo, a soja do verão passou a
contar como hospedeira na nota de pragas, e não só a cultura depois dela: a Embrapa recomenda um verão sem soja
para reduzir esse nematoide.

Sete casos de divergência ficaram registrados sem mudar o valor, porque a fonte não o contradiz ou as fontes discordam entre si:

- O algodão é indicado contra M. javanica, mas hospeda M. incognita, e o laudo não separa as espécies de galha:
  vale o caso de M. incognita.
- Na braquiária, um ensaio de campo em soja a põe acima do milho como hospedeira de Pratylenchus, e um resumo de
  casa de vegetação a põe bem abaixo. As fontes discordam entre si, e o valor segue o ensaio de campo.
- Na braquiária, a Embrapa Cerrados dá 2,3 t/ha de palha no DF, um número só e sem a época da medida. Pacheco et
  al. mediram 6,2 a 7,0 t/ha na braquiária semeada logo após a soja, a janela do catálogo, e o valor segue essa medida.
- Na estiagem, a C. ochroleuca perde plântulas, mas a C. spectabilis mantém a produção: a tolerância à seca da
  crotalária segue a spectabilis, a mais usada contra nematoides.
- O nabo forrageiro IPR 116 multiplicou M. incognita e ficou no limite de suscetível ao nematoide das lesões em
  casa de vegetação (Lopes et al., PAT 2023), mas a Embrapa o indica contra as galhas e a sucessão com soja
  reduziu o nematoide das lesões em 47%. A reação depende da cultivar, e os valores seguem a Embrapa e o ensaio de
  sucessão.
- A Embrapa Algodão diz que a soja deixa pouca palha, que se decompõe rápido; a Embrapa Milho e Sorgo mediu
  5,4 t/ha logo após a colheita. O valor segue a medida: a palha some depressa, mas existe.
- A crotalária do catálogo é spectabilis ou ochroleuca, e as duas reagem diferente ao nematoide de cisto: na
  spectabilis ele não completa o ciclo, na ochroleuca forma fêmeas com ovos (Schidlowski, UEL 2016). O valor segue a
  spectabilis. Quando o laudo confirma o nematoide de cisto e a crotalária entra na rotação, o relatório avisa
  para semear a spectabilis, e não a ochroleuca.

## Exemplo de relatório

Talhão de exemplo perto de Lucas do Rio Verde (MT), em (-12,8, -56,2). O produtor planta soja e milho safrinha,
quer mais palhada, os nematoides estão aumentando e ele não tem estrutura para algodão.

| Rotação | Nota | Água | Solo | Nitrogênio | Pragas | Renda | Margem (R$/ha/ano) |
|---|:-:|:-:|:-:|:-:|:-:|:-:|:-:|
| Soja → Milho safrinha → pousio *(atual)* | 0,607 | 0,71 | 0,83 | 0,35 | 0,32 | 1,00 | 4.550 |
| Soja → Crotalária → pousio | 0,645 | 0,78 | 0,75 | 0,90 | 0,75 | 0,49 | 2.241 |
| Soja → Gergelim → pousio | 0,576 | 0,70 | 0,75 | 0,50 | 0,53 | 0,63 | 2.844 |
| Soja → Girassol → pousio | 0,575 | 0,73 | 0,77 | 0,40 | 0,42 | 0,74 | 3.382 |
| Plano de dois anos: soja e milho, depois soja e crotalária | **0,647** | 0,74 | 0,79 | 0,62 | 0,62 | 0,74 | 3.396 |

Sem algodão, a rotação atual tem a maior margem do talhão. Com a palha medida pela Embrapa (2 t/ha), a crotalária
já não ganha em solo do milho safrinha, mas ganha em pragas e nitrogênio, e alternar os dois sistemas fica à
frente por pouco. A crotalária custa
cerca de R$ 2,3 mil por hectare ao ano, com soja e milho à média de 52 semanas da CONAB em MT, levada a Lucas do
Rio Verde. Só o preço da
soja, entre a semana mais barata e a mais cara do ano, move a margem dela em R$ 2,4 mil por hectare.

O que os dados da NASA mostram nesse ponto:

- O NDVI tem a assinatura clássica de soja seguida de milho safrinha: verde em janeiro, queda na colheita em
  fevereiro, verde de novo em abril e solo descoberto de julho a outubro.
- A chuva vem do GPM IMERG: 1.917 mm por ano, contra 1.495 mm do NASA POWER. Com a grade de ~10 km, a "queda de
  23%" que o POWER sugeria desaparece (−0,5%). O início das chuvas fica em 24/09 nas duas metades da série; o
  atraso de 3 dias que o POWER sugeria também era da grade grossa.
- A água subterrânea da região, pelo GLDAS com o GRACE/GRACE-FO, cai 5,3 mm por ano, cerca de 100 mm de 2005 a
  2024, contra 343 mm de oscilação a cada ano. O relatório a dá como contexto para quem pensa em irrigar, sem
  mudar as notas.

O relatório completo gerado pelo agente está em [`docs/exemplo-relatorio.md`](docs/exemplo-relatorio.md).

## Começando

**Pré-requisitos:** Python 3.12+ e [uv](https://docs.astral.sh/uv/). Nenhuma chave é obrigatória: o formulário
do `make mapa` usa só dados públicos (NASA POWER, MODIS, CONAB e IBGE). Cada chave acrescenta uma parte:

| Chave no `.env` | O que acrescenta | Sem ela |
|---|---|---|
| nenhuma | Formulário no `make mapa`, relatório montado da análise | - |
| `GOOGLE_API_KEY` ([Google AI Studio](https://aistudio.google.com/apikey)) | A conversa (`make mapa`, `make chat`, `make demo`, `make web`) e as avaliações (`make eval`) | A aba "Conversa" fica desativada |
| `EARTHDATA_TOKEN` ([Earthdata Login](https://urs.earthdata.nasa.gov/users/new), gratuito) | Chuva do GPM IMERG (~10 km), umidade do solo (SMAP), água subterrânea (GLDAS) e manchas de 30 m no talhão (HLS) | Chuva só do NASA POWER (~50 km); o resto fica de fora e o relatório aponta nas lacunas |

As chaves são suas: as chamadas saem da sua conta e da sua cota, e nada passa por um servidor do projeto.

```bash
git clone https://github.com/carvalhocaio/field-shift.git
cd field-shift
make sync
cp .env.example .env   # as chaves são opcionais
make mapa              # página com o mapa, o formulário e, com a chave do Gemini, a conversa
```

Com a chave do Gemini, rode o talhão de exemplo de ponta a ponta:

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
| `make chat` | Conversa com o agente no terminal (vários turnos, guardada como as sessões do `adk web`) |
| `make mapa` | Abre uma página local com o mapa de satélite para desenhar o talhão, o formulário (sem chave) e a conversa com o agente (com a chave do Gemini) |
| `make deploy` | Publica a página do mapa e a conversa no Cloud Run, com acesso restrito (veja [Deploy no Cloud Run](#deploy-no-cloud-run)) |
| `make nuvem` | Abre o serviço do Cloud Run por um túnel autenticado em `http://127.0.0.1:8765` |
| `make retomar` | Retoma a conversa mais recente, do terminal ou do `adk web` (`--chat --resume ID` para outra) |
| `make sessoes` | Lista as conversas guardadas, com data e talhão |
| `make web` | Abre a Dev UI do ADK |
| `make eval` | Roda os dois conjuntos de avaliação do `adk eval` com o Gemini (`eval-report` e `eval-conversa`) |
| `make eval-variacao` | Roda os dois conjuntos três vezes e resume a aprovação por caso e por rubrica |
| `make catalogo-fontes` | Regera `docs/catalogo-fontes.md`, com a fonte ou a marca de estimativa de cada valor do catálogo |
| `make economia` | Regera `economics.yaml` com os custos e a série de preços da CONAB e os preços do IBGE |
| `make fronteira` | Regera `brazil_outline.json` e `brazil_states.json`, os contornos do Brasil e dos estados da malha do IBGE |

### Rodar no seu servidor

Com Docker, a página do mapa sobe com um comando, sem instalar Python:

```bash
git clone https://github.com/carvalhocaio/field-shift.git
cd field-shift
docker compose up --build -d   # depois abra http://127.0.0.1:8765
```

O formulário funciona sem chave. As chaves, se houver, vão no `.env` (veja [Começando](#começando)): a
`GOOGLE_API_KEY` liga a aba "Conversa" e o `EARTHDATA_TOKEN` acrescenta o GPM IMERG, o SMAP, o HLS e o GLDAS. O
[`compose.yaml`](compose.yaml) guarda em volumes o cache das respostas da NASA (`/app/fixtures`, que já vem com as
gravações do repositório) e as conversas (`/app/data`), então nada se perde quando o contêiner é recriado. O
processo roda como usuário comum, não como root.

> [!WARNING]
> Ainda não há login. O `compose.yaml` só aceita conexões da própria máquina (`127.0.0.1:8765`). Antes de abrir a
> página para outras pessoas, ponha um proxy com autenticação na frente (Caddy, nginx ou um túnel com controle de
> acesso) e lembre que, com a `GOOGLE_API_KEY` no `.env`, quem abre a conversa gasta a cota da sua chave. Sem a
> chave, a página publicada oferece só o formulário.

Sem o Compose, a mesma imagem roda com `docker build -t field-shift .` e
`docker run -p 127.0.0.1:8765:8765 --env-file .env field-shift` (o `--env-file` é opcional).

### Deploy no Cloud Run

Hoje não há nada publicado: o serviço, as imagens, os segredos e as contas de serviço foram removidos em dezembro
de 2026, enquanto o projeto muda de nome. Rodar `make deploy` de novo recria tudo como descrito abaixo.

`make deploy` publica a mesma página do `make mapa` (mapa e conversa) no Cloud Run, a partir do
[`Dockerfile`](Dockerfile), com o script [`deploy/cloud-run.sh`](deploy/cloud-run.sh). Ele precisa do `gcloud`
autenticado, de um projeto com faturamento ativo e da `GOOGLE_API_KEY` no `.env`. O script:

1. Ativa as APIs do Cloud Run, Cloud Build, Artifact Registry e Secret Manager.
2. Cria duas contas de serviço só para o Field Shift: `field-shift-run`, que roda o serviço e lê os segredos, e
   `field-shift-build`, que faz o build com o papel `roles/cloudbuild.builds.builder` (em projetos novos a conta
   padrão do Cloud Build não tem permissão para ler o código enviado).
3. Leva a `GOOGLE_API_KEY` e o `EARTHDATA_TOKEN` do `.env` para o Secret Manager por um pipe, sem mostrar os valores,
   e só cria uma versão nova quando o valor mudou. O `.env` não vai para o build (`.gcloudignore`).
4. Faz o build no Cloud Build e publica o serviço, privado (`--no-allow-unauthenticated`).

O serviço não fica aberto na internet: cada mensagem gasta a chave do Gemini e a cota da NASA. Quem tem o papel
`roles/run.invoker` no projeto (o dono já tem) abre a página com `make nuvem`, que cria um túnel autenticado com a
conta do `gcloud` em `http://127.0.0.1:8765`. O túnel precisa do componente `cloud-run-proxy` do `gcloud`
(`sudo apt-get install google-cloud-cli-cloud-run-proxy` quando o `gcloud` veio pelo apt, ou
`gcloud components install cloud-run-proxy`). Sem ele, dá para chamar o serviço direto com um token de identidade:

```bash
curl -H "Authorization: Bearer $(gcloud auth print-identity-token)" https://SEU-SERVICO.run.app/
```

Projeto, região e nome vêm de `GOOGLE_CLOUD_PROJECT` (senão, o projeto do `gcloud`), `FIELD_SHIFT_REGION`
(`southamerica-east1`, São Paulo) e `FIELD_SHIFT_SERVICE` (`field-shift`). O serviço roda com uma instância de
2 GiB, que desliga quando fica sem uso, e um turno pode levar até 15 minutos. As respostas gravadas em
`fixtures/http` vão na imagem e servem de cache inicial; o que a instância busca da NASA fica no disco dela até ela
desligar. O token do Earthdata vence em 60 dias: depois de trocar no `.env`, rode `make deploy` de novo.

## Configuração

As variáveis ficam no `.env` (veja [`.env.example`](.env.example)):

| Variável | Padrão | Descrição |
|---|---|---|
| `GOOGLE_API_KEY` | | Chave do Gemini, para a conversa e as avaliações; o formulário não usa |
| `FIELD_SHIFT_MODEL` | `gemini-flash-latest` | Modelo dos nós LLM |
| `FIELD_SHIFT_MODEL_TIMEOUT_SECONDS` | `180` | Tempo limite de cada chamada ao Gemini, nos nós do agente e no juiz das avaliações; passado o limite, a chamada é refeita |
| `FIELD_SHIFT_MODEL_ATTEMPTS` | `3` | Tentativas por chamada ao Gemini, contando a primeira, para tempo esgotado e erros 429 e 503 |
| `FIELD_SHIFT_SESSION_URI` | `src/field_shift/.adk/session.db` | Onde as conversas ficam guardadas, no formato de `adk web --session_service_uri` |
| `FIELD_SHIFT_DATA_MODE` | `live` | `live` chama a NASA e grava as respostas; `replay` só lê as gravações |
| `FIELD_SHIFT_CLIMATE_START_YEAR` / `_END_YEAR` | `2005` / `2024` | Janela do NASA POWER |
| `FIELD_SHIFT_NDVI_YEARS` | `3` | Anos de NDVI, contados até o fim da janela climática |
| `FIELD_SHIFT_HTTP_TIMEOUT_SECONDS` | `90` | Timeout das chamadas à NASA |
| `EARTHDATA_TOKEN` | | Token do [Earthdata Login](https://urs.earthdata.nasa.gov/) para o GPM IMERG, o SMAP, o GLDAS e o HLS. A conta precisa autorizar os aplicativos *NASA GESDISC DATA ARCHIVE* (IMERG e GLDAS) e *LP DAAC Data Pool* (HLS) |
| `FIELD_SHIFT_EARTHDATA_WORKERS` | `6` | Requisições simultâneas à GES DISC, somando todos os talhões do processo |

## Estrutura do projeto

```
src/field_shift/
├── agent.py              # root_agent para a CLI e a Dev UI do ADK
├── cli.py                # uma mensagem, conversa com --chat, --resume e --sessions
├── profile.py            # FieldProfile e IntakeTurn (perguntar, pronto ou responder)
├── settings.py
├── evaluation.py         # métrica customizada do adk eval (perfil extraído)
├── references.py         # página /references: regras, valores e fontes que o agente usa
├── analysis.py           # a análise sem modelo: dados da NASA e comparação de um talhão
├── form.py               # modo formulário: campos do produtor viram o perfil do talhão
├── report.py             # relatório do formulário, montado do JSON da análise sem modelo
├── eval_runs.py          # resumo de várias rodadas: aprovação por caso e por rubrica
├── map/
│   ├── server.py         # página local com mapa e conversa (make mapa), /api/relatorio e /references
│   ├── conversation.py   # roda os turnos do agente para a página
│   └── index.html        # mapa de satélite (Leaflet-Geoman) e conversa
├── agents/
│   ├── workflow.py       # o grafo (Workflow + JoinNode)
│   ├── prompts.py        # intake, answer, strategist, reviewer
│   └── model.py          # Gemini com tempo limite e nova tentativa
├── data/
│   ├── http.py           # cliente JSON com gravação/replay
│   ├── power.py          # NASA POWER diário
│   ├── giovanni.py       # séries de um ponto pela API do Giovanni (CSV)
│   ├── imerg.py          # GPM IMERG diário (Giovanni) e mensal via OPeNDAP
│   ├── gldas.py          # água subterrânea do GLDAS com assimilação do GRACE-FO
│   ├── smap.py           # SMAP L4 zona radicular via OPeNDAP (Earthdata Cloud)
│   ├── cog.py            # janela de um GeoTIFF otimizado (COG) por faixa de bytes
│   ├── hls.py            # HLS 30 m: NDVI dos pixels dentro do talhão, cena a cena
│   ├── modis.py          # MODIS NDVI via ORNL DAAC
│   ├── economics_build.py # monta economics.yaml (custos e preços da CONAB, IBGE)
│   └── brazil_build.py # monta brazil_outline.json e brazil_states.json (contornos do IBGE)
└── domain/
    ├── climate.py        # climatologia, ET₀, veranicos, início das chuvas
    ├── vegetation.py     # resumo do NDVI
    ├── soil.py           # água prontamente disponível para a safrinha (SMAP)
    ├── groundwater.py    # tendência da água subterrânea da região
    ├── patches.py        # manchas menos verdes dentro do talhão (HLS)
    ├── lab.py            # análise de solo e laudo nematológico informados pelo produtor
    ├── field.py          # contorno do talhão: área, centroide, pixels do MODIS dentro, UTM
    ├── crops.yaml        # catálogo curado + regras regionais + fontes de cada valor
    ├── crops.py
    ├── economics.yaml    # custos e preços da CONAB, preços do IBGE (gerado por make economia)
    ├── brazil_outline.json # contorno do Brasil, malha do IBGE (gerado por make fronteira)
    ├── brazil_states.json # contorno dos estados, malha do IBGE (gerado por make fronteira)
    ├── economics_estimates.yaml # custos das culturas sem planilha da CONAB, com fonte ou estimados
    ├── economics.py      # margem por cultura no ponto do talhão
    ├── catalog_sources.py # relatório de cobertura das fontes (docs/catalogo-fontes.md)
    └── rotations.py      # enumeração, regras de calendário, pontuação, comparação
Dockerfile                     # imagem do Cloud Run (página do mapa e conversa)
deploy/cloud-run.sh            # make deploy: segredos no Secret Manager e serviço privado
evals/
├── field_shift.evalset.json   # 10 talhões com pedidos completos numa só mensagem
├── eval_config.json           # métrica do perfil + rubricas julgadas por LLM
├── conversa.evalset.json      # 7 conversas de vários turnos
└── conversa_config.json       # status de cada turno + perfil final
```

## Testes

```bash
make test
```

A suíte roda **sem rede e sem chave**. O [CI](.github/workflows/ci.yml) roda o lint, a formatação e os testes a cada push e pull request, só com as respostas gravadas em `fixtures/`: nenhum segredo (Gemini, Earthdata) entra no GitHub Actions. O workflow [Segurança](.github/workflows/security.yml) roda o [Trespass](https://github.com/carvalhocaio/trespass) (segredos, código inseguro e CVEs das dependências) e manda os achados ao Code Scanning. As avaliações com o Gemini (`make eval`) ficam fora do CI porque usam a chave e a cota.

- **Dados:** gravação e replay do cliente HTTP, parsing do POWER e do MODIS.
- **Domínio:** ET₀ conferida com a tabela da FAO-56, climatologia do talhão gravado, regras de calendário e de
  consórcio, efeito das prioridades no ranking, penalidade de hospedeiras de nematoide, riscos comuns declarados
  uma vez e checagem de pixel que não é lavoura.
- **Workflow:** o grafo inteiro roda com LLMs roteirizados (`ScriptedLlm`). Os testes verificam que o estrategista
  recebe exatamente o JSON calculado, que o revisor recebe os mesmos dados nas instruções, que uma informação
  faltando encerra o turno com uma pergunta e sem chamar a NASA, que o intake lê o histórico da sessão, que um
  perfil impossível de pontuar vira pergunta, que mudar prioridades depois do relatório reaproveita os dados e que uma
  pergunta sobre o relatório recebe uma resposta direta, sem análise nova nem relatório novo.

## Avaliação com `adk eval`

Os testes garantem que a matemática está certa. A avaliação mede outra coisa: se o agente, rodando com o Gemini de
verdade, **entende o pedido** e **escreve um relatório que respeita esse pedido**.

```bash
make eval   # instala o grupo "eval" (google-adk[eval]) na primeira vez
```

Cada rodada leva uns 10 minutos e consome tokens do Gemini: são 3 chamadas do agente por caso e 3 amostras do juiz
por relatório.

A avaliação tem duas camadas:

| Métrica | Tipo | O que mede |
|---|---|---|
| `profile_extraction_score` | Determinística, customizada ([`evaluation.py`](src/field_shift/evaluation.py)) | Se o intake extraiu certo a rotação atual, as restrições, os pesos das prioridades e a localização. As expectativas de cada caso ficam na invocação de referência do evalset. Passa só com 100%. |
| `rubric_based_final_response_quality_v1` | LLM como juiz (Gemini, 3 amostras por rubrica) | 7 rubricas para todos os casos (entendeu o pedido, 3 alternativas, estrutura de cada rotação, sem promessas, aviso de apoio à decisão, linguagem acessível, lacunas) e 1 a 3 rubricas próprias de cada caso. Passa com 80%. |

São dois conjuntos (`make eval` roda os dois; `make eval-report` e `make eval-conversa` rodam cada um):

- **Relatório** ([`field_shift.evalset.json`](evals/field_shift.evalset.json)): o pedido completo em uma mensagem,
  com as duas métricas acima.
- **Conversa** ([`conversa.evalset.json`](evals/conversa.evalset.json)): vários turnos na mesma sessão. Em cada
  turno a métrica confere se o agente perguntou ou seguiu (`status`) e, quando seguiu, o perfil extraído.

| Conversa | O que testa |
|---|---|
| `sem_local_nem_rotacao` | Pede local, rotação e objetivo numa só pergunta; depois estima as coordenadas pelo município |
| `falta_a_rotacao` | Pergunta só o que falta (a rotação), sem pedir de novo local e objetivos |
| `fora_do_tema` | Pergunta sobre preço da soja: explica o que faz em vez de analisar |
| `muda_prioridade_depois_do_relatorio` | Depois do relatório, "renda é o que mais importa" atualiza o perfil e mantém o resto |
| `cultura_fora_do_catalogo` | "Soja e trigo de sequeiro": nomeia o trigo como fora do catálogo em vez de trocá-lo em silêncio; "pode considerar como pousio" segue com soja → pousio |
| `hemisferio_norte` | Talhão em Iowa: para antes de buscar dados e explica que só analisa a faixa tropical, onde a chuva marca o plantio |

Os onze casos de relatório cobrem pedidos e lugares diferentes:

| Caso | Local | O que testa |
|---|---|---|
| `lucas_do_rio_verde_nematoides` | Lucas do Rio Verde, MT | Nematoides e palhada; recusa algodão; plano de dois anos com a rotação atual no ano 1 |
| `rio_verde_ilp` | Rio Verde, GO | Tem gado: forragem na seca e economia de água |
| `sorriso_renda_algodao` | Sorriso, MT | Rotação atual com algodão 2ª safra; renda em primeiro lugar; preços da soja e do algodão informados pelo produtor |
| `luis_eduardo_magalhaes_seca` | Luís Eduardo Magalhães, BA | Só soja e pousio; medo de faltar água na safrinha |
| `primavera_sem_coordenadas` | Primavera do Leste, MT | Sem coordenadas: precisa estimar e avisar |
| `ponto_urbano` | Sorriso, MT (centro da cidade) | O pixel não é lavoura: o relatório precisa alertar |
| `lucas_contorno_geojson` | Lucas do Rio Verde, MT | GeoJSON colado na conversa: inverter [lon, lat], 4 vértices, NDVI médio do contorno e área |
| `guarapuava_inverno_chuvoso` | Entre Rios, Guarapuava, PR | Fora do Cerrado, com inverno chuvoso: o relatório abre avisando que o calendário pode não valer |
| `talhao_menor_que_pixel` | Lucas do Rio Verde, MT | Talhão de 2,7 ha, menor que um pixel do MODIS (5,4 ha): o NDVI inclui a vizinhança |
| `lucas_laudo_e_analise` | Lucas do Rio Verde, MT | Laudo com cisto e lesões e análise de solo completa: extrai e converte as unidades, cita as contagens, não diz que o milho multiplica o nematoide de cisto, manda semear C. spectabilis e não C. ochroleuca, V% baixo sem dose |
| `llanos_sem_margem` | Meta, Colômbia | Fora do Brasil, sem custo nem preço: diz que a renda não foi avaliada e que a nota total fica sem ela, sem inventar margem; avisa do calendário do hemisfério norte |

**Histórico.** A avaliação já pegou problemas reais, que os testes offline não pegariam:

| Rodada | Resultado | O que falhou | Correção |
|---|---|---|---|
| 1 | 2/6 | O revisor cortava o aviso de apoio à decisão e a explicação de NDVI/ET₀; o caso sem coordenadas não avisava da estimativa e as alternativas ficavam sem "por que" e "benefícios". | Subtítulos fixos por rotação, aviso com texto fixo, checklist do revisor ("corrigir não é resumir"). |
| 2 | 6/6 | Uma rubrica de caso: em Sorriso, alternativas com renda menor eram apresentadas como "boa renda", sem dizer que era uma perda. | `versus_current` determinístico e regra para dizer toda diferença negativa como perda. |
| 3 | **6/6** | Nada: todas as rubricas e todos os perfis com 100%. | |
| 4 | Conversa 3/4 | Gemini respondia `"pronto"` mas omitia o perfil opcional do `IntakeTurn`, e o produtor recebia uma pergunta genérica. | Decisão e extração em nós separados (`intake` e `extract`), cada um com schema simples. |
| 5 | **Conversa 4/4, relatório 6/6** | Nada. | |
| 6 | Conversa 4/4, relatório 6/6 | Com o GPM IMERG, 7 dos 10 talhões caíram para o POWER sem dizer por quê: a GES DISC respondeu 503 a 154 de 254 requisições, porque os dois conjuntos em paralelo abriam até 48 conexões. | Limite de conexões por processo, novas tentativas com espera e motivo do fallback no log. |
| 7 | **Conversa 4/4, relatório 6/6** | Nada; todos os talhões com chuva do IMERG. | |
| 8 | **Conversa 4/4, relatório 6/6** | Nada; todos os talhões com chuva do IMERG e água no solo do SMAP. | |
| 9 | Relatório 0/7 | Com o contorno do talhão, o schema do perfil tinha uma tupla (`prefixItems`), que o Gemini recusa. Os testes offline não pegaram porque o LLM roteirizado não envia schema. | `list[list[float]]` e um teste que converte os schemas como o Gemini. |
| 10 | Relatório 6/7 | O caso do GeoJSON: o `extract` manteve o vértice que fecha o anel (5 em vez de 4), e o relatório não disse que o NDVI é a média dos pixels. | O perfil descarta o vértice repetido; frase exigida pelo estrategista e conferida pelo revisor. |
| 11 | Relatório 6/7 | A API do MODIS (ORNL) respondeu 502 no caso com coordenadas estimadas, que sempre busca um ponto novo. | O cliente JSON ganhou as mesmas novas tentativas do cliente de texto. |
| 12 | **Conversa 4/4, relatório 7/7** | Nada. | |
| 13 | **Conversa 6/6, relatório 9/9** | Nada nos casos de borda novos. Antes deles, testes ao vivo mostraram o agente analisando Iowa com o calendário do Cerrado, trocando trigo por pousio em silêncio e entrando em círculo com cana ("o que você planta no verão?"). | Parada no hemisfério norte, aviso de inverno chuvoso, `unknown_crops` no perfil, aviso de talhão menor que um pixel. |
| 14 | Conversa 6/6, relatório 10/10 | Aprovado, mas lendo o caso do laudo: o relatório dizia que o milho multiplica "essas populações", juntando o nematoide de cisto, que o milho não hospeda. O juiz deixou passar. A frase de risco que montei juntava as espécies do laudo. | Uma frase de risco por espécie, hospedabilidade por espécie na evidência, checagem no revisor e rubrica mais explícita. |
| 15 | **Relatório 10/10** | Nada; o milho aparece multiplicando só o nematoide das lesões. | |
| 16 | **Relatório 10/10** | Nada depois de o catálogo ganhar fontes e mudar quatro valores (milheto, algodão, nabo, sorgo). | |
| 17 | Relatório 10/10, rubrica nova em 0 | Com os planos de dois anos, o caso dos nematoides passou (0,91), mas a rubrica `plano_de_dois_anos` falhou: o relatório citava o peso de 70% da fórmula em vez de explicar o efeito no campo. A evidência e o prompt mencionavam o peso. | Evidência e prompt falam só do efeito (o ano de quebra reduz os nematoides e a soja volta com menos pressão) e o prompt proíbe citar pesos da fórmula. |
| 18 | **Caso dos nematoides 1,0** | Nada; o relatório explica o ano de quebra na linguagem do produtor. | |
| 19 | **Relatório 10/10** | Duas rodadas tinham travado esperando o Gemini (uma por dez horas): a chamada não tinha tempo limite. Com o limite de 180 s nenhuma chamada precisou de nova tentativa. A rubrica `laudo_citado` tirou 0 no caso do laudo (o relatório usou as espécies, mas não disse que a nota de pragas vem delas); o caso passou e os prompts não mudaram. | Tempo limite e nova tentativa em cada chamada ao Gemini, também no juiz. |
| 20 | **Relatório 10/10, conversa 6/6** | Nada depois de a renda virar margem em reais (custos da CONAB, preços do IBGE ou do produtor). A rubrica nova `margem_em_reais` só foi avaliada na segunda rodada do caso de Sorriso: sem o campo `type`, o ADK a ignorava sem aviso. Com ela, 1,0. | |
| 21 | **Relatório 10/10** | Sem a seção "Revisão" no fim do relatório, que citava nomes de campos dos dados. `laudo_citado` caiu para 0 numa rodada: o revisor não conferia a frase de que a nota de pragas usa as espécies do laudo. Com essa conferência no checklist, 1,0. | |
| 22 | **Relatório 10/10** | Nada com a chuva diária do IMERG pela API do Giovanni: os 10 casos usaram a série diária, sem cair no IMERG mensal. | |
| 23 | **Relatório 10/10** | Nada com a tendência da água subterrânea (GLDAS com o GRACE/GRACE-FO). A rubrica nova `agua_subterranea_regional`, no caso do oeste baiano, deu 1,0. No exemplo, o revisor deixava passar a falta da sugestão de conferir a outorga e o poço; ela entrou no checklist. | |
| 24 | **Relatório 10/10** | Nada com o HLS de 30 m dentro do talhão. A rubrica nova `manchas_30m`, no caso do contorno em GeoJSON, deu 1,0: o relatório cita os 12,1 ha menos verdes na borda norte sem afirmar a causa. No talhão menor que um pixel do MODIS, o HLS deu 25 pixels do próprio talhão, e `ndvi_da_vizinhanca` seguiu em 1,0. | |
| 25 | **Relatório 10/10** | Nada com 27 valores novos com fonte no catálogo (palha, nitrogênio e sensibilidades) e a palha da braquiária e do nabo forrageiro reduzidas. | |
| 26 | **Conversa 6/6, relatório 10/10** | Nada com as janelas de plantio deslocadas pelo início médio das chuvas (Luís Eduardo Magalhães passa a ter soja de novembro a fevereiro) e o hemisfério norte tropical liberado. | |
| 27 | **Conversa 6/6, relatório 10/10** | Nada com o preço de referência vindo da série semanal da CONAB (média de 52 semanas, com a margem na pior e na melhor semana) e o algodão em pluma. | |
| 28 | **Conversa 6/6, relatório 10/10** | Nada com cinco valores do catálogo trocados pelo que a fonte mediu (palha de soja, sorgo e crotalária, N da crotalária e do milheto) e a soja de verão contando como hospedeira do nematoide de cisto. | |
| 29 | **Conversa 7/7, relatório 10/10** | Nada com a rota nova `responder`: no caso novo, a pergunta sobre a crotalária teve resposta direta e o pedido do relatório completo refez a análise. Rodando em `replay`, o caso sem local falhou porque o município estimado caiu num ponto sem gravação do MODIS; em `live`, passou. | |
| 30 | Conversa 7/7, relatório 10/10, `cisto_e_milho` em 0 | Com 15 valores novos com fonte e o gergelim mudado (500 mm de água, mau hospedeiro de galhas e lesões), o caso do laudo passou, mas o relatório disse que o milho safrinha multiplica "os nematoides", sem separar o de cisto, que o milho não hospeda. | Estrategista e revisor exigem o nome da espécie em toda frase sobre uma cultura multiplicar ou reduzir nematoides. Repetido duas vezes, o caso deu 1,0 em todas as rubricas. |
| 31 | Conversa 7/7, relatório 10/10, `manchas_30m` em 0 | Com o preço levado ao município, o relatório citou o ajuste (+1% na soja, -1% no milho em Lucas do Rio Verde), mas no caso do contorno descreveu a mancha de 12,1 ha sem sugerir ir a campo. | O revisor passa a conferir a sugestão de ir a campo, que só o estrategista pedia. Repetido duas vezes, o caso deu 1,0. |
| 32 | **Relatório 10/10** | Nada com a tolerância à seca do nabo forrageiro de 0,5 para 0,7 (Moura et al., Plants 2024). | |
| 33 | **Relatório 10/10** | Nada com a água no ciclo do nabo forrageiro de 250 para 340 mm (Fietz et al., lisímetro em Dourados). | |
| 34 | **Relatório 10/10** | Nada com 16 valores novos com fonte para calor, nitrogênio e palha, o N exigido pelo girassol de 0,4 para 0,5 (Embrapa Cerrados) e o calor do caupi de 0,3 para 0,4 (Embrapa Meio-Norte). | |
| 35 | **Relatório 10/10** | Nada com 9 valores novos com fonte e o nematoide de cisto no feijão-caupi de 0,3 para 0,8 (Embrapa Clima Temperado). | |
| 36 | **Relatório 10/10** | Nada com o aviso de semear a C. spectabilis, e não a C. ochroleuca, quando o laudo confirma o nematoide de cisto. | |
| 37 | **Relatório 10/10** | Nada com o custo do gergelim de R$ 1.500 para R$ 1.880 por hectare (Embrapa Amazônia Oriental, Paragominas). | |
| 38 | **Relatório 10/10** | Nada sem o índice de renda do catálogo e com 6 valores de forragem com fonte. | |
| 39 | **Relatório 11/11** | Com o caso novo `llanos_sem_margem` e a rubrica da C. ochroleuca no caso do laudo com cisto, todas as rubricas em 1,0. Antes de criar o caso, o relatório sem margem não dizia que a nota total deixava a renda de fora; o redator passou a dizer. | |
| 40 | **Relatório 11/11** | Nada sem margem para talhões fora do Brasil (contorno do IBGE) e para culturas cujo painel da CONAB fica a mais de 1.500 km. | |
| 41 | **Relatório 11/11** | Nada com o preço vindo do estado do talhão (malha dos estados do IBGE), e não do estado do painel da CONAB mais próximo. | |
| 42 | **Relatório 11/11** | Nada com os custos de caupi, crotalária e braquiária vindos da CONAB e da Embrapa Agropecuária Oeste (2020 e 2021), levados a 2026 pela alta do milho safrinha da CONAB, e a produtividade do caupi de 1.100 para 1.080 kg/ha. | |
| 43 | **Relatório 11/11** | Nada com geada e palha do caupi (palha de 2 para 1,4 t/ha) e palha do girassol com fonte; 129 de 143 valores do catálogo com fonte. | |
| 44 | **Relatório 11/11** | Nada com a água da crotalária de 300 para 230 mm (C. juncea em lisímetro); 130 de 143 valores do catálogo com fonte. | |
| 45 | **Relatório 11/11** | Nada com o custo do nabo forrageiro de R$ 300 para R$ 310/ha (ensaio da Embrapa Trigo na Região Sul, 2025). | |
| 46 | **Relatório 11/11** | Nada com a análise sem modelo separada do workflow (field_shift/analysis.py): a conversa e a análise direta dão o mesmo JSON. | |
| 47 | **Relatório 11/11** | Nada com as frases de evidência, risco e lacunas no formato brasileiro (vírgula decimal, meses por nome: "de outubro a janeiro"). | |
| 48 | **Relatório 11/11** | Nada com a lacuna da chuva conforme a fonte: com o GPM IMERG diário ela não diz mais que o início das chuvas e os veranicos vêm do NASA POWER. | |

**Variação entre rodadas.** O Gemini não responde igual duas vezes, então uma rodada aprovada pode ser sorte. `make eval-variacao` roda os dois conjuntos três vezes (`RUNS=5 make eval-variacao` para mais) e [`eval_runs.py`](src/field_shift/eval_runs.py) resume quantas rodadas cada caso passou, a faixa das notas e, por rubrica, em quantas rodadas ela ficou abaixo de 1. Rodadas que travaram por falha de serviço (NASA ou Gemini fora do ar) aparecem à parte, para não serem confundidas com erro do agente.

| Data | Rodadas | Relatório | Conversa | Rubricas abaixo de 1 |
|---|---|---|---|---|
| 2026-12-15 | 3 por caso | 21/21 | 12/12 | 0 de 189 notas |

Nenhuma nota oscilou entre as rodadas: nos casos atuais o agente é estável. O outro lado disso é que as rubricas deixaram de separar um relatório bom de um ótimo; o próximo ganho vem de casos mais difíceis (talhão menor que um pixel, cultura fora do catálogo, ponto fora do Cerrado), não de mais rodadas.

## Limitações conhecidas

- **Calendário deslocado, não refeito.** As janelas do catálogo andam em meses inteiros com o início médio das
  chuvas, mas a duração de cada ciclo continua a do Cerrado, e não há culturas de inverno (trigo, aveia). Onde
  chove no inverno (mais de 40 mm por mês nos três meses mais secos) o relatório abre com um aviso, e acima de
  23° N o agente não analisa.
- **Culturas fora do catálogo** (trigo, cana, café, feijão-comum) não são avaliadas: o agente diz isso e
  pergunta se pode tratar o período como pousio ou como uma cultura do catálogo.
- **Catálogo parcialmente sustentado.** 134 de 143 valores têm fonte publicada. Parte do nitrogênio, da
  forragem e da palha são estimativas (a página `/references` marca cada uma). Algumas fontes de
  clima são de fora do Cerrado (USDA, Weed Science): confirmam a direção, não o número. Nenhum valor passou por um agrônomo: onde
  há fonte, vale a fonte, mesmo quando ela mediu outra região ou época (a palha da crotalária e do sorgo vem da
  entressafra do DF). A Fundação MT ainda não está entre as fontes: o ensaio dela com plantas de cobertura e
  nematoides em Rondonópolis saiu na Nematropica, cujo site recusa o acesso automático.
- **Dois anos, um efeito cruzado.** O plano de dois anos sempre parte da rotação atual, e só pragas passa de um
  ano para o outro: o nitrogênio deixado pela crotalária e a palha acumulada não beneficiam o ano seguinte.
- **Resolução dos satélites.** Chuva e solo vêm do centro do talhão (IMERG ~10 km, SMAP 9 km, POWER ~50 km), e
  o NDVI de 250 m mistura talhões vizinhos; abaixo de 5,4 ha o talhão cabe dentro de um pixel.
- **Laudos opcionais e catálogo indicativo.** Sem análise de solo e laudo, solo e pragas usam valores genéricos do
  catálogo; com eles, a hospedabilidade por espécie ainda precisa de validação local.
- **Conversas na nuvem duram o quanto dura a instância.** No Cloud Run as conversas ficam num SQLite no disco da
  instância, que some quando ela desliga depois de um tempo sem uso. A página avisa quando isso acontece (o agente
  recomeça sem o histórico). Guardar de vez pede um banco externo (Cloud SQL) em `FIELD_SHIFT_SESSION_URI`.
- **Margem de referência, não da fazenda.** Produtividade e custo são os de um painel da CONAB, e o preço de
  referência é a média de um ano no estado, não o da praça do talhão nem o de hoje. O algodão não conta a venda do
  caroço, então a margem dele fica abaixo da real; algodão de 1ª e de 2ª safra recebem a mesma produtividade. O
  custo do gergelim vem de lavouras no Pará, não no Mato Grosso, e inclui 20% da adubação da soja, que a soja da
  CONAB já conta. Os custos do feijão-caupi, da crotalária e da braquiária são de 2020 e 2021, levados a 2026 pela
  alta do custo do milho safrinha da CONAB no mesmo painel. O do nabo forrageiro é de um ensaio da Embrapa Trigo na
  Região Sul, e o do milheto é estimativa do projeto.

## Roadmap

O MVP responde à pergunta do desafio para um ponto no Cerrado. O que já foi feito está descrito nas seções acima e
no histórico de avaliações; aqui fica só o que falta.

**1. Veracidade dos dados**
- [ ] Fontes para os 9 valores do catálogo ainda estimados: forragem de soja e de algodão de 1ª e de 2ª safra;
  nitrogênio deixado pelo algodão de 1ª e de 2ª safra e pelo gergelim; palha do gergelim; água no ciclo da braquiária; nematoide de cisto no gergelim
- [ ] Fonte para o custo do milheto, que é estimativa do projeto
- [ ] Custos de 2024 em diante para feijão-caupi, crotalária e braquiária: hoje são fontes de 2020 e 2021 levadas a
  2026 pela alta do custo do milho safrinha da CONAB no mesmo painel
- [ ] Revisão por um agrônomo: onde há fonte, vale a fonte, mas nenhum valor passou por um
- [ ] Adiado: fontes da Fundação MT. O ensaio de Rondonópolis saiu na Nematropica, que recusa o acesso automático,
  e a notícia no site da fundação saiu do ar; entra quando houver o PDF

**2. Produto**
- [ ] Novo nome do projeto
- [ ] Deploy de novo depois da troca de nome: os recursos do Cloud Run foram removidos em dezembro de 2026, e
  `make deploy` recria tudo
- [ ] Adiado: conversas guardadas fora da instância para sobreviverem quando ela desliga. Pelo custo, Cloud SQL
  fica ligado o mês todo (cerca de US$ 12 a 20 em São Paulo), e o Agent Engine Sessions cobra por uso; volta
  junto com o deploy
- [ ] Login, por último

## Contribuindo

Contribuições são bem-vindas, de código e de conhecimento agronômico. Uma fonte publicada para um valor do
catálogo, ou a revisão de um agrônomo, vale tanto quanto uma correção de código. O
[CONTRIBUTING.md](CONTRIBUTING.md) explica como preparar o ambiente, as regras para uma fonte entrar no catálogo e
o que um pull request precisa passar. Para uma fonte ou um erro, há modelos de issue. Uma falha de segurança, como
um segredo que vaza, não vai numa issue pública: o [SECURITY.md](SECURITY.md) diz como reportar. Quem participa
segue o [código de conduta](CODE_OF_CONDUCT.md).

## Licença

Código sob a [licença Apache 2.0](LICENSE). Os dados de terceiros que o projeto usa seguem os termos de quem os
publica: NASA, CONAB, IBGE e as fontes listadas em [`docs/catalogo-fontes.md`](docs/catalogo-fontes.md).

---

<sub>Dados: NASA POWER (NASA Langley Research Center), MODIS MOD13Q1 (ORNL DAAC), GPM IMERG (GES DISC e Giovanni), GLDAS 2.2 com assimilação do GRACE/GRACE-FO (GES DISC e Giovanni), SMAP L4 (NSIDC DAAC), HLS v2.0 (LP DAAC); custos de produção e preços agropecuários da CONAB e preços da Produção Agrícola Municipal do IBGE. Projeto de estudo, sem vínculo com a NASA nem com o Space Apps Challenge.</sub>
