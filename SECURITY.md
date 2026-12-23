# Segurança

## Versões cobertas

As correções de segurança entram na branch `main` e saem na versão seguinte. Versões já publicadas, como a
`v0.1.0` e a `v0.2.0`, não recebem correção à parte: atualize para a mais recente.

## Como reportar uma vulnerabilidade

Não abra uma issue pública: ela mostra o problema a todos antes da correção.

Use o relato privado do GitHub: na aba **Security** do repositório, botão **Report a vulnerability**. Só os
mantenedores veem o relato, e a conversa sobre a correção acontece ali.

Ajuda incluir:

- o que dá para fazer com a falha e quem é afetado (quem roda o projeto na própria máquina, a instância pública no
  Fly.io, um deploy no Cloud Run ou quem colabora no repositório);
- os passos para reproduzir, com a versão (o commit) usada;
- se você já sabe, onde está no código e como corrigir.

O projeto é mantido no tempo livre, então a primeira resposta pode levar alguns dias. Depois da correção, o relato
pode ser publicado como aviso de segurança do repositório, com crédito a quem reportou, se essa pessoa quiser.

## O que conta como vulnerabilidade

- Vazamento de segredo: a chave do Gemini (`GOOGLE_API_KEY`) ou o token do Earthdata (`EARTHDATA_TOKEN`) indo
  parar num log, numa resposta gravada em `fixtures/`, no relatório ou na página do mapa.
- A página do mapa (`make mapa`) aceitando conexão de fora da máquina, ou um pedido que a derrube ou leia
  arquivos do computador.
- Um texto do produtor, de uma fonte de dados ou de um laudo que faça o agente revelar segredos ou agir fora da
  análise (injeção de instrução).
- Uma falha no `deploy/cloud-run.sh` que deixe o serviço público ou dê a uma conta de serviço mais permissão do
  que ela precisa.

## O que não conta

- Um número errado no relatório, uma fonte mal citada ou um valor do catálogo sem fonte: são erros de conteúdo,
  e vão numa issue pública, com o modelo "Erro" ou "Fonte ou correção do catálogo".
- Uma vulnerabilidade já pública numa dependência: o Dependabot acompanha o `uv.lock`, o `web/pnpm-lock.yaml`,
  as ações do GitHub e a imagem do Docker. Se a falha da dependência alcança o Swath de um jeito que o aviso dela
  não cobre, aí sim é um relato.

## Como o projeto cuida dos segredos

- Os segredos ficam só no `.env`, que o `.gitignore` deixa fora do repositório. O `.env.example` traz os nomes,
  sem nenhum segredo preenchido.
- As respostas gravadas em `fixtures/` são guardadas pela URL e pelos parâmetros da consulta, sem os cabeçalhos:
  o token do Earthdata, que vai num cabeçalho, nunca entra numa gravação.
- O CI roda só com as gravações e com LLMs roteirizados, sem nenhum segredo.
- O GitHub varre segredos e bloqueia o push que traz um. O workflow
  [Segurança](.github/workflows/security.yml) roda o [Trespass](https://github.com/carvalhocaio/trespass) a cada push,
  pull request e semana, e os achados aparecem na aba **Security**, em Code scanning.
- O frontend Nuxt (`web/`) renderiza Markdown via AST seguro, sem `v-html` ou `innerHTML`, e o servidor envia
  cabeçalhos de segurança (`X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy` e `Permissions-Policy`).
- O servidor recusa pedidos com mais de 1 MB e aplica rate limiting por IP (`SWATH_RATE_LIMIT_PER_MIN`). Na sua
  máquina (`make mapa` / `swath --serve`) ele escuta só em `127.0.0.1`; na instância pública do Fly.io não há
  `GOOGLE_API_KEY` (apenas o modo formulário determinístico); no Cloud Run o serviço é privado.

## Se a sua chave vazou

Revogue a chave antes de qualquer outra coisa, mesmo que o commit já tenha sido apagado: um commit público pode
ter sido copiado.

- Chave do Gemini: apague-a no [Google AI Studio](https://aistudio.google.com/apikey) e crie outra.
- Token do Earthdata: revogue-o em [urs.earthdata.nasa.gov](https://urs.earthdata.nasa.gov/), na página de
  tokens do seu perfil, e gere outro.

Depois, troque o valor no seu `.env`.
