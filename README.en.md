# Swath

[![CI](https://github.com/carvalhocaio/swath/actions/workflows/ci.yml/badge.svg)](https://github.com/carvalhocaio/swath/actions/workflows/ci.yml)

**An agent and deterministic web tool that compares crop rotations using NASA climate and satellite data.**

Live public demo (form mode, no key required): **[swath-agro.fly.dev](https://swath-agro.fly.dev)**

This is a short summary in English. The full documentation is the [README in Portuguese](README.md), and the
application itself talks to the farmer and writes its report in Brazilian Portuguese.

Swath started as an exploration of the NASA Space Apps Challenge 2026 challenge
[*Field Shift: Adapting Farms with NASA Data*](https://www.spaceappschallenge.org/2026/challenges/adapting-farms-with-nasa-data/),
rebuilt outside the competition as a deterministic FastAPI + Nuxt 4 web application and a
[Google Agent Development Kit (ADK)](https://github.com/google/adk-python) workflow.

> [!IMPORTANT]
> It is a **decision-support** tool. It does not replace the farmer or a local agronomist. The agronomic values
> in its catalog are indicative, and none has been reviewed by an agronomist: where a published source exists,
> the source's value is used.

## What it does

The farmer says where the field is (draws its outline on a map or searches among 3,226 Brazilian municipalities), what is planted today and what matters most,
either in a **form** that needs no key at all or in a **conversation** in plain language, using a server Gemini key or your own **BYOK** key (Google Gemini, OpenAI, Anthropic, OpenRouter or Groq, tested in the browser and stored only in `sessionStorage`). Swath fetches 20 years of climate and 3 years of vegetation data for that
place, scores every feasible rotation of the Brazilian Cerrado calendar and writes a report comparing the
**current rotation with three alternatives**. For each one, the report says why it was suggested, what evidence
supports it, what it gains and loses against the current rotation, and what still has to be checked in the
field.

The form gets the same analysis as the conversation, with no model: the report is written straight from the
computed JSON, in the same sections, and a test checks that every number in it is in that JSON. It reads less
smoothly than Gemini's text, but it cannot cite a number the analysis does not have.

The conversation takes several turns. The agent asks for what is missing, and after the report it can redo the
scoring for new priorities ("what if income matters most?") without fetching the data again, or answer a short
question about the report.

## The principle: the LLM does not compute

The main risk of an "agronomist agent" is plausible but wrong advice, so the work is split:

- **Numbers** come only from deterministic, tested code (`src/swath/domain/`).
- **Agronomic knowledge** comes from a curated, versioned catalog
  ([`crops.yaml`](src/swath/domain/crops.yaml)), where **143 of 143 values (100%)** cite a published open source.
- **The LLMs** (Gemini) understand the request, write the report from the computed JSON and review the draft
  against that same JSON.

## Data

| Source | What it becomes |
|---|---|
| NASA POWER | 20 years of daily weather, reference evapotranspiration, heat and frost |
| GPM IMERG | Monthly and daily rain, onset of the rainy season, dry spells |
| SMAP L4 | Root-zone soil moisture left for the second crop |
| GLDAS (with GRACE-FO) | Groundwater trend, as context for irrigation |
| MODIS NDVI | Green and bare months, a check of the declared calendar |
| HLS (Landsat and Sentinel-2, 30 m) | With a field outline, patches that stay less green inside the field |
| CONAB and IBGE | Variable costs, expected yields and farm-gate prices, for income in reais |

Without an Earthdata token, rain comes from NASA POWER only, and SMAP, GLDAS and HLS are left out; the report
lists what is missing.

## How rotations are scored

A rotation is one farming year with up to three slots: summer crop, second crop (*safrinha*) and an off-season
cover. The catalog has 13 crops, among them soybean, corn, cotton, sorghum, millet, sunn hemp, cowpea, sesame,
sunflower, forage radish and brachiaria. Each feasible rotation gets a 0-1 score on six goals: water, soil, nitrogen,
pests (mainly nematode hosting), income and forage (only when the farm has cattle). The total is the average
weighted by the farmer's priorities, times a climate viability factor for water deficit, heat and frost.

Income is the margin per hectare over variable cost. It uses CONAB costs and the farm-gate price of the field's
own state, adjusted to the municipality when IBGE has data nearby. Outside Brazil, or without a CONAB panel near
the field, income is left out of the score and the report says why. Planting windows shift with the local onset of
the rains, and in the tropical northern hemisphere they shift by six more months.

## Getting started

You need Python 3.12+ and [uv](https://docs.astral.sh/uv/). No key is required: the form on the `make mapa`
page uses public data only (NASA POWER, MODIS, CONAB and IBGE). A Gemini API key from
[Google AI Studio](https://aistudio.google.com/apikey) adds the conversation and the evaluations, and a free
[Earthdata token](https://urs.earthdata.nasa.gov/users/new) (or `EARTHDATA_USERNAME`/`EARTHDATA_PASSWORD` for automatic 60-day renewal in runtime) adds GPM IMERG rain, SMAP, GLDAS and HLS. Keys are
yours: calls go through your own account and quota, and nothing passes through a project server.

```bash
git clone https://github.com/carvalhocaio/swath.git
cd swath
make sync
cp .env.example .env   # keys are optional
make mapa              # FastAPI + Nuxt 4 page on http://127.0.0.1:8765
```

With Docker, `docker compose up --build -d` serves the same single-port app on `http://127.0.0.1:8765` with no Python
or Node.js install in runtime; Swath is intentionally stateless (no user accounts or login), so read the warning in "Rodar no seu servidor" in the Portuguese README before
opening it to other people.

With a Gemini key, `make demo` runs the example field end to end, and `make chat` talks to the agent in the terminal. The first query
for a new place takes about 2 minutes, because the MODIS API is slow; responses are recorded in `fixtures/http`,
so the next queries for that place are instant.

The test suite runs **offline and without keys**, on recorded NASA responses and scripted LLMs:

```bash
make test
```

## Known limitations

- The planting calendar is the Cerrado's, shifted by the onset of the rains; cycle lengths are not recomputed, and
  there are no winter crops (wheat, oats).
- **143 of 143 (100%)** agronomic catalog values in `crops.yaml` have a published open source, though none has been reviewed by an agronomist yet. In `economics_estimates.yaml`, **100% of crops** also cite open published sources: brachiaria uses direct 2025 Cerrado data (*Agrarian Academy* 2026), while cowpea, sunn hemp, and millet come from pre-2024 sources indexed to 2026 via CONAB. All of them are marked in the report and on the `/references` page.
- The margin uses reference yields and costs, not the farm's own.
- Rain and soil data come from the center of the field, at 9 to 50 km resolution; the 250 m NDVI mixes in
  neighboring fields.

## Contributing

Contributions are welcome, both code and agronomic knowledge. A published source for a catalog value counts as
much as a code fix. The [contributing guide](CONTRIBUTING.md), the [code of conduct](CODE_OF_CONDUCT.md) and the
[security policy](SECURITY.md) are in Portuguese; issues and pull requests in English are fine too.

## License

Code under the [Apache 2.0 license](LICENSE). Third-party data follows the terms of its publishers: NASA, CONAB,
IBGE and the sources listed in [`docs/catalogo-fontes.md`](docs/catalogo-fontes.md).
