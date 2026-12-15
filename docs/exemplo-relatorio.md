### 0. Como entendemos seu pedido

* **Talhão avaliado:** Talhão 800 ha Lucas do Rio Verde (coordenadas informadas diretamente: latitude -12,8, longitude -56,2).
* **Rotação atual:** Soja no verão seguida de Milho safrinha e pousio na entressafra.
* **Restrições operacionais:** Sem pecuária na área (`has_livestock: false`) e exclusão de algodão (tanto de 1ª quanto de 2ª safra por falta de maquinário/estrutura).
* **Seus pesos de prioridade (escala de 0 a 1):**
  * Solo: **0,9** (foco alto em cobertura/palhada no período seco)
  * Pragas: **0,9** (foco alto no controle de nematoides)
  * Renda: **0,7**
  * Água: **0,5**
  * Nitrogênio: **0,3**
  * Forragem: **0,0**

Caso alguma dessas premissas não reflita o seu planejamento real, avise-nos para recalcular.

---

### 1. O que os dados da NASA mostram sobre o talhão

* **Origem da chuva e acumulado anual:** Os dados de precipitação vêm do satélite **GPM IMERG** (grade de ~10 km, mais detalhada e próxima do talhão que a grade de ~50 km do NASA POWER). A média anual registrada pelo GPM IMERG é de **1.917,0 mm**, enquanto a do NASA POWER registra **1.495,0 mm** para a região.
* **Balanço hídrico e sazonalidade:** A evapotranspiração (ET0) — que é a quantidade de água que o solo e as plantas perdem para a atmosfera — varia de 113,4 mm/mês (abril a junho) a 181,9 mm/mês (setembro). Há balanço hídrico positivo de outubro a abril (com pico em fevereiro, acumulando 347,9 mm de chuva para 121,4 mm de ET0). A estação seca ocorre de maio a setembro, com déficit hídrico severo (mínima de chuva em julho, com 1,9 mm). O veranico mais longo observado durante a safra chuvosa teve média de **3,6 dias**.
* **Início das chuvas:** Na série histórica de 20 anos analisada, a data média de início das chuvas passou de **30/09** (na primeira metade) para **03/10** (na segunda metade), mostrando um atraso médio de **2,9 dias**.
* **Cobertura vegetal observada por satélite (NDVI):** O NDVI é um índice de 0 a 1 medido pelo satélite MODIS que avalia o vigor vegetativo e a densidade de folhas verdes cobrindo o chão. No seu talhão (dados de 2022 a 2026), os meses com baixa cobertura viva (NDVI abaixo de 0,45) foram **fevereiro (0,37), junho (0,40), julho (0,29), agosto (0,28), setembro (0,32) e outubro (0,33)**. O pico de verde ocorre no **mês 4 (abril)**, com NDVI de **0,89**.

---

### 2. Comparativo das Rotações

#### Rotação Atual: Soja → Milho safrinha → Pousio

* **Por que foi sugerida:**
  * É o sistema padrão comercial adotado no talhão, com nota elevada em renda (0,85). No entanto, apresenta baixa pontuação no controle de pragas (0,32), pois o milho multiplica nematoides, e nota 0,79 em conservação do solo. Nota total: 0,559 (viabilidade 0,90).
* **Evidência:**
  * Razão hídrica da soja: 1,54 (demanda de 550,0 mm vs. 848,0 mm de chuva efetiva + reserva nos meses 10 a 1).
  * Razão hídrica do milho safrinha: 1,57 (demanda de 450,0 mm vs. 707,0 mm nos meses 2 a 6).
  * Cobertura de solo: 9 de 12 meses com cultura viva, protegendo 96% da chuva anual; palha estimada em 9 t/ha.
  * Meses sem cultura viva: 7, 8 e 9.
  * Hospedabilidade a nematoides-das-lesões na entressafra: **0,8** (em escala de 0 a 1, onde 1 indica ótima hospedeira).
  * NDVI MODIS (2022–2026) indica cobertura baixa nos meses 2, 6, 7, 8, 9 e 10, com pico no mês 4.
* **Benefícios:**
  * Elevado retorno econômico relativo (índice 0,85).
  * Balanço de água seguro dentro da janela recomendada (razão 1,57 no milho).
* **Riscos e o que validar no campo:**
  * Nematoides são prioridade, mas o milho safrinha multiplica *Pratylenchus* na entressafra (hospedabilidade 0,8): o sistema tende a manter ou aumentar a população. É indispensável confirmar a espécie por meio de análise nematológica de solo e raízes.
  * Semeadura do milho safrinha após o fim de fevereiro eleva muito o risco de falta d'água no enchimento de grãos.
  * Ocorrência de estresse térmico no milho safrinha: média de 2,4 dias com temperaturas críticas (sensibilidade da cultura: 0,5).

