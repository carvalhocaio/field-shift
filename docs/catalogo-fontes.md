# Catálogo de culturas: fontes de cada valor

Gerado por `make catalogo-fontes` a partir de `src/swath/domain/crops.yaml`. Não edite à mão.

143 de 143 valores têm fonte publicada. Os demais são **estimativas do projeto**: plausíveis para o Cerrado, mas sem revisão de agrônomo. A fonte confirma a direção e a ordem de grandeza; o número de 0 a 1 é uma escala do projeto, não um dado do artigo.

## Cobertura

`F` = valor com fonte, `F*` = a fonte diverge e a nota explica por que o valor foi mantido, `est.` = estimativa do projeto.

| Valor | soja | milho_verao | algodao_1a | milho_safrinha | algodao_2a | sorgo | milheto | crotalaria | feijao_caupi | gergelim | girassol | nabo_forrageiro | braquiaria |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Água no ciclo (mm) | 550 F | 600 F | 700 F | 450 F | 600 F | 450 F | 250 F | 230 F | 280 F | 500 F | 400 F | 340 F | 300 F |
| N deixado | 0,3 F | 0 F | 0 F | 0 F | 0 F | 0 F | 0 F | 0,5 F | 0,4 F | 0 F | 0 F | 0,1 F | 0 F |
| N exigido | 0 F | 0,7 F | 0,7 F | 0,6 F | 0,7 F | 0,4 F | 0,5 F | 0 F | 0 F | 0,3 F | 0,5 F | 0,2 F | 0,2 F |
| Palha (t/ha) | 5 F* | 8 F | 3 F | 6 F | 3 F | 3 F | 6 F | 2 F | 1,4 F | 2 F | 3 F | 2 F | 7 F* |
| Sensível a calor | 0,4 F | 0,5 F | 0,3 F | 0,5 F | 0,3 F | 0,2 F | 0,1 F | 0,2 F | 0,4 F | 0,2 F | 0,3 F | 0,6 F | 0,1 F |
| Sensível a geada | 0,8 F | 0,8 F | 0,9 F | 0,8 F | 0,9 F | 0,7 F | 0,6 F | 0,7 F | 0,8 F | 0,8 F | 0,6 F | 0,2 F | 0,5 F |
| Tolera seca | 0,3 F | 0,4 F | 0,5 F | 0,4 F | 0,5 F | 0,8 F | 0,9 F | 0,7 F* | 0,7 F | 0,8 F | 0,6 F | 0,7 F | 0,9 F |
| Forragem | 0 F | 0,5 F | 0 F | 0,5 F | 0 F | 0,5 F | 0,6 F | 0 F | 0,2 F | 0 F | 0,2 F | 0,3 F | 1 F |
| Pratylenchus | 1 F | 0,8 F | 0,7 F | 0,8 F | 0,7 F | 0,6 F | 0,5 F | 0 F | 0,6 F | 0,2 F | 0,5 F | 0,3 F* | 0,9 F* |
| Cisto (Heterodera) | 1 F | 0 F | 0 F | 0 F | 0 F | 0 F | 0 F | 0 F* | 0,8 F | 0 F | 0 F | 0,1 F | 0 F |
| Galhas (Meloidogyne) | 0,8 F | 0,6 F | 0,8 F | 0,6 F | 0,8 F | 0,5 F | 0,3 F | 0 F | 0,9 F | 0,1 F | 0,7 F | 0,2 F* | 0,1 F |

## O que cada fonte sustenta

### Soja (`soja`)

- Água no ciclo (mm) = 550: ET da soja entre 300 e 800 mm conforme clima, solo e cultivar. [fao66_2012, p. 40 do PDF]
- N deixado = 0,3: Milho em sucessão ou rotação com soja: reduzir 20 kg de N/ha na adubação. Um crédito modesto, por isso 0,3. [coelho_circ78_2006, p. 5 do PDF]
- N exigido = 0: Adubo nitrogenado na semeadura ou em cobertura não aumenta a produtividade e reduz a fixação biológica; no máximo 20 kg/ha de N quando a fórmula com N for mais barata. [embrapa_soja_sp16_2014, p. 144 do PDF]
- Palha (t/ha) = 5: Palhada de soja com 5,4 t/ha de matéria seca após a colheita (Marques et al., 2002). Antes 3; ajustado à fonte. [coelho_circ111_2008, p. 2 do PDF]
- Palha (t/ha) = 5 **(diverge)**: A palha da soja é pouca e se decompõe rápido (baixa relação C/N). Mantido 5: a Embrapa Milho e Sorgo mediu 5,4 t/ha logo após a colheita; a palha some depressa, mas existe. [ferreira_bol111_2022, p. 9 do PDF]
- Sensível a calor = 0,4: Ótimo entre 20 e 30 °C; a 35 °C há aborto de flores e de vagens recém-formadas. [fao66_2012, p. 41 do PDF]
- Sensível a calor = 0,4: Acima de 40 °C o crescimento cai, a floração sofre distúrbios e a planta retém menos vagens, pior com déficit hídrico. [embrapa_soja_sp16_2014, p. 13 do PDF]
- Sensível a geada = 0,8: Muito sensível à geada na emergência e no enchimento de grãos. [fao66_2012, p. 40 do PDF]
- Tolera seca = 0,3: O crescimento vegetativo é muito sensível à falta d'água, e o déficit do início da formação de vagens ao enchimento de grãos é o que mais reduz a produção. [fao66_2012, p. 40 do PDF]
- Forragem = 0: A conservação da soja via ensilagem é pouco difundida no meio rural: a planta apresenta substâncias tampões, baixa concentração de açúcares solúveis e alta proteína, dificultando a fermentação (p. 1-2). No catálogo, a soja entra como cultura de grão. [fontaneli_sbz_2006, p. 1 do PDF]
- Pratylenchus = 1: Cultivo sucessivo de soja suscetível explica a alta frequência do nematoide no Cerrado. [asmus_2016, p. 9 do PDF]
- Cisto (Heterodera) = 1: O NCS parasita as raízes da soja; controle por rotação com não hospedeiras e cultivar resistente. [embrapa_ct202_2024, p. 2 do PDF]
- Galhas (Meloidogyne) = 0,8: Plantas hospedeiras aumentam os nematoides de galhas e os danos à soja seguinte; a Embrapa cita poucas cultivares com resistência (moderada a M. javanica em BRS 284, 511 e 539; BRS 7980 a M. incognita e M. javanica). O valor alto supõe cultivar sem resistência, escolha do projeto. [embrapa_ct202_2024, p. 6 do PDF]

### Milho verão (`milho_verao`)

- Água no ciclo (mm) = 600: ET sazonal do milho bem irrigado de menos de 500 a mais de 800 mm; típico 650 mm (clima temperado). [fao66_2012, p. 29 do PDF]
- N deixado = 0: As poáceas, família do milho, costumam ter palha com alta relação C/N e podem causar falta de N ao imobilizá-lo na decomposição. A fonte trata das poáceas em geral, não do milho em particular. [ferreira_bol111_2022, p. 18 do PDF]
- N exigido = 0,7: Extrai 167 a 217 kg de N/ha para 8 a 10 t/ha de grãos, a maior demanda de N entre as culturas do catálogo. [coelho_circ111_2008, p. 2 do PDF]
- N exigido = 0,7: Absorveu 185 kg/ha de N para 9,2 t/ha de grãos: 138 kg exportados nos grãos e 47 kg na palhada. [coelho_circ78_2006, p. 2 do PDF]
- Palha (t/ha) = 8: Palhada de milho com 7,65 t/ha de matéria seca após a colheita dos grãos. [coelho_circ111_2008, p. 2 do PDF]
- Sensível a calor = 0,5: No pendoamento e na polinização, estresse hídrico e temperaturas acima de 35 °C podem reduzir drasticamente a produção. [embrapa_milho_ecofisiologia_2015, p. 14 do PDF]
- Sensível a calor = 0,5: Acima de 33 °C na polinização, a germinação do grão de pólen cai sensivelmente. [sans_clima_solo_2007, p. 2 do PDF]
- Sensível a geada = 0,8: Cultura C4 de estação quente, sensível ao frio (temperatura base de 8 °C). [fao66_2012, p. 31 do PDF]
- Tolera seca = 0,4: Sensível à falta d'água em relação a outras culturas: ajusta-se pior que algodão e sorgo e não recupera a polinização perdida. [fao66_2012, p. 30 do PDF]
- Forragem = 0,5: Na integração lavoura-pecuária, o milho alimenta o gado com grãos ou forragem verde ou conservada (rolão, silagem). [alvarenga_circ80_2006, p. 1 do PDF]
- Pratylenchus = 0,8: Milho está na lista de hospedeiras de P. brachyurus. [embrapa_ct202_2024, p. 7 do PDF]
- Pratylenchus = 0,8: Milho BRS-2020 com 2372 espécimes/10 g de raízes, bem acima das forrageiras. [fernandes_2015, p. 1 do PDF]
- Cisto (Heterodera) = 0: Amendoim, arroz, algodão, sorgo, mamona, milho, milheto e girassol no verão, por uma safra, reduzem a população do NCS. [embrapa_ct202_2024, p. 2 do PDF]
- Galhas (Meloidogyne) = 0,6: Indica milho resistente na rotação contra M. javanica e M. incognita: a hospedabilidade depende do híbrido. [embrapa_ct202_2024, p. 6 do PDF]

