### 0. Como entendemos seu pedido

* **Área e Talhão:** Talhão Lucas do Rio Verde (800 ha). As coordenadas foram informadas diretamente (-12,8° de latitude e -56,2° de longitude).
* **Rotação atual:** Soja no verão seguida de milho safrinha e pousio na entressafra.
* **Restrições operacionais:** Produtor não possui pecuária (`has_livestock: false`) e exclui o cultivo de algodão (tanto de 1ª quanto de 2ª safra).
* **Pesos de prioridade informados (escala de 0 a 1):**
  * Solo: **0,9** (alta prioridade, busca aumento de palhada)
  * Pragas: **0,9** (alta prioridade, busca controle de nematoides)
  * Renda: **0,7**
  * Água: **0,5**
  * Nitrogênio: **0,3**
  * Forragem: **0,0**

---

### 1. O que os dados da NASA mostram sobre o talhão

* **NDVI e cobertura do solo:** O **NDVI** (Índice de Vegetação por Diferença Normalizada) é uma medida de 0 a 1 obtida por satélite que indica a densidade e o vigor da vegetação verde sobre o solo (quanto mais perto de 1, mais verde e densa a cobertura vegetal). A série temporal do sensor MODIS (2022 a 2026, com 112 observações) mostra que o talhão passa por baixa cobertura vegetal (NDVI < 0,45) nos meses 2, 6, 7, 8, 9 e 10 (fevereiro e de junho a outubro, variando entre 0,28 e 0,40 nos meses secos). O pico de vegetação verde ocorre em abril (mês 4, com NDVI de 0,89).
* **Balanço hídrico e Evapotranspiração (ET0):** A **evapotranspiração de referência (ET0)** representa a demanda atmosférica de água, ou seja, a quantidade total de água perdida conjuntamente pela evaporação do solo e transpiração das plantas sob condições ideais. A precipitação média anual histórica é de 1.495,0 mm. O balanço hídrico torna-se deficitário a partir de abril (-10,3 mm) e atinge o auge da seca entre maio (-90,5 mm) e setembro (-138,4 mm), acumulando excedente significativo de novembro (+46,3 mm) a março (+105,0 mm).
* **Histórico de chuvas e tendência:** A precipitação média anual recente registrou uma redução de 23,1% quando comparada ao início da série histórica monitorada (2005–2024).
* **Início das chuvas e veranicos:** A data média de início das chuvas passou de 30/09 na primeira metade do histórico para 03/10 na segunda metade, indicando um atraso médio de 2,9 dias. Durante a estação chuvosa, o maior período médio contínuo de dias secos (veranico) foi de 3,6 dias.

---

### 2. Análise da rotação atual e das alternativas

#### Rotação Atual: Soja → Milho safrinha → Pousio

* **Por que foi sugerida:**
  É o manejo padrão adotado na fazenda, focado na liquidez comercial e renda (nota 0,85). Porém, apresenta desempenho fraco nas duas principais prioridades indicadas: solo (0,79) e pragas/nematoides (nota 0,32), deixando o solo descoberto durante a seca.
* **Evidência:**
  * Soja (meses 10, 11, 12, 1): necessidade de 550,0 mm contra 646,0 mm disponíveis (razão 1,17).
  * Milho safrinha (meses 2, 3, 4, 5, 6): necessidade de 450,0 mm contra 585,0 mm disponíveis (razão 1,30).
  * Cobertura viva em 9 dos 12 meses; protege 96% da chuva anual; palha estimada em 9 t/ha.
  * Meses sem cultura viva: 7, 8 e 9 (pousio). Hospedabilidade a nematoides das lesões na entressafra calculada em 0,8 (ótima hospedeira).
  * Viabilidade agronômica calculada em 0,90 e nota total de 0,559.
* **Benefícios:**
  * Duas safras de grãos estabelecidas no mercado com boa geração de caixa relativa.
  * Atendimento hídrico pleno em ambas as safras dentro dos calendários normais.
* **Riscos e o que validar no campo:**
  * Soja: exposta a ~17 dias no ciclo com temperatura máxima ≥ 35 °C (sensibilidade térmica de 0,4). É hospedeira de *Pratylenchus brachyurus* e *Heterodera glycines*.
  * Como nematoides são prioridade, o milho safrinha multiplica *Pratylenchus* na entressafra: o sistema tende a manter ou aumentar a população no talhão. É indispensável confirmar a espécie por meio de análise nematológica de solo e raízes.
  * Milho safrinha: semeadura após o fim de fevereiro eleva muito o risco de déficit hídrico durante o enchimento de grãos.

---

#### Alternativa 1: Milho verão → Crotalária (spectabilis/ochroleuca) → Pousio

