# Field Shift

Exploração do desafio **"Field Shift: Adapting Farms with NASA Data"** (NASA Space Apps 2026),
refeito como um workflow de agentes com **Google ADK for Python** (`google-adk==2.16.1`, Workflow API).

Dado um talhão (coordenadas, rotação atual e prioridades do produtor), o agente compara
a rotação atual com 3 alternativas usando dados da NASA e explica cada uma (por que foi
sugerida, evidência, benefícios, riscos e lacunas).

```
START → intake (LLM) ─┬─ climate (NASA POWER) ─┐
                      └─ vegetation (MODIS) ───┴─ nasa_data (join)
nasa_data → rotations (pontuação determinística) → strategist (LLM) → reviewer (LLM)
```

**Princípio:** o LLM não calcula nem inventa agronomia. Os números vêm de nós determinísticos
(`domain/`) e de um catálogo curado (`domain/crops.yaml`, valores indicativos). Os agentes
extraem o perfil, explicam e revisam o relatório contra os dados.

## Dados

| Fonte | O que vira | Acesso |
|---|---|---|
| NASA POWER (diário, 2005-2024) | chuva, ET0 (Hargreaves), balanço hídrico, dias ≥ 35 °C, geada, umidade da zona radicular, início das chuvas e tendência | API aberta |
| MODIS MOD13Q1 NDVI 250 m (ORNL DAAC) | meses verdes/descobertos observados; confere o calendário declarado | API aberta |

As respostas ficam gravadas em `fixtures/http` (modo `live` grava, `replay` só lê), então
os testes e o ponto de demonstração rodam offline.

## Uso

```bash
cp .env.example .env   # preencha GOOGLE_API_KEY
make sync
make test              # offline: NASA gravado + LLM roteirizado
make demo              # talhão de exemplo (-12.8, -56.2) com Gemini
make web               # Dev UI do ADK
```

## Limites conhecidos (MVP)

- Calendário fixo do Cerrado (verão → safrinha → entressafra), hemisfério sul.
- Catálogo com ~13 culturas e pesos indicativos: validar com pesquisa local.
- POWER tem grade de ~0,5°; NDVI de 250 m mistura talhões vizinhos.
- Intake é de um turno: a mensagem precisa trazer local, rotação e prioridades.
- Próximos passos: SMAP/GPM/GRACE via `earthaccess`, análise de solo, preços, `adk eval`.