### Algodão 1ª safra (`algodao_1a`)

- Água no ciclo (mm) = 700: Necessidade de água do algodão de 700 a 1.200 mm conforme ciclo, clima e cultivar. [fao66_2012, p. 69 do PDF]
- N deixado = 0: Em Nova Mutum (MT), 13 cultivares exportaram 22,2 kg de N por tonelada de algodão em caroço (caroço + fibra): cultura não leguminosa que exporta N e não deixa crédito líquido. [borin_cba_2017, p. 1 do PDF]
- N exigido = 0,7: Nos ensaios da Embrapa Algodão em Goiás, o algodão recebeu 110 kg/ha de N por safra, mais que a extração do milho safrinha. [ferreira_bol111_2022, p. 13 do PDF]
- Palha (t/ha) = 3: Os restos do algodoeiro deixam pouca matéria seca, quase só caule, e não protegem bem o solo. [ferreira_ct377_2016, p. 1 do PDF]
- Sensível a calor = 0,3: Gosta de calor: a floração só é cortada com dias acima de 40 °C e noites acima de 27 °C (ou com frio, abaixo de 20 °C de dia). [fao66_2012, p. 71 do PDF]
- Sensível a geada = 0,9: Exige um longo período sem geada e temperaturas quentes. [fao66_2012, p. 66 do PDF]
- Tolera seca = 0,5: Ajusta-se osmoticamente à falta d'água melhor que o milho. [fao66_2012, p. 30 do PDF]
- Forragem = 0: A destruição dos restos culturais é obrigatória por lei na maioria dos estados produtores, com pelo menos 70 dias sem plantas no campo para conter o bicudo-do-algodoeiro, inviabilizando pastejo na área. [sofiatti_bpd96_2015, p. 7 do PDF]
- Pratylenchus = 0,7: Algodão está na lista de hospedeiras de P. brachyurus. [embrapa_ct202_2024, p. 7 do PDF]
- Pratylenchus = 0,7: Milho e algodoeiro são tidos como boas hospedeiras do nematoide. [asmus_2016, p. 9 do PDF]
- Cisto (Heterodera) = 0: Amendoim, arroz, algodão, sorgo, mamona, milho, milheto e girassol no verão, por uma safra, reduzem a população do NCS. [embrapa_ct202_2024, p. 2 do PDF]
- Galhas (Meloidogyne) = 0,8: Indica algodão na rotação contra M. javanica, mas não contra M. incognita, que ele hospeda. O laudo não separa as espécies de galha, então vale o caso de M. incognita. [embrapa_ct202_2024, p. 6 do PDF]

### Milho safrinha (`milho_safrinha`)

- Água no ciclo (mm) = 450: ET sazonal do milho de menos de 500 a mais de 800 mm; a safrinha fica na ponta de baixo por ciclo mais curto. [fao66_2012, p. 29 do PDF]
- N deixado = 0: As poáceas, família do milho, costumam ter palha com alta relação C/N e podem causar falta de N ao imobilizá-lo na decomposição. A fonte trata das poáceas em geral, não do milho em particular. [ferreira_bol111_2022, p. 18 do PDF]
- N exigido = 0,6: Extrai 77 a 100 kg de N/ha para 4 a 6 t/ha de grãos, a faixa da safrinha, contra 167 a 217 kg para 8 a 10 t/ha. [coelho_circ111_2008, p. 2 do PDF]
- Palha (t/ha) = 6: Exemplo de cálculo com 7,0 t/ha de palhada para 7,1 t/ha de grãos: a palha acompanha a produtividade, menor na safrinha. [coelho_circ78_2006, p. 5 do PDF]
- Sensível a calor = 0,5: No pendoamento e na polinização, estresse hídrico e temperaturas acima de 35 °C podem reduzir drasticamente a produção. [embrapa_milho_ecofisiologia_2015, p. 14 do PDF]
- Sensível a calor = 0,5: Acima de 33 °C na polinização, a germinação do grão de pólen cai sensivelmente. [sans_clima_solo_2007, p. 2 do PDF]
- Sensível a geada = 0,8: Cultura C4 de estação quente, sensível ao frio (temperatura base de 8 °C). [fao66_2012, p. 31 do PDF]
- Tolera seca = 0,4: Sensível à falta d'água em relação a outras culturas: ajusta-se pior que algodão e sorgo e não recupera a polinização perdida. [fao66_2012, p. 30 do PDF]
- Forragem = 0,5: Na integração lavoura-pecuária, o milho alimenta o gado com grãos ou forragem verde ou conservada (rolão, silagem). [alvarenga_circ80_2006, p. 1 do PDF]
- Pratylenchus = 0,8: Milho safrinha não foi eficiente para o manejo do nematoide (sucessão soja e milho como padrão). [asmus_2016, p. 7 do PDF]
- Pratylenchus = 0,8: Milho está na lista de hospedeiras de P. brachyurus. [embrapa_ct202_2024, p. 7 do PDF]
- Cisto (Heterodera) = 0: Amendoim, arroz, algodão, sorgo, mamona, milho, milheto e girassol no verão, por uma safra, reduzem a população do NCS. [embrapa_ct202_2024, p. 2 do PDF]
- Galhas (Meloidogyne) = 0,6: Indica milho resistente na rotação contra M. javanica e M. incognita: a hospedabilidade depende do híbrido. [embrapa_ct202_2024, p. 6 do PDF]

### Algodão 2ª safra (`algodao_2a`)

- Água no ciclo (mm) = 600: Uso de água medido de 410 a 780 mm por safra, conforme irrigação e déficit. [fao66_2012, p. 69 do PDF]
- N deixado = 0: Em Nova Mutum (MT), 13 cultivares exportaram 22,2 kg de N por tonelada de algodão em caroço (caroço + fibra): cultura não leguminosa que exporta N e não deixa crédito líquido. [borin_cba_2017, p. 1 do PDF]
- N exigido = 0,7: Nos ensaios da Embrapa Algodão em Goiás, o algodão recebeu 110 kg/ha de N por safra, mais que a extração do milho safrinha. [ferreira_bol111_2022, p. 13 do PDF]
- Palha (t/ha) = 3: Os restos do algodoeiro deixam pouca matéria seca, quase só caule, e não protegem bem o solo. [ferreira_ct377_2016, p. 1 do PDF]
- Sensível a calor = 0,3: Gosta de calor: a floração só é cortada com dias acima de 40 °C e noites acima de 27 °C (ou com frio, abaixo de 20 °C de dia). [fao66_2012, p. 71 do PDF]
- Sensível a geada = 0,9: Exige um longo período sem geada e temperaturas quentes. [fao66_2012, p. 66 do PDF]
- Tolera seca = 0,5: Ajusta-se osmoticamente à falta d'água melhor que o milho. [fao66_2012, p. 30 do PDF]
- Forragem = 0: A destruição dos restos culturais é obrigatória por lei na maioria dos estados produtores, com pelo menos 70 dias sem plantas no campo para conter o bicudo-do-algodoeiro, inviabilizando pastejo na área. [sofiatti_bpd96_2015, p. 7 do PDF]
- Pratylenchus = 0,7: Algodão está na lista de hospedeiras de P. brachyurus. [embrapa_ct202_2024, p. 7 do PDF]
- Pratylenchus = 0,7: Milho e algodoeiro são tidos como boas hospedeiras do nematoide. [asmus_2016, p. 9 do PDF]
- Cisto (Heterodera) = 0: Amendoim, arroz, algodão, sorgo, mamona, milho, milheto e girassol no verão, por uma safra, reduzem a população do NCS. [embrapa_ct202_2024, p. 2 do PDF]
- Galhas (Meloidogyne) = 0,8: Indica algodão na rotação contra M. javanica, mas não contra M. incognita, que ele hospeda. O laudo não separa as espécies de galha, então vale o caso de M. incognita. [embrapa_ct202_2024, p. 6 do PDF]

### Sorgo granífero (`sorgo`)

