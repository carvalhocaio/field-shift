### 0. Como entendemos seu pedido

* **Talhão:** Talhão 800 ha - Lucas do Rio Verde (MT), com coordenadas geográficas informadas por você (Latitude: -12,8; Longitude: -56,2).
* **Rotação atual:** Soja no verão, seguida por Milho safrinha e pousio na entressafra.
* **Restrições da fazenda:** Não possui pecuária (`has_livestock = false`) e não possui estrutura para algodão (culturas de algodão de 1ª e 2ª safra foram excluídas).
* **Pesos das suas prioridades (de 0 a 1):**
  * **Solo:** 0,9 (foco alto na melhoria de palhada e cobertura)
  * **Pragas:** 0,9 (foco alto no controle e redução de nematoides)
  * **Renda:** 0,7
  * **Água:** 0,5
  * **Nitrogênio:** 0,3
  * **Forragem:** 0,0

---

### 1. O que os dados da NASA mostram sobre o talhão

* **Origem da chuva e acumulado anual:** Os dados de precipitação vêm do satélite **GPM IMERG** (grade de resolução de ~10 km), que mede a chuva mais perto da realidade do talhão do que a grade ampla do NASA POWER (~50 km). O GPM IMERG registra uma média anual de **1917,0 mm**, enquanto a estimativa do NASA POWER para o mesmo ponto é de **1495,0 mm** anuais. A variação recente contra o início da série histórica é de **-0,5%**.
* **Estação chuvosa e balanço hídrico:** O período chuvoso concentra-se entre outubro e abril, com pico em fevereiro (347,9 mm de chuva e balanço hídrico de +226,5 mm). A evapotranspiração potencial (ET0) — que é a quantidade de água que o solo e as plantas perdem para a atmosfera — varia entre 113,4 mm e 181,9 mm ao mês. Entre maio e setembro, instala-se o período seco, com balanço hídrico fortemente negativo (atingindo -154,0 mm em agosto).
* **Veranicos e início das chuvas:** Na média histórica de 20 anos analisada, o maior veranico dentro da estação chuvosa é curto, com média de **3,6 dias**. A data média de início das chuvas deslocou-se em **2,9 dias** ao longo de 20 anos, passando de 30/09 na primeira metade do período para 03/10 na segunda metade.
* **Água no solo na transição para a seca (SMAP):** Medida pelo satélite SMAP (que monitora a umidade na camada radicular de 0 a 100 cm), a água prontamente disponível no solo para a safrinha ao término das chuvas (mês 5 / maio) é de **91,0 mm na média histórica**, reduzindo-se para **67,0 mm no ano mais seco registrado**. O ponto de murcha permanente do solo é de 0,1651 m³/m³.
* **Cobertura vegetal observada (NDVI MODIS):** O NDVI é um índice de vegetação que varia de 0 a 1 e indica quanta vegetação verde e viva está cobrindo o solo. Na média observada entre 2022 e 2026 (112 observações), os meses com baixa cobertura verde (NDVI abaixo de 0,45) foram fevereiro (0,37, janela de colheita da soja e semeadura da safrinha) e de junho a outubro (entre 0,28 e 0,40), confirmando o período em que o solo fica desprotegido. O pico de biomassa verde ocorre no mês 4 (abril, NDVI de 0,89).

---

### 2. Análise da Rotação Atual e das Alternativas

#### Rotação Atual: Soja → Milho safrinha → Pousio

##### Por que foi sugerida
É o sistema atualmente praticado no talhão. Apresenta pontuação elevada em renda (0,85) e viabilidade de 0,90, porém não atende às suas principais prioridades (pesos 0,9 para solo e pragas), pois deixa o solo em pousio por 3 meses na seca e mantém alta a pressão de nematoides.