---

#### Alternativa 1: Soja → Crotalária (spectabilis/ochroleuca) → Pousio

* **Por que foi sugerida:**
  * Foi desenhada para atender prioritariamente ao controle de nematoides (prioridade 0,9) e ao fornecimento de nitrogênio biológico (prioridade 0,3), obtendo a maior nota geral calculada (0,672, viabilidade 0,91).
* **Evidência:**
  * Razão hídrica da soja: 1,54 (848,0 mm disponíveis vs. 550,0 mm necessários).
  * Razão hídrica da crotalária: 2,36 (demanda de 300,0 mm vs. 707,0 mm disponíveis nos meses 2 a 6).
  * Cobertura viva em 9 de 12 meses; proteção de 96% da chuva anual; palha estimada em 9 t/ha.
  * Meses sem cultura viva: 7, 8 e 9.
  * Hospedabilidade a nematoides-das-lesões na entressafra: **0,0** (supressora / não hospedeira).
  * Comparativo direto com a rotação atual (`versus_current`): ganho em nitrogênio (+0,65), ganho em pragas (+0,43), leve ganho em água (+0,05), solo inalterado (0,0) e **perda em renda de 0,30 abaixo da rotação atual**. Saldo total: +0,113.
* **Benefícios:**
  * Quebra na reprodução de nematoides (índice de pragas sobe de 0,32 para 0,75).
  * Fixação biológica máxima de nitrogênio (nota 1,0 contra 0,35 do milho).
  * Ampla margem de segurança hídrica na safrinha (razão 2,36).
* **Riscos e o que validar no campo:**
  * Reduz as populações de nematoides de galha e das lesões, mas a renda da safrinha depende exclusivamente da venda de sementes (índice cai de 0,85 para 0,55, configurando perda de 0,30 em relação ao milho). Validar demanda e viabilidade de comercialização de sementes antes do plantio em escala.

---

#### Alternativa 2: Soja → Gergelim → Pousio

* **Por que foi sugerida:**
  * Busca conciliar a rotação com uma cultura de outra família botânica para manejo fitossanitário e manutenção de receita comercial na segunda safra. Nota geral: 0,596 (viabilidade 0,91).
* **Evidência:**
  * Razão hídrica da soja: 1,54.
  * Razão hídrica do gergelim: 2,36 (demanda de 300,0 mm vs. 707,0 mm nos meses 2 a 6).
  * Cobertura viva em 9 de 12 meses; protege 96% da chuva; palha estimada em **5 t/ha**.
  * Meses descobertos: 7, 8 e 9.
  * Hospedabilidade a nematoides-das-lesões na entressafra: **0,3**.
  * Comparativo direto com a rotação atual (`versus_current`): ganho em pragas (+0,17), nitrogênio (+0,15) e água (+0,05), acompanhado de **perda em solo de 0,08 abaixo da rotação atual** e **perda em renda de 0,05 abaixo da rotação atual**. Saldo total: +0,037.
* **Benefícios:**
  * Quebra ciclos de pragas por ser de família botânica distinta das gramíneas e leguminosas tradicionais, além de hospedar menos nematoides que o milho (0,3 vs. 0,8).
  * Baixa exigência hídrica (300,0 mm), tolerando o encerramento das chuvas em abril e maio.
* **Riscos e o que validar no campo:**
  * Mercado de exportação é concentrado; validar previamente canais de escoamento e contratos comerciais.
  * Menor formação de palhada (5 t/ha contra 9 t/ha do milho), resultando em perda de cobertura (-0,08 frente à atual), o que contraria o objetivo de ampliar a palha na seca.

---

#### Alternativa 3: Soja → Sorgo granífero → Braquiária ruziziensis (consórcio)

* **Por que foi sugerida:**
  * Desenhada especificamente para atingir a nota máxima em conservação e cobertura do solo (nota 1,0, prioridade 0,9), eliminando completamente o pousio e o período descoberto no talhão. Nota geral: 0,565 (viabilidade 0,87).
* **Evidência:**
  * Razão hídrica: Soja 1,54; Sorgo granífero 1,86 (demanda de 380,0 mm vs. 707,0 mm); Braquiária 2,55 (demanda de 300,0 mm vs. 766,0 mm nos meses 2 a 9).
  * Cobertura viva em **12 de 12 meses** (nenhum mês de solo descoberto); proteção de 100% da chuva anual; palha estimada em **16 t/ha**.
  * Hospedabilidade a nematoides-das-lesões na entressafra: **0,9**.
  * Comparativo direto com a rotação atual (`versus_current`): ganho expressivo em solo (+0,21). Por outro lado, apresenta **perda em água de 0,06 abaixo da rotação atual**, **perda em pragas de 0,04 abaixo da rotação atual** e **perda em renda de 0,05 abaixo da rotação atual**. Saldo total: +0,006.