- Água no ciclo (mm) = 450: Consumo (ET) do sorgo de 110 a 130 dias entre 450 e 750 mm, conforme a demanda evaporativa. [fao66_2012, p. 60 do PDF]
- N deixado = 0: Gramíneas como braquiária, milheto e sorgo têm palha com alta relação C/N e podem causar falta de N ao imobilizá-lo durante a decomposição. [ferreira_bol111_2022, p. 18 do PDF]
- N exigido = 0,4: 8 t/ha de grãos retiram 120 kg de N, perto do milho por tonelada; o valor menor reflete a produtividade mais baixa do sorgo na safrinha. [fao66_2012, p. 61 do PDF]
- Palha (t/ha) = 3: Sorgo BR 304 na entressafra do milho no DF: 2,8 t/ha. Antes 5; ajustado à fonte, a única medida para o sorgo nessa janela. [carvalho_ct181_2018, p. 3 do PDF]
- Sensível a calor = 0,2: A expansão foliar acompanha a temperatura até cerca de 34 °C; o pólen só fica inviável acima de 40 °C. [fao66_2012, p. 61 do PDF]
- Sensível a geada = 0,7: A polinização pode falhar com noites abaixo de 12 a 15 °C na floração. [fao66_2012, p. 61 do PDF]
- Tolera seca = 0,8: Considerado resistente à seca, principalmente em comparação ao milho; o perfilhamento compensa estresses curtos. [fao66_2012, p. 60 do PDF]
- Forragem = 0,5: Em consórcio com capim, os restos do sorgo são aproveitados nos pastejos depois da colheita. [embrapa_sorgo_ilpf_2015, p. 2 do PDF]
- Forragem = 0,5: O sorgo mantém a raiz viva depois da colheita e rebrota, com mais massa verde que o milho. [embrapa_sorgo_ilpf_2015, p. 3 do PDF]
- Pratylenchus = 0,6: Alguns híbridos de sorgo têm fator de reprodução abaixo de 1: valor intermediário. [embrapa_ct202_2024, p. 7 do PDF]
- Cisto (Heterodera) = 0: Amendoim, arroz, algodão, sorgo, mamona, milho, milheto e girassol no verão, por uma safra, reduzem a população do NCS. [embrapa_ct202_2024, p. 2 do PDF]
- Galhas (Meloidogyne) = 0,5: Indica sorgo resistente na rotação contra M. javanica e M. incognita: a hospedabilidade depende do híbrido. [embrapa_ct202_2024, p. 6 do PDF]

### Milheto (cobertura) (`milheto`)

- Água no ciclo (mm) = 250: Adaptado ao Cerrado por tolerar déficit hídrico prolongado e chuva abaixo de 400 mm. [embrapa_circ29_milheto, p. 1 do PDF]
- N deixado = 0: Gramíneas como braquiária, milheto e sorgo têm palha com alta relação C/N e podem causar falta de N ao imobilizá-lo durante a decomposição. [ferreira_bol111_2022, p. 18 do PDF]
- N deixado = 0: O milheto exige mais N e compete pelo nitrogênio com o milho seguinte, em vez de deixá-lo. [carvalho_ct181_2018, p. 6 do PDF]
- N exigido = 0,5: O milheto exige mais N e compete pelo nitrogênio com o milho seguinte. Antes 0,2; ajustado à fonte. [carvalho_ct181_2018, p. 6 do PDF]
- Palha (t/ha) = 6: Após a soja: 8,5 t/ha no florescimento semeado em 25/3 (Santo Antônio de Goiás) e 3,6 t/ha semeado em 10/4 (Rio Verde). [pacheco_2011, p. 5 do PDF]
- Palha (t/ha) = 6: Palhada de milheto com 7,1 t/ha de matéria seca. [coelho_circ111_2008, p. 2 do PDF]
- Palha (t/ha) = 6: Milheto BR05 na entressafra do milho no DF: 4,1 t/ha, a maior entre as coberturas do ensaio (média de Carvalho et al., 2015). [carvalho_ct181_2018, p. 3 do PDF]
- Sensível a calor = 0,1: Temperatura ótima de 31 a 34 °C. [embrapa_milheto_clima, p. 2 do PDF]
- Sensível a geada = 0,6: Frio de 15 °C ou menos na formação da panícula reduz a fertilidade das espiguetas e o rendimento; nas outras fases tem pouco efeito. Não trata de geada: o valor de geada é inferência a partir disso. [embrapa_milheto_ecofisiologia, p. 7 do PDF]
- Tolera seca = 0,9: Tolera déficit hídrico prolongado e menos de 400 mm de chuva. [embrapa_circ29_milheto, p. 1 do PDF]
- Tolera seca = 0,9: Gramínea C4 de regiões semidesérticas; escapa da seca florescendo cedo. [embrapa_milheto_ecofisiologia, p. 2 do PDF]
- Forragem = 0,6: Usado como forrageira em pastejo, corte, silagem e feno; até 70 t/ha de massa verde. [embrapa_circ29_milheto, p. 2 do PDF]
- Pratylenchus = 0,5: No bioensaio, milheto ADR 300 ficou em nível intermediário, abaixo das braquiárias e acima das crotalárias. [debiasi_2013, p. 2 do PDF]
- Pratylenchus = 0,5: Milheto ADR 300 usado como testemunha resistente frente às forrageiras. [fernandes_2015, p. 1 do PDF]
- Pratylenchus = 0,5: Milheto no outono não foi eficiente contra o nematoide; na primavera, sim. [asmus_2016, p. 7 do PDF]
- Cisto (Heterodera) = 0: Amendoim, arroz, algodão, sorgo, mamona, milho, milheto e girassol no verão, por uma safra, reduzem a população do NCS. [embrapa_ct202_2024, p. 2 do PDF]
- Galhas (Meloidogyne) = 0,3: Indica milheto resistente na rotação contra M. javanica e M. incognita. [embrapa_ct202_2024, p. 6 do PDF]

### Crotalária (spectabilis/ochroleuca) (`crotalaria`)

- Água no ciclo (mm) = 230: Lisímetros de pesagem em Mossoró (RN), semeadura em 22 de junho de 2012 (p. 3), irrigada e sem chuva: 228,55 mm da semeadura ao florescimento pleno, em 56 dias, na menor salinidade. A fonte é de C. juncea, não de spectabilis nem de ochroleuca, e do semiárido. Antes 300; ajustado à fonte. [sampaio_irriga_2016, p. 1 do PDF]
- N deixado = 0,5: O milho depois da crotalária juncea ainda precisa de N em cobertura; só o feijão-bravo-do-ceará dispensa. Antes 0,8; ajustado à fonte: deixa N, mas não o bastante para dispensar a adubação. [carvalho_ct181_2018, p. 6 do PDF]
- N exigido = 0: A C. spectabilis na entrelinha do café orgânico, na estação da PESAGRO-RIO em Avelar (RJ), colocou cerca de 40 kg/ha de N no sistema por fixação biológica: leguminosa que não precisa de adubo nitrogenado. [ricci_doc208_2006, p. 7 do PDF]
- Palha (t/ha) = 2: Crotalária juncea na entressafra do milho no DF: 2,3 t/ha, com reciclagem lenta (238 dias). Antes 6; ajustado à fonte, a única medida para a crotalária nessa janela. [carvalho_ct181_2018, p. 3 do PDF]
- Sensível a calor = 0,2: Baixar a temperatura de 32/26 °C (dia/noite) reduziu altura, área foliar e emissão de folhas da C. spectabilis. [patterson_1982, p. 1 do PDF]
- Sensível a geada = 0,7: A matéria seca caiu abaixo de 29/23 °C. O artigo não trata de geada: mostra uma planta de clima quente, e o valor de geada é inferência a partir disso. [patterson_1982, p. 1 do PDF]
- Tolera seca = 0,7: Em consórcio com o milho safrinha em Dourados, a C. spectabilis teve a produção mais estável, independente da condição climática. [garcia_bp84_2019, p. 8 do PDF]
- Tolera seca = 0,7 **(diverge)**: A C. ochroleuca, com deficiência hídrica, tem morte acentuada de plântulas. Mantido 0,7 porque a spectabilis, a mais usada contra nematoides, segurou a produção na estiagem. [garcia_bp84_2019, p. 19 do PDF]
- Forragem = 0: Surtos em Diamantino e Campo Verde (MT): bovinos que comeram ração contaminada com sementes de C. spectabilis tiveram lesão grave no fígado. É tóxica ao gado, não forragem. [cavasani_pvb_2024, p. 1 do PDF]
- Pratylenchus = 0: C. spectabilis, C. ochroleuca e C. juncea tiveram as menores populações na soja seguinte. [debiasi_2013, p. 2 do PDF]
- Pratylenchus = 0: C. spectabilis como testemunha resistente: 17,5 espécimes/10 g de raízes. [fernandes_2015, p. 1 do PDF]
- Pratylenchus = 0: A rotação da soja com crotalária deu a maior redução do nematoide. [asmus_2016, p. 7 do PDF]
- Cisto (Heterodera) = 0: Em casa de vegetação, a C. spectabilis deixou o nematoide de cisto (raça 3) penetrar, mas não completar o ciclo. [schidlowski_uel_2016, p. 7 do PDF]
- Cisto (Heterodera) = 0 **(diverge)**: A C. ochroleuca formou fêmeas com ovos, índice de fêmeas de 31,2% do da soja Lee: é hospedeira. Mantido 0 porque o catálogo segue a spectabilis; com cisto no talhão, evitar a ochroleuca. [schidlowski_uel_2016, p. 49 do PDF]
- Galhas (Meloidogyne) = 0: Crotalaria spectabilis contribui para reduzir M. javanica e M. incognita. [embrapa_ct202_2024, p. 6 do PDF]

