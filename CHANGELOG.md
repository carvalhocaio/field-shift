# Changelog

Todas as mudanças relevantes deste projeto são documentadas neste arquivo.

O formato segue [Keep a Changelog](https://keepachangelog.com/pt-BR/1.0.0/) e o projeto adota [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added

- Aba **Conversa com BYOK multi-provedor** (`Google Gemini`, `OpenAI`, `Anthropic`, `OpenRouter`, `Groq`): o usuário informa provedor, modelo e chave, valida a conexão em `POST /api/conversa/testar` e usa a conversa mesmo em instâncias públicas sem `GOOGLE_API_KEY` (chave mantida apenas no `sessionStorage` do navegador).
- Arquivo `web/public/llms.txt` e `aria-label` nos controles do Leaflet-Geoman para acessibilidade 100/100.

### Improved

- Barra de ações do relatório (`ReportView.vue`) redistribuída em duas linhas equilibradas na lateral e uma linha única na leitura expandida.

## [0.2.0] - 2026-12-23

### Changed

- Projeto renomeado de **Field Shift** para **Swath** (`src/swath/`, CLI `swath`, variáveis `SWATH_*` mantendo compatibilidade com `FIELD_SHIFT_*` via `AliasChoices`).
- Servidor web migrado para **FastAPI + Uvicorn** (`src/swath/api/app.py`) com streaming NDJSON no formulário (`/api/relatorio`) e na conversa (`/api/conversa`), compressão GZip seletiva, cache imutável para assets estáticos `/_nuxt/*`, cabeçalhos de segurança e rate limit por IP.

### Added

- Frontend **Nuxt 4 / Vue 3 + Tailwind CSS v4** (`web/`) compilado estaticamente para `web/.output/public` e servido pelo FastAPI em porta única (`8765`, sem Node.js em runtime).
- Sistema de design cartográfico **Campo** (claro) e **Orbital** (escuro), mapa Leaflet + Geoman empacotados localmente, busca offline de **3.226 municípios** brasileiros (`/api/municipios`), renderização segura de Markdown via AST (sem `v-html`) e exportação em PDF/Markdown/JSON.
- Páginas dedicadas `/references`, `/about` e `/contributing` padronizadas no mesmo layout editorial com rodapé versionado.
- **143 de 143 (100%)** valores agronômicos em `src/swath/domain/crops.yaml` com fonte científica aberta citada página a página e `docs/catalogo-fontes.md` regenerado.
- `Dockerfile` multi-stage (`node:22-slim` + `pnpm@12` → `python:3.12-slim` + `uv`, usuário não-root UID `10001`, `HEALTHCHECK`), `compose.yaml`, `fly.toml` para instância pública gratuita (`swath-agro` em `iad`), CI unificado (`python` + `web` + `e2e` com Playwright) e workflow de release (`GHCR` + GitHub Release).
- Suíte de testes ampliada com `mypy` estrito, `pytest-cov`, `Vitest` e `Playwright` E2E.

## [0.1.0] - 2026-12-17

### Added

- Workflow inicial **Field Shift** com Google ADK (`intake`, `extract`, `climate`, `vegetation`, `soil`, `groundwater`, `rotations`, `strategist`, `reviewer`).
- Integração determinística com 6 fontes da NASA (POWER, GPM IMERG, SMAP L4, GLDAS/GRACE-FO, MODIS MOD13Q1, HLS 30 m) e dados econômicos da CONAB e IBGE.
- Modo formulário sem LLM, modo conversa com Gemini, gravação/replay offline em `fixtures/http`, página `/references` e conjuntos de avaliação (`adk eval`).
