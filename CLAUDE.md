# Swath — Guia para Agentes e Contribuidores

**Swath** compara rotações de culturas para um talhão agrícola usando dados climáticos e de satélite da NASA (POWER, GPM IMERG, SMAP L4, GLDAS/GRACE-FO, MODIS MOD13Q1, HLS 30 m) e economia regional da CONAB e IBGE.

Stack: **Python 3.12 · FastAPI · Uvicorn · Google ADK · Nuxt 4 · Vue 3 · Tailwind CSS v4 · Leaflet · uv · pnpm 12**

## Princípio inegociável: o LLM não calcula

- **Números, margens, viabilidade climática e alertas** nascem exclusivamente no domínio determinístico (`src/swath/domain/`, `src/swath/analysis.py`, `src/swath/report.py`).
- **Os nós LLM** (`src/swath/agents/`) servem apenas para entender a conversa (`intake`/`extract`), redigir o relatório (`strategist`) e conferir os números contra o JSON calculado (`reviewer`).
- **Modo Formulário** (`POST /api/relatorio`) nunca depende de `GOOGLE_API_KEY`.

## Regras do catálogo científico (`crops.yaml`)

- Cada parâmetro agronômico em `src/swath/domain/crops.yaml` exige fonte publicada e aberta com página exata do PDF (ou `web: true`), `stance: apoia | diverge` e nota fiel ao texto original.
- Após qualquer edição em `crops.yaml`, regenere a documentação com:
  ```bash
  uv run python -m swath.domain.catalog_sources
  ```
  (Um teste em `tests/domain/test_catalog_sources.py` falha se `docs/catalogo-fontes.md` ficar desatualizado.)

## Segurança e Frontend (`web/`)

- **Nunca use `v-html` ou `innerHTML`** no frontend; Markdown deve passar pelo renderizador AST seguro (`web/app/components/MarkdownContent.vue`).
- **Sem `reka-ui`:** mantenha abas, collapsibles e controles usando HTML nativo + Vue + WAI-ARIA.
- **Fixtures offline:** gravações em `fixtures/http/` nunca podem conter tokens, senhas ou headers de autorização.
- **Variáveis de ambiente:** prefira `SWATH_*` (aliases `FIELD_SHIFT_*` permanecem aceitos por retrocompatibilidade em `src/swath/settings.py`).

## Comandos de verificação

```bash
# Backend Python (offline, modo replay)
uv run ruff check .
uv run ruff format --check .
uv run mypy src
uv run pytest --cov=swath --cov-report=term-missing

# Frontend Nuxt 4
pnpm --dir web check-types
pnpm --dir web test
pnpm --dir web generate
pnpm --dir web test:e2e
```

## Convenção de commits

Use Conventional Commits em inglês (`feat:`, `fix:`, `docs:`, `style:`, `perf:`, `ci:`, `test:`, `refactor:`).