### Feijão-caupi (`feijao_caupi`)

- Água no ciclo (mm) = 280: Consumo de 250 a 400 mm por ciclo, conforme cultivar, solo e clima. [embrapa_caupi_irrigacao, p. 2 do PDF]
- N deixado = 0,4: Usado como adubo verde, produz muita biomassa e aporta até 90 kg/ha de N. No catálogo o caupi é colhido para grão, que leva parte desse N; por isso fica abaixo da crotalária, escolha do projeto. [embrapa_caupi_500p_cap7, p. 12 do PDF]
- N exigido = 0: Com as bactérias adequadas fixa de 50 a 80 kg/ha de N e dispensa a adubação nitrogenada. [santos_manejo_n_ro, p. 5 do PDF]
- N exigido = 0: No plantio direto no Amazonas, a inoculação sem N rendeu o mesmo que a ureia na semeadura e em cobertura. [muniz_ct87_2022, p. 6 do PDF]
- Palha (t/ha) = 1,4: Cortado depois da colheita dos grãos, o caupi dá cerca de 9.000 kg/ha de massa verde, com cerca de 1.400 kg/ha de matéria seca. A fonte trata do uso como forragem, não de palha medida no campo. Antes 2; ajustado à fonte. [embrapa_caupi_500p_cap19, p. 5 do PDF]
- Sensível a calor = 0,4: Florescimento acima de 35 °C aborta flores e reduz significativamente a produtividade, o mesmo limite da soja. Antes 0,3; ajustado à fonte. [cardoso_caupi_clima_2017, p. 3 do PDF]
- Sensível a geada = 0,8: Desenvolve-se bem entre 18 e 34 °C; o crescimento para abaixo de 8 a 11 °C na germinação e de 8 a 10 °C no início da floração, e abaixo de 19 °C a produtividade cai. A fonte não fala de geada: o valor, igual ao da soja e do gergelim, vem desse limite de frio, escolha do projeto. [cardoso_caupi_clima_2017, p. 3 do PDF]
- Tolera seca = 0,7: Considerado tolerante à seca, mas o déficit no florescimento e no enchimento de vagens causa perdas severas. [embrapa_caupi_irrigacao, p. 2 do PDF]
- Forragem = 0,2: Entre as qualidades do caupi como adubo verde está a possibilidade de uso na alimentação animal. [embrapa_caupi_500p_cap7, p. 12 do PDF]
- Pratylenchus = 0,6: O nematoide-das-lesões está entre os que causam perdas no caupi, atrás das galhas. [embrapa_caupi_500p_cap16, p. 7 do PDF]
- Pratylenchus = 0,6: Plantas infestadas pelo nematoide-das-lesões crescem menos e produzem pouco. [embrapa_caupi_500p_cap16, p. 8 do PDF]
- Cisto (Heterodera) = 0,8: Na ausência da soja, o nematoide de cisto se mantém em hospedeiras como feijão comum e feijão-caupi. A fonte não mede a reprodução; 0,8 é o limite de risco do projeto. Antes 0,3; ajustado à fonte. [embrapa_ncs_folder_2023, p. 1 do PDF]
- Galhas (Meloidogyne) = 0,9: Os nematoides-das-galhas são os mais importantes para o feijão-caupi no Brasil. [embrapa_caupi_500p_cap16, p. 7 do PDF]

### Gergelim (`gergelim`)

- Água no ciclo (mm) = 500: Consumo de 502 mm no ciclo de 82 dias na Chapada do Apodi (RN). Antes 300; ajustado à fonte. [rbgf_gergelim_2018, p. 1 do PDF]
- Água no ciclo (mm) = 500: Rendimento máximo com 500 a 650 mm bem distribuídos no ciclo. [embrapa_gergelim_cultivo, p. 4 do PDF]
- N deixado = 0: Para produzir 1.000 kg/ha de sementes precisa de cerca de 50 kg/ha de N; o corte das plantas na colheita remove quase 97% dos nutrientes extraídos (33% a 60% nos frutos), sem deixar crédito de N. [embrapa_gergelim_cultivo, p. 6 do PDF]
- N exigido = 0,3: Para 500 kg/ha de sementes precisa de cerca de 25 kg/ha de N: exigência moderada, abaixo da dos cereais. [embrapa_gergelim_500p, p. 79 do PDF]
- Palha (t/ha) = 2: O índice de colheita (IC) citado é de 21,75% (2.200 kg/ha de sementes sobre 10.112 kg/ha de fitomassa total). Conta do projeto: na safrinha (~650 kg/ha), esse IC corresponde a cerca de 2,3 t/ha de restos culturais após os grãos. [embrapa_gergelim_500p, p. 100 do PDF]
- Sensível a calor = 0,2: Tolera altas temperaturas na safrinha; acima de 40 °C aborta flores. [embrapa_gergelim_cultivo, p. 4 do PDF]
- Sensível a geada = 0,8: Abaixo de 20 °C atrasa; abaixo de 10 °C o metabolismo para e a planta morre. [embrapa_gergelim_cultivo, p. 4 do PDF]
- Tolera seca = 0,8: Bom nível de resistência à seca. [embrapa_gergelim_cultivo, p. 3 do PDF]
- Tolera seca = 0,8: Transpira pouco nos períodos críticos e a raiz pivotante alcança a água do subsolo. [embrapa_gergelim_cultivo, p. 5 do PDF]
- Forragem = 0: Em policonsórcios para pastejo de bovinos na entressafra em Mato Grosso, o gergelim entra pela biologia do solo: os autores dizem que ele e o níger não são preferidos pelos animais. [wruck_comigo_2020, p. 12 do PDF]
- Pratylenchus = 0,2: Predominantemente mau hospedeiro de P. brachyurus; BRS Anahí chegou a 10-17% da reprodução na soja. Antes 0,3; ajustado à fonte. [notarantonio_pab_2026, p. 4 do PDF]
- Cisto (Heterodera) = 0: Cita Diogo et al. (2000): em teste de penetração com H. glycines raça 3 em gergelim (Sesamum indicum L.), houve penetração de juvenis, mas fêmeas não foram verificadas. [schwan_ufms_2003, p. 39 do PDF]
- Galhas (Meloidogyne) = 0,1: Os oito genótipos foram maus hospedeiros de M. javanica, com menos de 10% da reprodução na soja. Antes 0,7; ajustado à fonte. [notarantonio_pab_2026, p. 3 do PDF]

### Girassol (`girassol`)

- Água no ciclo (mm) = 400: ET abaixo de 450 mm em cultivares de ciclo curto; típico de 500 a 650 mm. [fao66_2012, p. 79 do PDF]
- N deixado = 0: Grande parte dos nutrientes volta à lavoura com a palha, mas o nitrogênio e o fósforo saem em quantidade nos grãos (23 kg de N por tonelada); a ciclagem que a Embrapa destaca é de potássio, cálcio e boro. [oliveira_guia_girassol_2013, p. 13 do PDF]
- N exigido = 0,5: Na safrinha do Cerrado, 30 a 40 kg/ha de N no sulco e 40 a 60 kg/ha em cobertura (70 a 100 kg/ha), perto do milho safrinha. Antes 0,4; ajustado à fonte. [sanzonowicz_rt30_2001, p. 2 do PDF]
- Palha (t/ha) = 3: Na safrinha, a matéria seca da planta varia de 4 a 8 t/ha entre genótipos, e o índice de colheita fica perto de 0,30 (p. 10), ou abaixo de 0,20 com falta d'água. Conta do projeto: sem os grãos, sobram cerca de 2,8 a 5,6 t/ha; o valor fica na ponta baixa porque os caules, metade da palha, ficam semieretos depois da colheita e cobrem pouco o solo (p. 11). [oliveira_girassol_manejo_solo_2005, p. 9 do PDF]
- Sensível a calor = 0,3: Temperatura ótima de 28 °C e máxima de 40 °C para o desenvolvimento. [fao66_2012, p. 78 do PDF]
- Sensível a geada = 0,6: As plântulas são bem sensíveis a frio e geada até a sexta folha; antecipar a semeadura aumenta o risco de perder o estande. [fao66_2012, p. 78 do PDF]
- Tolera seca = 0,6: Tido como tolerante à seca pela capacidade de extrair água do subsolo. [fao66_2012, p. 79 do PDF]
- Forragem = 0,2: Dá silagem de boa fermentação na safrinha, mas com fibra mais lignificada e menos digestível que as de milho e sorgo, o que restringe o uso para animais mais exigentes. [goncalves_girassol_silagem_2005, p. 1 do PDF]
- Pratylenchus = 0,5: Girassol está na lista de hospedeiras de P. brachyurus. [embrapa_ct202_2024, p. 7 do PDF]
- Cisto (Heterodera) = 0: Amendoim, arroz, algodão, sorgo, mamona, milho, milheto e girassol no verão, por uma safra, reduzem a população do NCS. [embrapa_ct202_2024, p. 2 do PDF]
- Galhas (Meloidogyne) = 0,7: Em casa de vegetação, os 14 genótipos multiplicaram M. incognita (FR de 6,5 a 73,3, contra até 107,4 na soja suscetível); contra M. javanica só BRS 321 e BRS 323 foram resistentes, e o FR chegou a 73,4. O laudo não separa as espécies de galha, então vale o caso de M. incognita. [dias_ct135_2017, p. 3 do PDF]