* **Por que foi sugerida:**
  Formulada para responder com prioridade máxima ao controle biológico de nematoides (nota 1,0 em pragas) e à melhoria do solo (0,89), alcançando a maior nota ponderada geral (0,673).
* **Evidência:**
  * Milho verão (meses 10, 11, 12, 1, 2): necessidade de 600,0 mm vs. 858,0 mm disponíveis (razão 1,43).
  * Crotalária (meses 2, 3, 4, 5, 6): necessidade de 300,0 mm vs. 585,0 mm disponíveis (razão 1,95).
  * Cobertura viva em 9 dos 12 meses; protege 96% da chuva anual; palha estimada em 14 t/ha. Meses sem cultura viva: 7, 8 e 9.
  * Hospedabilidade a nematoides das lesões na entressafra nula (0,0).
  * Viabilidade agronômica calculada em 0,88.
  * *Versus rotação atual:* melhora em pragas (+0,68), nitrogênio (+0,20), solo (+0,10), água (+0,03) e nota total (+0,114); em contrapartida, acarreta uma **perda expressiva de 0,45 na renda** em relação ao sistema atual.
* **Benefícios:**
  * Reduz ativamente as populações de nematoides das lesões e de galha na entressafra.
  * Eleva a formação de palhada de 9 para 14 t/ha e melhora a ciclagem de nitrogênio.
* **Riscos e o que validar no campo:**
  * Milho verão: exposto a cerca de 17 dias com temperatura máxima ≥ 35 °C (sensibilidade térmica de 0,5). Ocupa a janela preferencial de verão e atrasa o plantio da safrinha, sendo um arranjo mais comum em propriedades com integração pecuária.
  * Crotalária: a cultura só gera receita direta mediante colheita e comercialização de sementes; caso contrário, atua apenas como adubação verde, justificando a severa queda no índice financeiro.

---

#### Alternativa 2: Soja → Gergelim → Pousio

* **Por que foi sugerida:**
  Mantém a rentabilidade da soja no verão enquanto introduz uma cultura de folha larga e família botânica diferente na safrinha para quebra de ciclos biológicos, sustentando boa pontuação de renda (0,80).
* **Evidência:**
  * Soja (meses 10, 11, 12, 1): necessidade de 550,0 mm vs. 646,0 mm disponíveis (razão 1,17).
  * Gergelim (meses 2, 3, 4, 5, 6): necessidade de 300,0 mm vs. 585,0 mm disponíveis (razão 1,95).
  * Cobertura viva em 9 dos 12 meses; protege 96% da chuva anual; palha estimada em 5 t/ha. Meses sem cultura viva: 7, 8 e 9.
  * Hospedabilidade a nematoides das lesões na entressafra estimada em 0,3.
  * Viabilidade agronômica de 0,91 e nota total de 0,596.
  * *Versus rotação atual:* ganho em pragas (+0,17), nitrogênio (+0,15), água (+0,05) e total (+0,037); por outro lado, sofre **perda de 0,08 no solo** e **perda de 0,05 na renda**.
* **Benefícios:**
  * Diversificação de família botânica que auxilia na quebra de patógenos e pragas da safrinha tradicional.
  * Redução sensível na multiplicação de nematoides das lesões na safrinha em comparação ao milho (0,3 contra 0,8).
* **Riscos e o que validar no campo:**
  * Soja: sujeita a ~17 dias de calor crítico (≥ 35 °C; sensibilidade 0,4) e hospedeira de *Pratylenchus brachyurus* e *Heterodera glycines*.
  * Produção de palha deficiente: o gergelim aporta apenas 5 t/ha no total anual (contra 9 t/ha da rotação atual), contrariando a prioridade de cobertura do solo.
  * Comercialização: o gergelim depende de canais concentrados voltados à exportação; validar contratos e compradores regionais antes do plantio.

---

#### Alternativa 3: Soja → Sorgo granífero → Braquiária ruziziensis (consórcio)

* **Por que foi sugerida:**
  Atende integralmente à queixa de solo descoberto na seca e à busca por máxima formação de palhada, obtendo a nota máxima no critério solo (1,0) e mantendo cobertura vegetal o ano inteiro.
* **Evidência:**
  * Soja (meses 10, 11, 12, 1): necessidade de 550,0 mm vs. 646,0 mm disponíveis (razão 1,17).
  * Sorgo granífero (meses 2, 3, 4, 5, 6): necessidade de 380,0 mm vs. 585,0 mm disponíveis (razão 1,54).
  * Braquiária ruziziensis consorciada (meses 2 a 9): necessidade de 300,0 mm vs. 631,0 mm disponíveis (razão 2,10).
  * Cobertura viva presente nos 12 meses do ano; protege 100% da chuva anual; palha estimada em expressivas 16 t/ha (sem meses de solo descoberto).
  * Hospedabilidade a nematoides das lesões na entressafra calculada em 0,9.
  * Viabilidade agronômica de 0,87 e nota total de 0,565.
  * *Versus rotação atual:* avanço expressivo em solo (+0,21) e ligeiro acréscimo no total (+0,006); no entanto, registra **perda de 0,06 em água**, **perda de 0,05 na renda** e **perda de 0,04 em pragas**.