##### Evidência
* Soja (meses 10, 11, 12 e 1): água disponível (chuva efetiva + reserva) de 848,0 mm para uma necessidade de 550,0 mm (razão hídrica de 1,54).
* Milho safrinha (meses 2, 3, 4, 5 e 6): água disponível de 718,0 mm (incluindo 91,0 mm de reserva do solo via SMAP L4 na zona radicular de 0 a 100 cm no mês 5) para uma necessidade de 450,0 mm (razão hídrica de 1,59).
* Cobertura viva em 9 de 12 meses; protege 96% da chuva anual; palha estimada em 9 t/ha.
* Meses sem cultura viva: [7, 8 e 9].
* Hospedabilidade a nematoides das lesões (*Pratylenchus*) na entressafra avaliada em 0,8 (escala de 0 = não hospeda/supressora a 1 = ótima hospedeira).
* NDVI MODIS (2022-2026): meses com cobertura baixa (NDVI < 0,45) = [2, 6, 7, 8, 9, 10]; pico de verde no mês 4.
* Pontuação total ponderada: 0,559 (Água: 0,71 | Solo: 0,79 | Nitrogênio: 0,35 | Pragas: 0,32 | Renda: 0,85 | Forragem: 0,0).

##### Benefícios
Mantém o maior retorno econômico relativo do comparativo (nota de renda 0,85) e alta viabilidade técnica (0,90), além de manter o solo protegido durante 96% das chuvas anuais com 9 t/ha de palhada.

##### Riscos e o que validar no campo
* Nematoides são prioridade, mas o milho safrinha multiplica *Pratylenchus* na entressafra (hospedabilidade 0,8): o sistema tende a manter ou aumentar a população. É indispensável confirmar a espécie presente com análise nematológica.
* Semeadura do milho safrinha após o fim de fevereiro eleva muito o risco de falta d'água no enchimento de grãos.
* O milho safrinha tem sensibilidade térmica relevante (0,5), enfrentando média de 2,4 dias de estresse por calor (temperatura máxima ≥ 35 °C) em seu ciclo.
* Vulnerabilidade hídrica no solo: a disponibilidade hídrica da safrinha depende de 91,0 mm de reserva no perfil; no ano mais seco registrado pelo SMAP, essa reserva caiu para 67,0 mm no mês 5, reduzindo a margem de segurança no final do ciclo.

---

#### Alternativa 1: Soja → Crotalária (*spectabilis* / *ochroleuca*) → Pousio

##### Por que foi sugerida
Foi indicada para focar diretamente na redução de nematoides (prioridade 0,9 do produtor) e na fixação biológica de nitrogênio, alcançando a maior nota ponderada geral (0,672) com viabilidade de 0,91.

##### Evidência
* Soja: água disponível de 848,0 mm contra necessidade de 550,0 mm (razão hídrica de 1,54).
* Crotalária (meses 2, 3, 4, 5 e 6): água disponível de 718,0 mm (incluindo 91,0 mm de reserva do solo via SMAP L4 no mês 5) para necessidade de 300,0 mm (razão hídrica de 2,39).
* Cobertura viva em 9 de 12 meses; protege 96% da chuva anual; palha estimada em 9 t/ha.
* Meses sem cultura viva: [7, 8 e 9].
* Hospedabilidade a nematoides das lesões na entressafra reduzida para 0,0 (supressora/não hospedeira).
* Comparativo em relação à rotação atual (`versus_current`): nota total +0,113; pragas +0,43; nitrogênio +0,65; água +0,05; solo 0,00; renda -0,30.

##### Benefícios
Apresenta ganho substancial de +0,43 no índice de pragas ao zerar a multiplicação de *Pratylenchus* na safrinha; ganho de +0,65 em nitrogênio (atingindo pontuação máxima de 1,0); e ganho de +0,05 em segurança hídrica devido ao baixo consumo de água da leguminosa (300,0 mm).

##### Riscos e o que validar no campo
* Apresenta uma perda expressiva de 0,30 em renda na comparação com a rotação atual (a nota cai de 0,85 para 0,55), pois a receita fica restrita a uma eventual venda de sementes.
* Não agrega ganho de solo em relação ao milho (diferença nula de 0,00), mantendo os mesmos 3 meses de solo descoberto na seca [7, 8 e 9].
* Reduz populações de nematoides de galha e das lesões, mas exige validação prévia de mercado para sementes caso busque receita na safrinha.
* Risco hídrico no solo: a água calculada para a safrinha inclui 91,0 mm de reserva do SMAP no mês 5, a qual pode recuar para 67,0 mm em anos mais secos.

---

#### Alternativa 2: Soja → Gergelim → Pousio

##### Por que foi sugerida
Sugerida como opção de diversificação de família botânica para quebra de ciclos de pragas e doenças na safrinha com menor demanda de água, preservando boa parte da receita comercial (viabilidade de 0,91).