* **Benefícios:**
  * Eliminação completa de meses de solo exposto e aporte maciço de biomassa (16 t/ha de palha).
  * Opção de cultivo para semeadura tardia via sorgo, caso o plantio atrase e comprometa a janela ideal do milho.
* **Riscos e o que validar no campo:**
  * Nematoides são prioridade, mas a *Brachiaria ruziziensis* multiplica *Pratylenchus* na entressafra (hospedabilidade 0,9): o sistema tende a manter ou aumentar a população. É essencial evitar esse consórcio onde a soja já sofre com *Pratylenchus brachyurus* e confirmar a espécie presente via análise nematológica.
  * A braquiária mantém o solo coberto na seca (e pode alimentar gado em sistemas integrados, embora a fazenda não tenha pecuária), mas exige dessecação rigorosa e antecipada antes da semeadura da soja no verão para evitar matocompetição.

---

### 3. Tabela-resumo

| Rotação | Nota Total | Água | Solo | Nitrogênio | Pragas | Renda | Viabilidade |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Atual: Soja / Milho safrinha / Pousio** | 0,559 | 0,71 | 0,79 | 0,35 | 0,32 | 0,85 | 0,90 |
| **Alt. 1: Soja / Crotalária / Pousio** | **0,672** | 0,76 | 0,79 | 1,00 | 0,75 | 0,55 | 0,91 |
| **Alt. 2: Soja / Gergelim / Pousio** | 0,596 | 0,76 | 0,71 | 0,50 | 0,49 | 0,80 | 0,91 |
| **Alt. 3: Soja / Sorgo + Braquiária** | 0,565 | 0,65 | 1,00 | 0,35 | 0,28 | 0,80 | 0,87 |

#### O que vale para todas as rotações:
* **Regra regional obrigatória:** Vazio sanitário da soja em Mato Grosso (junho a setembro): a soja deve ser cultivada exclusivamente no verão, nunca na safrinha.
* **Riscos comuns:**
  * A soja enfrenta cerca de 17 dias no ciclo com temperaturas máximas iguais ou superiores a 35 °C (16,6 dias de estresse térmico calculados, sensibilidade 0,4).
  * A soja é hospedeira de *Pratylenchus brachyurus* e *Heterodera glycines*, requerendo acompanhamento contínuo da pressão nematológica no talhão.

---

### 4. Lacunas de informação

* **Análise de solo e laudo nematológico:** Não constam dados químicos e físicos locais (textura, matéria orgânica, P e K) nem identificação laboratorial das espécies de nematoides do talhão. As notas de solo e pragas refletem valores médios do catálogo.
* **Resolução da malha climática:** Os dados do NASA POWER cobrem uma grade de ~0,5° (~50 km). Embora o GPM IMERG detalhe a chuva a ~10 km, precipitações pontuais podem variar; recomenda-se cruzar os números com os pluviômetros do talhão.
* **Resolução espacial do NDVI:** As medições do sensor MODIS (grade de 250 m) abrangem áreas mistas que podem incluir carreadores, estradas e talhões vizinhos.
* **Indicadores econômicos:** O índice de renda baseia-se em parâmetros referenciais do catálogo de culturas, não refletindo cotações de mercado em tempo real nem custos de produção específicos da safra atual.

---

> Este relatório é um apoio à decisão: ele organiza dados da NASA e um catálogo de culturas, mas não substitui o seu julgamento nem a avaliação de um agrônomo que conheça o talhão.

### Revisão
- **Riscos comuns e regras regionais:** Removida a menção duplicada aos dias de estresse térmico da soja de dentro da rotação atual, mantendo-a consolidada apenas na seção de riscos comuns aplicáveis a todas as alternativas.
- **Filtro de estresse térmico:** Retirada a discussão de estresse térmico para crotalária, gergelim, sorgo e braquiária, pois todas possuem sensibilidade ao calor inferior a 0,4 (sensibilidades 0,2 e 0,1), respeitando a regra de citar estresse térmico apenas para culturas com sensibilidade $\ge$ 0,4.
- **Riscos e validações completas:** Inseridas na íntegra as recomendações do catálogo para a Alternativa 3 (sorgo como alternativa para janela tardia, necessidade de dessecação prévia da braquiária e o alerta explícito para evitar braquiária onde houver *Pratylenchus brachyurus*).
- **Consistência de dados e terminologia:** Mantida a apresentação das diferenças negativas (`versus_current`) como perda em relação à rotação atual e assegurada a fidelidade estrita a todos os valores do modelo.