* **Benefícios:**
  * Elimina por completo o pousio e o solo descoberto na estiagem, protegendo o perfil contra a erosão e a perda de umidade.
  * Sorgo serve como excelente alternativa para semeadura tardia quando o milho safrinha já perde a janela ideal de chuvas.
* **Riscos e o que validar no campo:**
  * Embora o controle de nematoides seja prioridade, a *Braquiária ruziziensis* multiplica fortemente *Pratylenchus brachyurus* na entressafra (hospedabilidade 0,9), o que tende a manter ou expandir a infestação no solo: deve ser evitada caso a área já sofra com essa espécie. É essencial confirmar o diagnóstico com análise nematológica.
  * Soja segue exposta a ~17 dias com temperaturas ≥ 35 °C (sensibilidade 0,4) e hospeda *P. brachyurus* e *Heterodera glycines*.
  * Operacional: exige dessecação química rigorosa da braquiária antes do plantio da soja de verão para evitar matocompetição.
  * Como a propriedade não possui pecuária, o valor forrageiro da braquiária não é aproveitado diretamente na fazenda.

---

### 3. Tabela-resumo e Diretrizes Gerais

| Rotação | Nota Total | Viabilidade | Água | Solo | Nitrogênio | Pragas | Renda |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Atual:** Soja → Milho safrinha → pousio | 0,559 | 0,90 | 0,71 | 0,79 | 0,35 | 0,32 | 0,85 |
| **Alt 1:** Milho verão → Crotalária → pousio | 0,673 | 0,88 | 0,74 | 0,89 | 0,55 | 1,00 | 0,40 |
| **Alt 2:** Soja → Gergelim → pousio | 0,596 | 0,91 | 0,76 | 0,71 | 0,50 | 0,49 | 0,80 |
| **Alt 3:** Soja → Sorgo → Braquiária (consórcio) | 0,565 | 0,87 | 0,65 | 1,00 | 0,35 | 0,28 | 0,80 |

#### O que vale para todas as rotações:
* **Regras regionais:** Cumprimento obrigatório do Vazio Sanitário da Soja em Mato Grosso (junho a setembro): a semeadura de soja é permitida exclusivamente na safra de verão, sendo proibida na safrinha.
* **Riscos comuns:** Nenhum risco climático geral adicional foi detectado além dos descritos individualmente.

---

### 4. Lacunas de informação

* **Ausência de análise de solo local:** Não foram fornecidos dados de fertilidade (fósforo, potássio, matéria orgânica), textura do solo ou quantificação laboratorial de espécies de nematoides; assim, as pontuações de solo e sanidade são estimativas genéricas de catálogo.
* **Resolução da malha meteorológica:** A base climática NASA POWER trabalha em grade de ~0,5° (~50 km de resolução); os totais pluviométricos e datas de transição devem ser aferidos com pluviômetros do talhão.
* **Resolução do sensor de vegetação:** As imagens MODIS possuem resolução de 250 m por pixel, podendo misturar a resposta do talhão com carreadores, reservas ou áreas vizinhas.
* **Índices econômicos relativos:** As notas de renda derivam de um escore comparativo estático, sem considerar os custos de insumos, frete ou cotações de mercado vigentes no município.

---

> Este relatório é um apoio à decisão: ele organiza dados da NASA e um catálogo de culturas, mas não substitui o seu julgamento nem a avaliação de um agrônomo que conheça o talhão.

### Revisão
* Removida a frase de introdução ("Aqui está a análise técnica...") e o separador inicial para iniciar diretamente no relatório.
* Removida a menção a estresse térmico para o milho safrinha na Rotação Atual, uma vez que a cultura possui apenas 2,4 dias e o risco não constava na lista de riscos do modelo.
* Incorporados os riscos completos presentes nos dados que haviam sido omitidos ou resumidos: necessidade de confirmação de nematoides via análise laboratorial para milho safrinha e braquiária; menção de que o milho verão é mais comum em áreas com pecuária; menção expressa de que o sorgo é opção para semeadura tardia e que a braquiária multiplica *P. brachyurus* (devendo ser evitada onde a soja já sofre com ele); inclusão das perdas relativas em pragas e água na Alternativa 3 e de solo na Alternativa 2.
* Mantida a advertência mandatória final sem nenhuma alteração.