##### Evidência
* Soja: água disponível de 848,0 mm para demanda de 550,0 mm (razão de 1,54).
* Gergelim (meses 2, 3, 4, 5 e 6): água disponível de 718,0 mm (incluindo 91,0 mm de reserva do solo via SMAP L4 no mês 5) contra necessidade de 300,0 mm (razão hídrica de 2,39).
* Cobertura viva em 9 de 12 meses; protege 96% da chuva anual; palha estimada em 5 t/ha.
* Meses sem cultura viva: [7, 8 e 9].
* Hospedabilidade a nematoides das lesões na entressafra avaliada em 0,3.
* Comparativo em relação à rotação atual (`versus_current`): nota total +0,037; pragas +0,17; nitrogênio +0,15; água +0,05; renda -0,05; solo -0,08.

##### Benefícios
Melhora o manejo de pragas em +0,17 em comparação com a atual (hospedabilidade cai de 0,8 para 0,3); ganha +0,05 em água; avança +0,15 em nitrogênio e preserva uma nota de renda competitiva (0,80).

##### Riscos e o que validar no campo
* Apresenta perda de 0,08 no índice de solo em relação à rotação atual, reduzindo o aporte de palhada de 9 t/ha para 5 t/ha e mantendo o talhão descoberto nos meses 7, 8 e 9.
* Apresenta perda de 0,05 na renda comparada ao milho safrinha, com o risco adicional de depender de um mercado de exportação concentrado.
* Risco de solo no SMAP: em anos mais secos, a reserva disponível no mês 5 cai de 91,0 mm para 67,0 mm.

---

#### Alternativa 3: Soja → Sorgo granífero → Braquiária *ruziziensis* (consórcio)

##### Por que foi sugerida
Elaborada para atender com pontuação máxima à prioridade de solo do produtor (peso 0,9), eliminando a entressafra descoberta e maximizando a formação de biomassa (viabilidade de 0,87).

##### Evidência
* Soja: água disponível de 848,0 mm para necessidade de 550,0 mm (razão de 1,54).
* Sorgo granífero (meses 2, 3, 4, 5 e 6): água disponível de 718,0 mm (com 91,0 mm de reserva do SMAP no mês 5) para necessidade de 380,0 mm (razão de 1,89).
* Braquiária *ruziziensis* em consórcio (meses 2, 3, 4, 5, 6, 7, 8 e 9): água disponível de 777,0 mm (com 91,0 mm de reserva no mês 5) para necessidade de 300,0 mm (razão de 2,59).
* Cobertura viva em 12 de 12 meses; protege 100% da chuva anual; palha estimada em 16 t/ha.
* Meses sem cultura viva: nenhum (0 meses descobertos).
* Hospedabilidade a nematoides das lesões na entressafra: 0,9.
* Comparativo em relação à rotação atual (`versus_current`): nota total +0,006; solo +0,21; nitrogênio 0,00; renda -0,05; pragas -0,04; água -0,06.

##### Benefícios
Ganha expressivos +0,21 na nota de solo (atinge a nota máxima de 1,0), elevando a produção de palha para 16 t/ha e mantendo o solo protegido durante todos os meses do ano (100% da chuva coberta). O sorgo granífero atua como opção viável para semeadura tardia, caso o milho safrinha perca sua janela ideal de plantio.

##### Riscos e o que validar no campo
* Nematoides são prioridade, mas a *Braquiária ruziziensis* multiplica *Pratylenchus* na entressafra (hospedabilidade de 0,9, maior que a do milho): o sistema tende a manter ou aumentar a população. Gera perda de 0,04 em pragas frente à rotação atual. Deve-se evitar a braquiária onde a soja já sofre com *Pratylenchus brachyurus*, sendo indispensável confirmar a espécie via análise nematológica.
* Apresenta perda de 0,06 no índice de água em relação à rotação atual (consumo prolongado pela forragem na seca) e perda de 0,05 na renda comparada ao milho safrinha.
* A braquiária mantém o solo coberto na seca e alimenta o gado (em sistemas de integração lavoura-pecuária, embora a fazenda não possua animais no momento), exigindo dessecação criteriosa antes da semeadura da soja.
* Dependência da umidade do solo: em anos mais secos, a reserva radicular (SMAP mês 5) cai de 91,0 mm para 67,0 mm.