### Nabo forrageiro (`nabo_forrageiro`)

- Água no ciclo (mm) = 340: Lisímetro de pesagem em Dourados (MS), semeado em 31 de maio: 108 dias da emergência à maturação, de 2,6 a 4,1 mm/dia, sem déficit. O artigo não dá o total: a soma das fases da tabela dá cerca de 340 mm (a média de 3,05 mm/dia nos 108 dias daria 330). Antes 250; ajustado à fonte. [fietz_cigr_2008, p. 3 do PDF]
- N deixado = 0,1: Em Dourados, o milho depois do nabo chegou ao máximo com 175 kg/ha de N, contra 205 depois da aveia-preta: recicla algum N, sem fixar. [silva_rbms_2006, p. 1 do PDF]
- N exigido = 0,2: A semente vai misturada a calcário ou superfosfato simples, na proporção de 1 kg para 50 kg, sem precisar de adubação suplementar, e a planta se desenvolve razoavelmente em solos fracos e ácidos. A página não fala de dose de nitrogênio. [ageitec_nabo_2021, texto da página]
- Palha (t/ha) = 2: Nabo-forrageiro na entressafra do milho no DF: 1,9 t/ha, com decomposição rápida (96 dias). [carvalho_ct181_2018, p. 3 do PDF]
- Sensível a calor = 0,6: Cresce melhor em clima fresco e úmido, como o outono temperado. [usda_oilseed_radish_2012, p. 1 do PDF]
- Sensível a geada = 0,2: Só morre com geada abaixo de -7 °C (20 °F). [usda_oilseed_radish_2012, p. 1 do PDF]
- Tolera seca = 0,7: Em Rio Verde (GO), de julho a outubro, com 33% da capacidade de campo: os autores a classificam como tolerante à seca, com a tolerância na fase vegetativa; o enchimento de grãos foi a fase mais sensível, com menos grão e óleo. Antes 0,5; ajustado à fonte. [moura_plants_2024, p. 1 do PDF]
- Forragem = 0,3: Em consórcio com capim na entressafra, o nabo pode ser usado na alimentação de bovinos; na Vitrine Tecnológica da Embrapa em Sinop (MT), capim-paiaguás com nabo deu em média 3.980 kg/ha de massa de forragem aos 60 dias. O capim deve passar de 50% do pasto. A fonte não dá o valor do nabo sozinho: o 0,3 é escolha do projeto. [wruck_comigo_2020, p. 8 do PDF]
- Pratylenchus = 0,3: Em sucessão à soja, o nabo reduziu em 46,9% a população de P. brachyurus. [tavares_silva_2017, p. 2 do PDF]
- Pratylenchus = 0,3 **(diverge)**: O nabo IPR 116 teve FR de 1,0 e 1,5 para P. brachyurus, o limite de suscetível. Mantido 0,3: o FR é baixo perto do da soja, e a sucessão de campo reduziu o nematoide. [lopes_pat_2023, p. 6 do PDF]
- Cisto (Heterodera) = 0,1: Na lista de más hospedeiras do nematoide de cisto (com aveia, azevém e trigo), indicadas em rotação por dois a três anos. [embrapa_ncs_folder_2023, p. 2 do PDF]
- Galhas (Meloidogyne) = 0,2: O nabo-forrageiro contribui para reduzir M. javanica e M. incognita. [embrapa_ct202_2024, p. 6 do PDF]
- Galhas (Meloidogyne) = 0,2 **(diverge)**: Em casa de vegetação em Botucatu, o nabo IPR 116 multiplicou M. incognita (FR 1,9 a 2,2). Mantido 0,2 porque a Embrapa o indica contra as duas espécies de galha; a reação depende da cultivar. [lopes_pat_2023, p. 5 do PDF]

### Braquiária ruziziensis (consórcio) (`braquiaria`)

- Água no ciclo (mm) = 300: Demanda hídrica total do consórcio milho safrinha com Urochloa ruziziensis em lisímetro em Dourados (MS): 401 mm em 2015 e 373 mm em 2017. Como a fonte mede o consórcio inteiro e o milho safrinha sozinho usa 450 mm no catálogo, o valor de 300 mm para a braquiária na entressafra é estimativa a partir disso. [fietz_agrometeoros_2020, p. 3 do PDF]
- N deixado = 0: Gramíneas como braquiária, milheto e sorgo têm palha com alta relação C/N e podem causar falta de N ao imobilizá-lo durante a decomposição. [ferreira_bol111_2022, p. 18 do PDF]
- N exigido = 0,2: No capítulo sobre adubação do milho safrinha em consórcio, os ensaios citados (SP e MS) não acharam resposta diferente ao N em cobertura no milho consorciado com B. ruziziensis ou B. brizantha, nem perda na absorção de N por nenhuma das duas culturas; o consórcio respondeu mais ao potássio, que a forrageira demanda mais (p. 132). O livro não dá a quantidade de N que a braquiária tira. [ceccon_consorcio_2013, p. 131 do PDF]
- Palha (t/ha) = 7: Após a soja, U. ruziziensis com 7,0 t/ha ao fim da entressafra em Santo Antônio de Goiás e 6,2 t/ha em Rio Verde; U. brizantha chegou a 11,4 t/ha. [pacheco_2011, p. 5 do PDF]
- Palha (t/ha) = 7 **(diverge)**: Na entressafra do milho no DF, U. ruziziensis com 2,3 t/ha, um número só, sem a época da medida. Mantido: Pacheco et al. mediram a braquiária semeada logo após a soja, a janela do catálogo, ao longo de toda a entressafra. [carvalho_ct181_2018, p. 3 do PDF]
- Sensível a calor = 0,1: Crescimento ótimo perto de 33 °C de dia e 28 °C à noite. [menezes_ruziziensis_ufmg, p. 5 do PDF]
- Sensível a geada = 0,5: Não resiste a geadas fortes e cresce devagar após geadas leves; noites abaixo de 19 °C reduzem o crescimento. [menezes_ruziziensis_ufmg, p. 5 do PDF]
- Tolera seca = 0,9: No consórcio com o milho safrinha, o sistema radicular vigoroso da braquiária manteve a fotossíntese e o uso da água nos períodos de maior déficit. [brito_doc284_2020, p. 18 do PDF]
- Tolera seca = 0,9: Boa tolerância à seca; só a estiagem prolongada por vários anos mata muitas plantas. [menezes_ruziziensis_ufmg, p. 5 do PDF]
- Forragem = 1: O consórcio com o milho segunda safra produz palhada e pasto para o gado na entressafra. [brito_doc284_2020, p. 11 do PDF]
- Pratylenchus = 0,9: B. ruziziensis e B. brizantha tiveram as maiores populações no bioensaio, acima do milho. [debiasi_2013, p. 2 do PDF]
- Pratylenchus = 0,9: As braquiárias são suscetíveis aos nematoides das lesões (P. brachyurus e P. zeae). [asmus_doc144_2020, p. 13 do PDF]
- Pratylenchus = 0,9 **(diverge)**: Forrageiras hospedaram o nematoide (230 espécimes/10 g) muito abaixo do milho (2372). Mantido alto porque o ensaio de campo em soja (Debiasi) mediu o efeito na cultura seguinte. [fernandes_2015, p. 1 do PDF]
- Cisto (Heterodera) = 0: A grande maioria das espécies e cultivares de Brachiaria é resistente ou imune ao nematoide de cisto. [asmus_doc144_2020, p. 13 do PDF]
- Galhas (Meloidogyne) = 0,1: A grande maioria das braquiárias é resistente ou imune aos nematoides das galhas. [asmus_doc144_2020, p. 13 do PDF]

## Referências

