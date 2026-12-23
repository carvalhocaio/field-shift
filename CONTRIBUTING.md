# Como contribuir

O Swath é aberto para quem quiser usar e para quem quiser melhorar. Há dois jeitos de contribuir, e os dois
valem o mesmo:

- **Conhecimento agronômico:** trazer uma fonte publicada para um valor do catálogo, corrigir um valor que a fonte
  contradiz ou apontar uma regra que não bate com o campo. Não precisa saber programar.
- **Código:** corrigir um erro, cobrir um caso que falta, melhorar o relatório ou a página do mapa.

O produto precisa ser confiável. Por isso as regras abaixo são mais rígidas para dados do que para código.

## Antes de começar

- Para uma mudança grande, abra uma issue antes do pull request e descreva o que quer fazer.
- Para uma fonte ou correção do catálogo, use o modelo de issue **Fonte ou correção do catálogo**. Ele pede o que
  é preciso para conferir.
- Para um erro, use o modelo **Erro**. Diga o talhão (ou as coordenadas) e o que esperava ver.
- Para uma falha de segurança, não abra issue: siga o [SECURITY.md](SECURITY.md).
- Quem participa segue o [código de conduta](CODE_OF_CONDUCT.md).
- As PRs do Dependabot passam pelo CI. A que muda o `google-adk` só entra depois de `make eval`, porque o ADK
  muda o comportamento do agente sem quebrar os testes.

## Preparando o ambiente

Pré-requisitos: Python 3.12+ e [uv](https://docs.astral.sh/uv/) para o backend; Node.js 22+ e
[pnpm 12](https://pnpm.io/) caso vá mexer no frontend (`web/`).

```bash
git clone https://github.com/carvalhocaio/swath.git
cd swath
make sync
make test
```

Para o frontend Nuxt 4 / Vue 3:

```bash
make web-install
make web-test
make web-build
make web-e2e
```

Os testes rodam **sem rede e sem chave**: leem as respostas da NASA gravadas em `fixtures/` e usam LLMs
roteirizados. O formulário do `make mapa` também roda sem chave. Só para a conversa com o agente (`make demo`,
`make chat`, a aba "Conversa" do `make mapa`) ou as avaliações (`make eval`) você precisa de uma chave do Gemini
no `.env`. Veja [Começando](README.md#começando).

Quem mexe na pontuação ou no catálogo muda os dois modos de uma vez: a conversa e o formulário usam a mesma
análise ([`analysis.py`](src/swath/analysis.py)). Um número novo no JSON da análise que deva aparecer no
relatório entra no prompt do `strategist` e no relatório do formulário
([`report.py`](src/swath/report.py)).

Instale também os hooks do pre-commit, que rodam o Ruff e checagens básicas a cada commit:

```bash
uv run pre-commit install
```

## Mudanças de código

- `make check` (`ruff`, `mypy` e `pytest` offline) precisa passar. Se alterar `web/`, rode também `make web-test`,
  `make web-build` e `make web-e2e`. É o que o CI roda em cada pull request. A `main` é protegida: o pull request
  entra com o CI verde e a aprovação de quem mantém o projeto ([CODEOWNERS](.github/CODEOWNERS)).
- O workflow [Segurança](.github/workflows/security.yml) roda o [Trespass](https://github.com/carvalhocaio/trespass)
  em cada push e pull request: segredos, padrões de código inseguro e CVEs das dependências (`uv.lock` e
  `web/pnpm-lock.yaml`). Um achado de severidade alta ou crítica reprova o pull request.
- Teste novo para comportamento novo. Os testes ficam em `tests/` (backend) e `web/tests/` (frontend).
- O LLM não calcula: notas, margens, riscos e alertas vêm do código em `src/swath/domain/`. Os nós de LLM
  só extraem o perfil e escrevem o texto a partir do JSON calculado. Mantenha essa divisão.
- Os pesos e limites da nota são constantes nomeadas em `domain/rotations.py`. A página `/references` (e
  `/api/references`) mostra os mesmos números, então mude o valor só ali.
- Uma chamada nova à NASA, ou a outro serviço, precisa de gravação em `fixtures/http` para os testes. Grave com
  `SWATH_DATA_MODE=live` e confira antes de commitar: **nenhuma gravação pode conter token, senha ou
  chave**. Gravações que não fazem parte da mudança saem com `git clean -fq fixtures/http`.
- Mudanças em prompts ou em valores que alteram o relatório devem passar pelo `make eval-report`. Ele usa a sua
  chave e leva de 10 a 15 minutos. Se você não puder rodar, diga no pull request, que a manutenção roda.
- Commits em inglês, no formato `tipo: descrição` (`feat:`, `fix:`, `docs:`, `test:`, `refactor:`).

## Mudanças no catálogo

Os valores agronômicos ficam em
[`src/swath/domain/crops.yaml`](src/swath/domain/crops.yaml). As culturas sem planilha da CONAB têm
custo e produtividade em
[`economics_estimates.yaml`](src/swath/domain/economics_estimates.yaml). Cada valor com fonte tem uma
referência:

```yaml
refs:
  heat_sensitivity:
    - {source: fao66_2012, page: 41, stance: apoia, note: "Ótimo entre 20 e 30 °C; a 35 °C há aborto de flores."}
```

- **Só fonte publicada e aberta:** boletim da Embrapa, artigo revisado por pares, publicação oficial (FAO, USDA,
  CONAB, IBGE). A fonte entra em `sources:` com a citação e um link que qualquer pessoa consiga abrir.
- **`page` é a página do PDF**, não a numeração impressa, para que quem confere ache o trecho direto.
- **A nota diz só o que a página diz.** Uma conta sua (somar fases de uma tabela, converter unidade) ou uma
  inferência (frio que vira geada, um estudo de outra espécie) fica escrita como tal na nota: "o artigo não dá o
  total", "é inferência a partir disso".
- **`stance: apoia`** quando a fonte sustenta o valor. **`stance: diverge`** quando ela discorda, mas o valor fica,
  porque outra fonte melhor o sustenta ou as fontes discordam entre si. A nota diz por que o valor foi mantido.
- **Quando a fonte contradiz o valor e nenhuma outra o sustenta, o valor muda para o da fonte**, e a nota termina
  com "Antes X; ajustado à fonte." A escala de 0 a 1 é do projeto: a fonte confirma a direção e a ordem de
  grandeza, não o número exato.
- Rode `make catalogo-fontes` para regerar [`docs/catalogo-fontes.md`](docs/catalogo-fontes.md). Um teste falha se
  o arquivo ficar desatualizado.
- Um valor que mudou entra na tabela de mudanças da seção
  [Fontes do catálogo](README.md#fontes-do-catálogo) do README.

Ninguém do projeto é agrônomo. Uma revisão de quem é da área, mesmo de poucos valores, é das contribuições mais
úteis que o projeto pode receber.

## Documentação

- Texto em português do Brasil, direto, sem emojis.
- O README descreve o que o projeto faz hoje. Quando a mudança altera um comportamento descrito lá, atualize o
  trecho no mesmo pull request.

## Licença

Ao contribuir, você concorda que a sua contribuição seja distribuída sob a [licença Apache 2.0](LICENSE) do
projeto.