---

### 3. Tabela-resumo comparativa

| Rotação | Nota Total | Viabilidade | Água | Solo | Nitrogênio | Pragas | Renda | Palha Est. | Meses sem Cobertura |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Atual: Soja → Milho → pousio** | 0,559 | 0,90 | 0,71 | 0,79 | 0,35 | 0,32 | **0,85** | 9 t/ha | [7, 8, 9] |
| **Alt. 1: Soja → Crotalária → pousio** | **0,672** | **0,91** | **0,76** | 0,79 | **1,00** | **0,75** | 0,55 | 9 t/ha | [7, 8, 9] |
| **Alt. 2: Soja → Gergelim → pousio** | 0,596 | **0,91** | **0,76** | 0,71 | 0,50 | 0,49 | 0,80 | 5 t/ha | [7, 8, 9] |
| **Alt. 3: Soja → Sorgo → Braquiária** | 0,565 | 0,87 | 0,65 | **1,00** | 0,35 | 0,28 | 0,80 | **16 t/ha** | **Nenhum** |

#### O que vale para todas as rotações:
* **Regras regionais:** Vazio sanitário da soja em Mato Grosso (junho a setembro): cultivo de soja autorizado estritamente no verão, sendo proibido na safrinha.
* **Riscos comuns compartilhados:**
  * Soja: passa por aproximadamente 17 dias no ciclo com temperaturas máximas ≥ 35 °C (sensibilidade térmica de 0,4).
  * Soja: hospedeira natural de nematoides (*Pratylenchus brachyurus* e *Heterodera glycines*).

---

### 4. Lacunas de dados

* **Ausência de análise laboratorial do talhão:** Não foram informados dados locais de textura do solo, teor de matéria orgânica, teores de fósforo/potássio e laudo de contagem/identificação de nematoides; as notas de solo e pragas baseiam-se nos valores padronizados do catálogo.
* **Resolução da grade NASA POWER:** A grade climática do NASA POWER possui resolução de ~0,5° (~50 km), podendo apresentar divergências pontuais em relação aos registros dos pluviômetros da fazenda.
* **Resolução espacial do NDVI MODIS:** O sensor MODIS possui resolução de 250 metros, podendo captar áreas limítrofes como carreadores, estradas internas e talhões vizinhos.
* **Precificação e custos de produção:** O índice de renda reflete uma pontuação relativa do catálogo de culturas, não incorporando cotações locais vigentes nem custos operacionais da safra atual.

---

> Este relatório é um apoio à decisão: ele organiza dados da NASA e um catálogo de culturas, mas não substitui o seu julgamento nem a avaliação de um agrônomo que conheça o talhão.

### Revisão

1. **Subtítulos padronizados:** Assegurados os quatro subtítulos exatos solicitados ("Por que foi sugerida", "Evidência", "Benefícios", "Riscos e o que validar no campo") na rotação atual e em todas as alternativas.
2. **Reserva do solo e risco de seca (SMAP):** Incluída a menção explícita à reserva radicular de 91,0 mm (SMAP L4, mês 5) na evidência de todas as culturas de safrinha, e adicionado nos riscos de cada rotação o impacto da redução para 67,0 mm no ano mais seco.
3. **Riscos do catálogo inseridos integralmente:**
   - Adicionada a recomendação expressa de confirmação da espécie de nematoides com análise laboratorial na rotação atual e na Alternativa 3.
   - Incluído o texto completo de risco da braquiária na Alternativa 3 (uso em ILP para gado, dessecação antecipada e risco específico de multiplicação de *Pratylenchus brachyurus*).
4. **Diferenças negativas explicitadas:** Reforçadas no texto as perdas em relação ao sistema atual (`versus_current`), como a perda de renda na Alternativa 1 (-0,30), as perdas de solo (-0,08) e renda (-0,05) na Alternativa 2, e as perdas de água (-0,06), pragas (-0,04) e renda (-0,05) na Alternativa 3.
5. **Filtragem de estresse térmico:** Mantido o registro de dias de calor estritamente para culturas com sensibilidade térmica ≥ 0,4 (milho safrinha com 0,5 e soja com 0,4), sem atribuição incorreta para crotalária, gergelim, sorgo ou braquiária.