- `ceccon_consorcio_2013`: CECCON, G. (Ed.). Consórcio milho-braquiária. Brasília, DF: Embrapa; Dourados: Embrapa Agropecuária Oeste, 2013. Capítulo sobre adubação do milho safrinha em consórcio. <https://www.infoteca.cnptia.embrapa.br/bitstream/doc/982597/1/LVCONSORCIOMB.pdf>
- `wruck_comigo_2020`: WRUCK, F. J.; PEDREIRA, B. C.; OLIVEIRA JÚNIOR, O. L.; BEHLING NETO, A.; DOMICIANO, L. F. Integração lavoura-pecuária: consórcios forrageiros na entressafra. In: Anuário de pesquisas agricultura: resultados 2020. Rio Verde, GO: Instituto de Ciência e Tecnologia COMIGO, 2020. p. 25-34. (Embrapa Agrossilvipastoril e UFMT). <https://www.alice.cnptia.embrapa.br/alice/bitstream/doc/1129811/1/2020-cpamt-fjw-integracao-lavoura-pecuaria-consorcio-forrageiro-entressafra.pdf>
- `ageitec_nabo_2021`: BARROS, T. D.; JARDINE, J. G. Nabo-forrageiro. In: Agência Embrapa de Informação Tecnológica (Ageitec), Agroenergia, Biodiesel, Matérias-primas. Brasília, DF: Embrapa, conteúdo migrado em 08/12/2021. Página da web. <https://www.embrapa.br/web/agencia-de-informacao-tecnologica/tematicas/agroenergia/biodiesel/materias-primas/nabo-forrageiro>
- `embrapa_ct202_2024`: CASTRO, J. M. C.; MEYER, M. C.; SEIXAS, C. D. S. Principais nematoides em áreas produtoras de soja no Brasil. Londrina: Embrapa Soja, 2024. (Circular Técnica, 202). <https://www.infoteca.cnptia.embrapa.br/infoteca/bitstream/doc/1164703/1/Circ-Tec-202.pdf>
- `asmus_2016`: ASMUS, G. L.; INOMOTO, M. M.; BORGES, E. P. Manejo de Pratylenchus brachyurus com crotalária ou milheto em área de produção de soja. Dourados: Embrapa Agropecuária Oeste, 2016. (Boletim de Pesquisa e Desenvolvimento, 73). <https://www.infoteca.cnptia.embrapa.br/infoteca/bitstream/doc/1054764/1/BP732016.pdf>
- `debiasi_2013`: DEBIASI, H. et al. Manejo do solo durante a entressafra para redução da população e danos do nematoide das lesões radiculares em soja. In: CONGRESSO BRASILEIRO DE CIÊNCIA DO SOLO, 34., 2013, Florianópolis. Anais... Florianópolis: SBCS, 2013. 4 p. (Embrapa Soja, experimento em Vera, MT). <https://www.alice.cnptia.embrapa.br/alice/bitstream/doc/986687/1/Manejodosoloduranteaentressafraparareducaodapopulacaoedanosdonematoidedaslesoesradicularesemsoja.pdf>
- `fernandes_2015`: FERNANDES, C. D. et al. Hospedabilidade de gramíneas e leguminosas forrageiras a Pratylenchus brachyurus. In: CONGRESSO BRASILEIRO DE FITOPATOLOGIA, 48., 2015, São Pedro, SP. Anais. Sociedade Brasileira de Fitopatologia, 2015. Resumo (Embrapa Gado de Corte, ensaio em Chapadão do Sul, MS). <https://www.alice.cnptia.embrapa.br/alice/bitstream/doc/1166807/1/Hospedabilidade-gramineas-leguminosas-2015.pdf>
- `fao66_2012`: STEDUTO, P.; HSIAO, T. C.; FERERES, E.; RAES, D. Crop yield response to water. Roma: FAO, 2012. (FAO Irrigation and Drainage Paper, 66). Seção 3.4, Herbaceous crops. <https://www.fao.org/4/i2800e/i2800e07.pdf>
- `pacheco_2011`: PACHECO, L. P.; LEANDRO, W. M.; MACHADO, P. L. O. de A.; ASSIS, R. L. de; COBUCCI, T.; MADARI, B. E.; PETTER, F. A. Produção de fitomassa e acúmulo e liberação de nutrientes por plantas de cobertura na safrinha. Pesquisa Agropecuária Brasileira, Brasília, v. 46, n. 1, p. 17-25, 2011. (Ensaios em Santo Antônio de Goiás e Rio Verde, GO.) <https://www.alice.cnptia.embrapa.br/alice/bitstream/doc/882280/1/pab46.pdf>
- `carvalho_ct181_2018`: CARVALHO, A. M. de; OLIVEIRA, A. D. de; COSER, T. R.; GONÇALVES, A. D. M. de A.; MARCHÃO, R. L.; PULROLNIK, K.; SÁ, M. A. C. de. Plantas de cobertura do solo recomendadas para a entressafra de milho em Sistema Plantio Direto no cerrado. Planaltina, DF: Embrapa Cerrados, 2018. (Comunicado Técnico, 181). <https://www.infoteca.cnptia.embrapa.br/infoteca/bitstream/doc/1097400/1/CT181.pdf>
- `coelho_circ78_2006`: COELHO, A. M. Nutrição e adubação do milho. Sete Lagoas: Embrapa Milho e Sorgo, 2006. (Circular Técnica, 78). <https://www.infoteca.cnptia.embrapa.br/bitstream/doc/490410/1/Circ78.pdf>
- `coelho_circ111_2008`: COELHO, A. M.; RESENDE, A. V. de. Exigências nutricionais e adubação do milho safrinha. Sete Lagoas: Embrapa Milho e Sorgo, 2008. (Circular Técnica, 111). <https://www.infoteca.cnptia.embrapa.br/infoteca/bitstream/doc/491770/1/Circ111.pdf>
- `embrapa_caupi_irrigacao`: EMBRAPA MEIO-NORTE. Cultivo de feijão-caupi: irrigação. Teresina: Embrapa Meio-Norte, 2017. (Sistema de Produção, capítulo Irrigação). <https://www.infoteca.cnptia.embrapa.br/infoteca/bitstream/doc/1071725/1/SistemaProducaoCaupiCapituloIrrigacao.pdf>
- `embrapa_caupi_500p_cap16`: EMBRAPA MEIO-NORTE. Feijão-caupi: o produtor pergunta, a Embrapa responde. Brasília, DF: Embrapa, 2017. Capítulo 16, Nematoides. (Coleção 500 Perguntas, 500 Respostas). <https://www.infoteca.cnptia.embrapa.br/infoteca/bitstream/doc/1077997/1/500P500RFeijaocaupiCap16.pdf>
- `rbgf_gergelim_2018`: Necessidades hídricas da cultura do gergelim (Sesamum indicum L.) na Chapada do Apodi, RN. Revista Brasileira de Geografia Física, v. 11, n. 4, p. 1275-1289, 2018. <https://www.alice.cnptia.embrapa.br/alice/bitstream/doc/1107101/1/105.NecessidadesHidricasdaCulturadoGergelim.pdf>
- `embrapa_gergelim_cultivo`: EMBRAPA ALGODÃO. Cultivo do gergelim. Campina Grande: Embrapa Algodão. (Sistema de Produção, versão eletrônica). <https://www.infoteca.cnptia.embrapa.br/infoteca/bitstream/doc/1155372/1/Cultivo-do-Gergelim.pdf>
- `notarantonio_pab_2026`: NOTARANTONIO, G. P. et al. Reaction of sesame genotypes to Meloidogyne javanica and Pratylenchus brachyurus. Pesquisa Agropecuária Brasileira, v. 61, 2026. DOI 10.1590/S1678-3921.pab2026.v61.04448. (Casa de vegetação, Universidade Estadual de Maringá; soja como testemunha suscetível.) <https://www.scielo.br/j/pab/a/78qZgrM4FrMsz958pXxPYrK/?format=pdf&lang=en>
- `embrapa_milheto_clima`: LANDAU, E. C. et al. Cultivo do milheto: clima. Sete Lagoas: Embrapa Milho e Sorgo, 2009. (Sistemas de Produção, 3). <https://ainfo.cnptia.embrapa.br/digital/bitstream/item/27379/1/Clima.pdf>
- `embrapa_milheto_ecofisiologia`: Cultivo do milheto: ecofisiologia. Sete Lagoas: Embrapa Milho e Sorgo. (Sistemas de Produção, 3). <https://www.infoteca.cnptia.embrapa.br/infoteca/bitstream/doc/748810/1/Milheto-Ecofisiologia.pdf>
- `embrapa_circ29_milheto`: Manejo da cultura do milheto. Sete Lagoas: Embrapa Milho e Sorgo, 2003. (Circular Técnica, 29). <https://www.infoteca.cnptia.embrapa.br/infoteca/bitstream/doc/487545/1/Circ29.pdf>
- `asmus_doc144_2020`: ASMUS, G. L.; CRUZ, T. T. Cultivo de Brachiaria spp. no manejo de nematoides edáficos fitoparasitos. Dourados: Embrapa Agropecuária Oeste, 2020. (Documentos, 144). <https://www.infoteca.cnptia.embrapa.br/infoteca/bitstream/doc/1127901/1/DOC-144.pdf>
- `brito_doc284_2020`: BRITO, G. G.; FERREIRA, A. C. B. Cultivo consorciado de Urochloa ruziziensis com milho segunda safra em sucessão à soja: contribuições ecofisiológicas e produtividades. Campina Grande: Embrapa Algodão, 2020. (Documentos, 284). <https://www.infoteca.cnptia.embrapa.br/infoteca/bitstream/doc/1133170/1/Cultivo-consorciado-Urochloa-2020.pdf>
- `garcia_bp84_2019`: GARCIA, R. A.; SILVA, C. A. Consórcio de milho com crotalária: alternativa para diversificar sistemas de produção. Dourados: Embrapa Agropecuária Oeste, 2019. (Boletim de Pesquisa e Desenvolvimento, 84). <https://www.infoteca.cnptia.embrapa.br/infoteca/bitstream/doc/1118911/1/BP-84-2019-errata.pdf>
- `santos_manejo_n_ro`: SANTOS, D. M. T.; RUMJANEK, N. G.; WADT, P. G. S. Manejo do nitrogênio em sistemas de produção de leguminosas de grãos em Rondônia. Embrapa (capítulo no repositório Alice). <https://www.alice.cnptia.embrapa.br/alice/bitstream/doc/1149453/1/Manejo-do-Nitrogenio-5.pdf>
- `muniz_ct87_2022`: MUNIZ, A. W.; OLIVEIRA, I. J.; SÁ, E. L. S. et al. Inoculação de rizóbio em feijão-caupi cultivado no sistema de plantio direto no estado do Amazonas, Brasil. Manaus: Embrapa Amazônia Ocidental, 2022. (Circular Técnica, 87). <https://www.infoteca.cnptia.embrapa.br/infoteca/bitstream/doc/1148068/1/CircTec87.pdf>
- `embrapa_gergelim_500p`: ARRIEL, N. H. C.; BELTRÃO, N. E. M.; FIRMINO, P. T. (ed.). Gergelim: o produtor pergunta, a Embrapa responde. Brasília, DF: Embrapa Informação Tecnológica, 2009. (Coleção 500 Perguntas, 500 Respostas). <https://www.infoteca.cnptia.embrapa.br/infoteca/bitstream/doc/631827/1/500perguntasgergelim.pdf>
- `tavares_silva_2017`: TAVARES-SILVA, C. A.; DIAS-ARIEIRA, C. R.; PUERARI, H. H. et al. Sucessão crambe-soja no manejo de Pratylenchus brachyurus e Meloidogyne javanica. Summa Phytopathologica, v. 43, n. 4, p. 316-320, 2017. <https://scielo.br/pdf/sp/v43n4/0100-5405-sp-43-4-0316.pdf>
- `lopes_pat_2023`: LOPES, A. P. M.; PEREIRA, A. E.; BAQUIÃO, E. M. et al. Response of plants used in cover crop mix to Meloidogyne enterolobii, Meloidogyne incognita and Pratylenchus brachyurus. Pesquisa Agropecuária Tropical, v. 53, e75822, 2023. DOI: 10.1590/1983-40632023v5375822. <https://www.redalyc.org/journal/2530/253074416021/253074416021.pdf>
- `menezes_ruziziensis_ufmg`: MENEZES, G. L.; JAYME, D. G.; GONÇALVES, L. C. et al. Urochloa ruziziensis (Syn. Brachiaria ruziziensis). Capítulo 17 de livro sobre forrageiras (Repositório Institucional da UFMG). <https://repositorio.ufmg.br/bitstreams/798f72b5-397b-4283-99fa-1b7803ffd6ef/download>
- `usda_oilseed_radish_2012`: USDA NRCS. Oilseed radish, Raphanus sativus L. Plant Fact Sheet. Booneville, AR: Booneville Plant Materials Center, 2012. <https://plants.sc.egov.usda.gov/DocumentLibrary/factsheet/pdf/fs_rasa2.pdf>
- `silva_rbms_2006`: SILVA, D. A.; VITORINO, A. C. T.; SOUZA, L. C. F. et al. Culturas antecessoras e adubação nitrogenada na cultura do milho, em sistema plantio direto. Revista Brasileira de Milho e Sorgo, v. 5, n. 1, p. 75-88, 2006. DOI: 10.18512/1980-6477/rbms.v5n1p75-88. <https://rbms.sede.embrapa.br/ojs/article/download/172/pdf_208/5869>
- `fietz_cigr_2008`: FIETZ, C. R.; SILVA, C. J.; COMUNELLO, E.; SOUZA, F. R. Water requirement of oilseed radish (Raphanus sativus L.) in Mato Grosso do Sul State, Brazil. In: CIGR International Conference of Agricultural Engineering; Congresso Brasileiro de Engenharia Agrícola, 37., 2008, Foz do Iguaçu. Embrapa Agropecuária Oeste. <https://www.alice.cnptia.embrapa.br/alice/bitstream/doc/255674/1/31128.pdf>
- `moura_plants_2024`: MOURA, L. M. F.; DA COSTA, A. C.; MÜLLER, C. et al. Morpho-physiological traits and oil quality in drought-tolerant Raphanus sativus L. used for biofuel production. Plants, v. 13, n. 12, 1583, 2024. DOI: 10.3390/plants13121583. <https://www.mdpi.com/2223-7747/13/12/1583>
- `embrapa_soja_sp16_2014`: EMBRAPA SOJA. Tecnologias de produção de soja: região central do Brasil 2014. Londrina: Embrapa Soja, 2013. (Sistemas de Produção, 16). <https://www.infoteca.cnptia.embrapa.br/infoteca/bitstream/doc/975595/1/SP16online.pdf>
- `sanzonowicz_rt30_2001`: SANZONOWICZ, C.; AMABILE, R. F. Adubação nitrogenada do girassol, no período chuvoso e na safrinha na região do Cerrado. Planaltina, DF: Embrapa Cerrados, 2001. (Recomendação Técnica, 30). <https://www.infoteca.cnptia.embrapa.br/infoteca/bitstream/doc/566091/1/rectec30.pdf>
- `embrapa_milho_ecofisiologia_2015`: EMBRAPA MILHO E SORGO. Cultivo do milho: ecofisiologia. 9. ed. Sete Lagoas: Embrapa Milho e Sorgo, 2015. (Sistema de Produção, 1). <https://www.infoteca.cnptia.embrapa.br/infoteca/bitstream/doc/748755/1/Milho-Ecofisiologia.pdf>
- `sans_clima_solo_2007`: SANS, L. M. A.; SANTANA, D. P. Cultivo do milho: clima e solo. 3. ed. Sete Lagoas: Embrapa Milho e Sorgo, 2007. (Sistemas de Produção, 2). <https://ainfo.cnptia.embrapa.br/digital/bitstream/item/69840/1/Clima-solo.pdf>
- `ferreira_bol111_2022`: FERREIRA, A. C. de B.; BORIN, A. L. D. C.; LAMAS, F. M.; SOFIATTI, V. Acúmulo de nutrientes por plantas de cobertura no sistema plantio direto com rotação soja-algodão. Campina Grande: Embrapa Algodão, 2022. (Boletim de Pesquisa e Desenvolvimento, 111). Ensaio em Goiás. <https://www.infoteca.cnptia.embrapa.br/infoteca/bitstream/doc/1147684/1/BOL111-24-10-2022.pdf>
- `ferreira_ct377_2016`: FERREIRA, A. C. de B.; BOGIANI, J. C.; SOFIATTI, V.; LAMAS, F. M. Sistemas de cultivo de plantas de cobertura para a semeadura direta do algodoeiro. Campina Grande: Embrapa Algodão, 2016. (Comunicado Técnico, 377). <https://www.infoteca.cnptia.embrapa.br/infoteca/bitstream/doc/1066067/1/Sistemasdecultivodeplantasdecobertura.pdf>
- `cardoso_caupi_clima_2017`: CARDOSO, M. J.; BASTOS, E. A.; ANDRADE JÚNIOR, A. S. de. Clima. In: EMBRAPA MEIO-NORTE. Cultivo de feijão-caupi. 2. ed. Teresina: Embrapa Meio-Norte, 2017. (Sistema de Produção, 2). <https://www.infoteca.cnptia.embrapa.br/infoteca/bitstream/doc/1071686/1/SistemaProducaoCaupiCapituloClima.pdf>
- `embrapa_ncs_folder_2023`: EMBRAPA CLIMA TEMPERADO. Nematoide-dos-cistos da soja: medidas de controle. Pelotas: Embrapa Clima Temperado, 2023. Fôlder. <https://www.infoteca.cnptia.embrapa.br/infoteca/bitstream/doc/1152487/1/NEMATOIDE-DOS-CISTOS-DA-SOJA-A4-versao-final.pdf>
- `schidlowski_uel_2016`: SCHIDLOWSKI, E. N. Desenvolvimento de Heterodera glycines raça 3 em diferentes espécies de crotalária. 2016. Dissertação (Mestrado em Agronomia) - Universidade Estadual de Londrina, Londrina, 2016. <https://repositorio.uel.br/bitstreams/acc4c305-25bb-4916-bf1e-42257761b6a9/download>
- `sampaio_irriga_2016`: SAMPAIO, P. R. F.; MIRANDA, N. de O.; MEDEIROS, J. F. de; LIMA, R. M. de S.; SANTOS, W. de O. Necessidade hídrica da Crotalaria juncea L. em resposta à salinidade residual do solo. Irriga, Botucatu, v. 21, n. 2, p. 211-225, 2016. <https://revistas.fca.unesp.br/index.php/irriga/article/download/1715/1592/9640>
- `embrapa_caupi_500p_cap19`: SANTOS, F. J. de S.; MAGALHÃES, J. A.; FOGAÇA, F. H. dos S.; COSTA, N. de L.; ARAÚJO NETO, R. B. de; AZEVÊDO, D. M. M. R.; ALVES, A. A.; CASTRO, K. N. de C. Alimentação animal. In: CARDOSO, M. J. et al. (ed.). Feijão-caupi: o produtor pergunta, a Embrapa responde. Brasília, DF: Embrapa, 2017. Capítulo 19. (Coleção 500 Perguntas, 500 Respostas). <https://www.infoteca.cnptia.embrapa.br/infoteca/bitstream/doc/1078098/1/500P500RFeijaocaupiCap19.pdf>
- `oliveira_girassol_manejo_solo_2005`: OLIVEIRA, F. A. de; CASTRO, C. de; FRANCHINI, J. C.; TORRES, E. Manejo do solo. In: LEITE, R. M. V. B. de C.; BRIGHENTI, A. M.; CASTRO, C. de (ed.). Girassol no Brasil. Londrina: Embrapa Soja, 2005. p. 299-316. <https://www.alice.cnptia.embrapa.br/alice/bitstream/doc/468449/1/Capitulo-12.pdf>
- `embrapa_caupi_500p_cap7`: ALCÂNTARA, R. M. C. M. de; CÂMARA, J. A. da S.; NEVES, A. C. das. Adubação orgânica. In: CARDOSO, M. J. et al. (ed.). Feijão-caupi: o produtor pergunta, a Embrapa responde. Brasília, DF: Embrapa, 2017. Capítulo 7. (Coleção 500 Perguntas, 500 Respostas). <https://www.infoteca.cnptia.embrapa.br/infoteca/bitstream/doc/1077919/1/500P500RFeijaocaupiCap7.pdf>
- `alvarenga_circ80_2006`: ALVARENGA, R. C. et al. A cultura do milho na integração lavoura-pecuária. Sete Lagoas: Embrapa Milho e Sorgo, 2006. (Circular Técnica, 80). <https://www.infoteca.cnptia.embrapa.br/infoteca/bitstream/doc/490412/1/Circ80.pdf>
- `embrapa_sorgo_ilpf_2015`: EMBRAPA MILHO E SORGO. Cultivo do sorgo: o sorgo em sistemas integrados lavoura-pecuária-floresta. 9. ed. Sete Lagoas: Embrapa Milho e Sorgo, 2015. (Sistema de Produção, 2). <https://www.infoteca.cnptia.embrapa.br/infoteca/bitstream/doc/748791/1/Sorgo-O-sorgo-em-sistemas-integrados-lavoura-pecuaria-floresta.pdf>
- `cavasani_pvb_2024`: CAVASANI, J. P. S. et al. Crotalaria spectabilis Roth. (Fabaceae, Papilionoideae) seed poisoning in cattle and use of liver biopsy to diagnose subclinical disease. Pesquisa Veterinária Brasileira, v. 44, 2024. DOI: 10.1590/1678-5150-PVB-7439. <https://www.scielo.br/j/pvb/a/tRMbSZF9rLTBQmHYHTNLQSr/?lang=en>
- `goncalves_girassol_silagem_2005`: GONÇALVES, L. C.; PEREIRA, L. G. R.; TOMICH, T. R.; RODRIGUES, J. A. S. Silagem de girassol como opção forrageira. In: LEITE, R. M. V. B. de C.; BRIGHENTI, A. M.; CASTRO, C. de (ed.). Girassol no Brasil. Londrina: Embrapa Soja, 2005. p. 123-143. <https://www.alice.cnptia.embrapa.br/alice/bitstream/doc/792184/1/Silagem-de-girassol-como-opcao-forrageira-capitulo-7.pdf>
- `dias_ct135_2017`: DIAS, W. P.; MORAES, L. A. C.; CARVALHO, C. G. P. de; ORSINI, I. P.; LEITE, R. M. V. B. de C. et al. Sucessão soja/girassol como opção de manejo em áreas infestadas com nematoides de galha e das lesões radiculares. Londrina: Embrapa Soja, 2017. (Circular Técnica, 135). <https://www.infoteca.cnptia.embrapa.br/infoteca/bitstream/doc/1084164/1/CT135.pdf>
- `ricci_doc208_2006`: RICCI, M. dos S. F.; ALVES, B. J. R.; COSTA, J. R. Cultivo de Crotalaria spectabilis intercalada ao café arábica plantado em diferentes espaçamentos sob manejo orgânico. Seropédica: Embrapa Agrobiologia, 2006. (Documentos, 208). <https://www.infoteca.cnptia.embrapa.br/bitstream/doc/628847/1/doc208.pdf>
- `oliveira_guia_girassol_2013`: OLIVEIRA, A. C. B. de; ROSA, A. P. S. A. da (ed.). Guia prático do cultivo do girassol. Brasília, DF: Embrapa, 2013. Embrapa Clima Temperado. <https://www.infoteca.cnptia.embrapa.br/infoteca/bitstream/doc/1002841/1/Guia-pratico-do-cultivo-do-girassol-final-web.pdf>
- `patterson_1982`: PATTERSON, D. T. Effects of shading and temperature on showy crotalaria (Crotalaria spectabilis). Weed Science, v. 30, n. 6, p. 692-697, 1982. DOI: 10.1017/S0043174500041448. <https://www.cambridge.org/core/journals/weed-science/article/effects-of-shading-and-temperature-on-showy-crotalaria-crotalaria-spectabilis/B76B8AA01088B721B6D63772F9BE6D3C>
- `fietz_agrometeoros_2020`: FIETZ, C. R.; COMUNELLO, É.; GARCIA, R. A.; FLUMIGNAN, D. L.; CECCON, G. Demanda hídrica e coeficientes de cultivo de milho safrinha consorciado com braquiária. Agrometeoros, Passo Fundo, v. 27, n. 2, p. 325-330, 2020. <https://www.alice.cnptia.embrapa.br/alice/bitstream/doc/1121826/1/37018.pdf>
- `borin_cba_2017`: BORIN, A. L. D. C.; SOUZA, G. A. de; FERREIRA, A. C. de B.; SILVA FILHO, J. L. da; BOGIANI, J. C. Exportação de nitrogênio e potássio por cultivares de algodão. In: CONGRESSO BRASILEIRO DO ALGODÃO, 11., 2017, Maceió. Anais... Embrapa Algodão, 2017. <https://www.alice.cnptia.embrapa.br/alice/bitstream/doc/1084593/1/Exportacaodenitrogenio.pdf>
- `sofiatti_bpd96_2015`: SOFIATTI, V.; SILVA, O. R. R. F. da; ANDRADE JÚNIOR, E. R. de; FERREIRA, A. C. de B. Destruição dos restos culturais do algodoeiro. Campina Grande: Embrapa Algodão, 2015. (Boletim de Pesquisa e Desenvolvimento, 96). <https://www.infoteca.cnptia.embrapa.br/infoteca/bitstream/doc/1016743/1/BOLPES96online.pdf>
- `schwan_ufms_2003`: SCHWAN, A. V. Antagonismo de espécies de Crotalaria ao nematoide de cisto da soja (Heterodera glycines Ichinohe). 2003. 46 f. Dissertação (Mestrado em Agronomia) – Universidade Federal de Mato Grosso do Sul, Dourados, MS, 2003. <https://files.ufgd.edu.br/arquivos/arquivos/78/MESTRADO-DOUTORADO-AGRONOMIA/Disserta%C3%A7%C3%A3o%20Adriana%20Viana%20Schwan.pdf>
- `fontaneli_sbz_2006`: FONTANELI, R. S.; FONTANELI, R. S.; DÜRR, J. W.; HEPP, M. W.; REINHEIMER, V.; BLASI, A. A.; IANISKI, F. Diferentes tipos de ensilagens de planta inteira de soja. In: REUNIÃO ANUAL DA SOCIEDADE BRASILEIRA DE ZOOTECNIA, 43., 2006, João Pessoa. Anais... Embrapa Trigo / UPF, 2006. <https://www.alice.cnptia.embrapa.br/alice/bitstream/doc/1180390/1/4-2006-06-28-10-52-48-roberto.pdf>
