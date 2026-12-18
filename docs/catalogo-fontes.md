# Catálogo de culturas: fontes de cada valor

Gerado por `make catalogo-fontes` a partir de `src/field_shift/domain/crops.yaml`. Não edite à mão.

60 de 156 valores têm fonte publicada. Os demais são **estimativas do projeto**: plausíveis para o Cerrado, mas sem revisão de agrônomo. A fonte confirma a direção e a ordem de grandeza; o número de 0 a 1 é uma escala do projeto, não um dado do artigo.

## Cobertura

`F` = valor com fonte, `F*` = a fonte diverge e a nota explica por que o valor foi mantido, `est.` = estimativa do projeto.

| Valor | soja | milho_verao | algodao_1a | milho_safrinha | algodao_2a | sorgo | milheto | crotalaria | feijao_caupi | gergelim | girassol | nabo_forrageiro | braquiaria |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Água no ciclo (mm) | 550 F | 600 F | 700 F | 450 F | 600 F | 450 F | 250 est. | 300 est. | 280 est. | 300 est. | 400 F | 250 est. | 300 est. |
| N deixado | 0,3 F | 0 est. | 0 est. | 0 est. | 0 est. | 0 est. | 0 est. | 0,8 F* | 0,4 est. | 0 est. | 0 est. | 0,1 est. | 0 est. |
| N exigido | 0 est. | 0,7 F | 0,7 est. | 0,6 F | 0,7 est. | 0,4 F | 0,2 F* | 0 est. | 0 est. | 0,3 est. | 0,4 est. | 0,2 est. | 0,2 est. |
| Palha (t/ha) | 3 F* | 8 F | 3 est. | 6 F | 3 est. | 5 F* | 6 F | 6 F* | 2 est. | 2 est. | 3 est. | 2 F | 7 F* |
| Sensível a calor | 0,4 est. | 0,5 est. | 0,3 est. | 0,5 est. | 0,3 est. | 0,2 F | 0,1 est. | 0,2 est. | 0,3 est. | 0,2 est. | 0,3 est. | 0,6 est. | 0,1 est. |
| Sensível a geada | 0,8 F | 0,8 F | 0,9 F | 0,8 F | 0,9 F | 0,7 F | 0,6 est. | 0,7 est. | 0,8 est. | 0,8 est. | 0,6 est. | 0,2 est. | 0,5 est. |
| Tolera seca | 0,3 est. | 0,4 F | 0,5 F | 0,4 F | 0,5 F | 0,8 F | 0,9 est. | 0,7 est. | 0,7 est. | 0,8 est. | 0,6 F | 0,5 est. | 0,9 est. |
| Renda | 1 est. | 0,7 est. | 1 est. | 0,7 est. | 1 est. | 0,45 est. | 0,1 est. | 0,1 est. | 0,5 est. | 0,6 est. | 0,45 est. | 0,05 est. | 0,15 est. |
| Forragem | 0 est. | 0,5 est. | 0 est. | 0,5 est. | 0 est. | 0,5 est. | 0,6 est. | 0 est. | 0,2 est. | 0 est. | 0,2 est. | 0,3 est. | 1 est. |
| Pratylenchus | 1 F | 0,8 F | 0,7 F | 0,8 F | 0,7 F | 0,6 F | 0,5 F | 0 F | 0,6 est. | 0,3 est. | 0,5 F | 0,3 est. | 0,9 F* |
| Cisto (Heterodera) | 1 F | 0 F | 0 F | 0 F | 0 F | 0 F | 0 F | 0 est. | 0,3 est. | 0 est. | 0 F | 0,1 est. | 0 est. |
| Galhas (Meloidogyne) | 0,8 est. | 0,6 F | 0,8 F* | 0,6 F | 0,8 F* | 0,5 F | 0,3 F | 0 F | 0,9 est. | 0,7 est. | 0,7 est. | 0,2 F | 0,1 est. |

## O que cada fonte sustenta

### Soja (`soja`)

- Água no ciclo (mm) = 550: ET da soja entre 300 e 800 mm conforme clima, solo e cultivar. [fao66_2012, p. 40 do PDF]
- N deixado = 0,3: Milho em sucessão ou rotação com soja: reduzir 20 kg de N/ha na adubação. Um crédito modesto, por isso 0,3. [coelho_circ78_2006, p. 5 do PDF]
- Palha (t/ha) = 3 **(diverge)**: Palhada de soja com 5,4 t/ha de matéria seca após a colheita (Marques et al., 2002). Mantido 3: um único ensaio, e a palhada da soja se decompõe rápido, então o valor menor evita superestimar a cobertura que ela deixa até a semeadura seguinte. [coelho_circ111_2008, p. 2 do PDF]
- Sensível a geada = 0,8: Muito sensível à geada na emergência e no enchimento de grãos. [fao66_2012, p. 40 do PDF]
- Pratylenchus = 1: Cultivo sucessivo de soja suscetível explica a alta frequência do nematoide no Cerrado. [asmus_2016, p. 9 do PDF]
- Cisto (Heterodera) = 1: O NCS parasita as raízes da soja; controle por rotação com não hospedeiras e cultivar resistente. [embrapa_ct202_2024, p. 2 do PDF]

### Milho verão (`milho_verao`)

- Água no ciclo (mm) = 600: ET sazonal do milho bem irrigado de menos de 500 a mais de 800 mm; típico 650 mm (clima temperado). [fao66_2012, p. 29 do PDF]
- N exigido = 0,7: Extrai 167 a 217 kg de N/ha para 8 a 10 t/ha de grãos, a maior demanda de N entre as culturas do catálogo. [coelho_circ111_2008, p. 2 do PDF]
- N exigido = 0,7: Absorveu 185 kg/ha de N para 9,2 t/ha de grãos: 138 kg exportados nos grãos e 47 kg na palhada. [coelho_circ78_2006, p. 2 do PDF]
- Palha (t/ha) = 8: Palhada de milho com 7,65 t/ha de matéria seca após a colheita dos grãos. [coelho_circ111_2008, p. 2 do PDF]
- Sensível a geada = 0,8: Cultura C4 de estação quente, sensível ao frio (temperatura base de 8 °C). [fao66_2012, p. 31 do PDF]
- Tolera seca = 0,4: Sensível à falta d'água em relação a outras culturas: ajusta-se pior que algodão e sorgo e não recupera a polinização perdida. [fao66_2012, p. 30 do PDF]
- Pratylenchus = 0,8: Milho está na lista de hospedeiras de P. brachyurus. [embrapa_ct202_2024, p. 7 do PDF]
- Pratylenchus = 0,8: Milho BRS-2020 com 2372 espécimes/10 g de raízes, bem acima das forrageiras. [fernandes_2015, p. 1 do PDF]
- Cisto (Heterodera) = 0: Amendoim, arroz, algodão, sorgo, mamona, milho, milheto e girassol no verão, por uma safra, reduzem a população do NCS. [embrapa_ct202_2024, p. 2 do PDF]
- Galhas (Meloidogyne) = 0,6: Indica milho resistente na rotação contra M. javanica e M. incognita: a hospedabilidade depende do híbrido. [embrapa_ct202_2024, p. 6 do PDF]

### Algodão 1ª safra (`algodao_1a`)

- Água no ciclo (mm) = 700: Necessidade de água do algodão de 700 a 1.200 mm conforme ciclo, clima e cultivar. [fao66_2012, p. 69 do PDF]
- Sensível a geada = 0,9: Exige um longo período sem geada e temperaturas quentes. [fao66_2012, p. 66 do PDF]
- Tolera seca = 0,5: Ajusta-se osmoticamente à falta d'água melhor que o milho. [fao66_2012, p. 30 do PDF]
- Pratylenchus = 0,7: Algodão está na lista de hospedeiras de P. brachyurus. [embrapa_ct202_2024, p. 7 do PDF]
- Pratylenchus = 0,7: Milho e algodoeiro são tidos como boas hospedeiras do nematoide. [asmus_2016, p. 9 do PDF]
- Cisto (Heterodera) = 0: Amendoim, arroz, algodão, sorgo, mamona, milho, milheto e girassol no verão, por uma safra, reduzem a população do NCS. [embrapa_ct202_2024, p. 2 do PDF]
- Galhas (Meloidogyne) = 0,8 **(diverge)**: Indica algodão na rotação contra M. javanica, mas não contra M. incognita. O valor alto foi mantido porque o laudo não separa as espécies de galha: é o caso conservador (M. incognita). [embrapa_ct202_2024, p. 6 do PDF]

### Milho safrinha (`milho_safrinha`)

- Água no ciclo (mm) = 450: ET sazonal do milho de menos de 500 a mais de 800 mm; a safrinha fica na ponta de baixo por ciclo mais curto. [fao66_2012, p. 29 do PDF]
- N exigido = 0,6: Extrai 77 a 100 kg de N/ha para 4 a 6 t/ha de grãos, a faixa da safrinha, contra 167 a 217 kg para 8 a 10 t/ha. [coelho_circ111_2008, p. 2 do PDF]
- Palha (t/ha) = 6: Exemplo de cálculo com 7,0 t/ha de palhada para 7,1 t/ha de grãos: a palha acompanha a produtividade, menor na safrinha. [coelho_circ78_2006, p. 5 do PDF]
- Sensível a geada = 0,8: Cultura C4 de estação quente, sensível ao frio (temperatura base de 8 °C). [fao66_2012, p. 31 do PDF]
- Tolera seca = 0,4: Sensível à falta d'água em relação a outras culturas: ajusta-se pior que algodão e sorgo e não recupera a polinização perdida. [fao66_2012, p. 30 do PDF]
- Pratylenchus = 0,8: Milho safrinha não foi eficiente para o manejo do nematoide (sucessão soja e milho como padrão). [asmus_2016, p. 7 do PDF]
- Pratylenchus = 0,8: Milho está na lista de hospedeiras de P. brachyurus. [embrapa_ct202_2024, p. 7 do PDF]
- Cisto (Heterodera) = 0: Amendoim, arroz, algodão, sorgo, mamona, milho, milheto e girassol no verão, por uma safra, reduzem a população do NCS. [embrapa_ct202_2024, p. 2 do PDF]
- Galhas (Meloidogyne) = 0,6: Indica milho resistente na rotação contra M. javanica e M. incognita: a hospedabilidade depende do híbrido. [embrapa_ct202_2024, p. 6 do PDF]

### Algodão 2ª safra (`algodao_2a`)

- Água no ciclo (mm) = 600: Uso de água medido de 410 a 780 mm por safra, conforme irrigação e déficit. [fao66_2012, p. 69 do PDF]
- Sensível a geada = 0,9: Exige um longo período sem geada e temperaturas quentes. [fao66_2012, p. 66 do PDF]
- Tolera seca = 0,5: Ajusta-se osmoticamente à falta d'água melhor que o milho. [fao66_2012, p. 30 do PDF]
- Pratylenchus = 0,7: Algodão está na lista de hospedeiras de P. brachyurus. [embrapa_ct202_2024, p. 7 do PDF]
- Pratylenchus = 0,7: Milho e algodoeiro são tidos como boas hospedeiras do nematoide. [asmus_2016, p. 9 do PDF]
- Cisto (Heterodera) = 0: Amendoim, arroz, algodão, sorgo, mamona, milho, milheto e girassol no verão, por uma safra, reduzem a população do NCS. [embrapa_ct202_2024, p. 2 do PDF]
- Galhas (Meloidogyne) = 0,8 **(diverge)**: Indica algodão na rotação contra M. javanica, mas não contra M. incognita. O valor alto foi mantido porque o laudo não separa as espécies de galha: é o caso conservador (M. incognita). [embrapa_ct202_2024, p. 6 do PDF]

### Sorgo granífero (`sorgo`)

- Água no ciclo (mm) = 450: Consumo (ET) do sorgo de 110 a 130 dias entre 450 e 750 mm, conforme a demanda evaporativa. [fao66_2012, p. 60 do PDF]
- N exigido = 0,4: 8 t/ha de grãos retiram 120 kg de N, perto do milho por tonelada; o valor menor reflete a produtividade mais baixa do sorgo na safrinha. [fao66_2012, p. 61 do PDF]
- Palha (t/ha) = 5 **(diverge)**: Sorgo BR 304 como cobertura na entressafra do milho no DF: 2,8 t/ha. Mantido 5 para o sorgo granífero de safrinha, semeado logo após a soja, com mais chuva. [carvalho_ct181_2018, p. 3 do PDF]
- Sensível a calor = 0,2: A expansão foliar acompanha a temperatura até cerca de 34 °C; o pólen só fica inviável acima de 40 °C. [fao66_2012, p. 61 do PDF]
- Sensível a geada = 0,7: A polinização pode falhar com noites abaixo de 12 a 15 °C na floração. [fao66_2012, p. 61 do PDF]
- Tolera seca = 0,8: Considerado resistente à seca, principalmente em comparação ao milho; o perfilhamento compensa estresses curtos. [fao66_2012, p. 60 do PDF]
- Pratylenchus = 0,6: Alguns híbridos de sorgo têm fator de reprodução abaixo de 1: valor intermediário. [embrapa_ct202_2024, p. 7 do PDF]
- Cisto (Heterodera) = 0: Amendoim, arroz, algodão, sorgo, mamona, milho, milheto e girassol no verão, por uma safra, reduzem a população do NCS. [embrapa_ct202_2024, p. 2 do PDF]
- Galhas (Meloidogyne) = 0,5: Indica sorgo resistente na rotação contra M. javanica e M. incognita: a hospedabilidade depende do híbrido. [embrapa_ct202_2024, p. 6 do PDF]

### Milheto (cobertura) (`milheto`)

- N exigido = 0,2 **(diverge)**: O milheto exige mais N e compete pelo nitrogênio com o milho seguinte. Mantido baixo porque a nota mede a adubação da própria cultura, e o milheto de cobertura não é adubado; a imobilização de N pela palha fica para a revisão agronômica. [carvalho_ct181_2018, p. 6 do PDF]
- Palha (t/ha) = 6: Após a soja: 8,5 t/ha no florescimento semeado em 25/3 (Santo Antônio de Goiás) e 3,6 t/ha semeado em 10/4 (Rio Verde). [pacheco_2011, p. 5 do PDF]
- Palha (t/ha) = 6: Palhada de milheto com 7,1 t/ha de matéria seca. [coelho_circ111_2008, p. 2 do PDF]
- Palha (t/ha) = 6: Milheto BR05 na entressafra do milho no DF, semeado mais tarde: 4,1 t/ha, a maior entre as coberturas do ensaio. [carvalho_ct181_2018, p. 3 do PDF]
- Pratylenchus = 0,5: No bioensaio, milheto ADR 300 ficou em nível intermediário, abaixo das braquiárias e acima das crotalárias. [debiasi_2013, p. 2 do PDF]
- Pratylenchus = 0,5: Milheto ADR 300 usado como testemunha resistente frente às forrageiras. [fernandes_2015, p. 1 do PDF]
- Pratylenchus = 0,5: Milheto no outono não foi eficiente contra o nematoide; na primavera, sim. [asmus_2016, p. 7 do PDF]
- Cisto (Heterodera) = 0: Amendoim, arroz, algodão, sorgo, mamona, milho, milheto e girassol no verão, por uma safra, reduzem a população do NCS. [embrapa_ct202_2024, p. 2 do PDF]
- Galhas (Meloidogyne) = 0,3: Indica milheto resistente na rotação contra M. javanica e M. incognita. [embrapa_ct202_2024, p. 6 do PDF]

### Crotalária (spectabilis/ochroleuca) (`crotalaria`)

- N deixado = 0,8 **(diverge)**: O milho depois da crotalária juncea ainda precisa de N em cobertura; só o feijão-bravo-do-ceará dispensa. Mantido 0,8: a crotalária fixa N, mas a palha lenta o libera aos poucos. [carvalho_ct181_2018, p. 6 do PDF]
- Palha (t/ha) = 6 **(diverge)**: Crotalária juncea na entressafra do milho no DF: 2,3 t/ha, com reciclagem lenta (238 dias). Mantido 6 para a crotalária semeada logo após a soja, mais cedo; falta uma fonte para essa época. [carvalho_ct181_2018, p. 3 do PDF]
- Pratylenchus = 0: C. spectabilis, C. ochroleuca e C. juncea tiveram as menores populações na soja seguinte. [debiasi_2013, p. 2 do PDF]
- Pratylenchus = 0: C. spectabilis como testemunha resistente: 17,5 espécimes/10 g de raízes. [fernandes_2015, p. 1 do PDF]
- Pratylenchus = 0: A rotação da soja com crotalária deu a maior redução do nematoide. [asmus_2016, p. 7 do PDF]
- Galhas (Meloidogyne) = 0: Crotalaria spectabilis contribui para reduzir M. javanica e M. incognita. [embrapa_ct202_2024, p. 6 do PDF]

### Girassol (`girassol`)

- Água no ciclo (mm) = 400: ET abaixo de 450 mm em cultivares de ciclo curto; típico de 500 a 650 mm. [fao66_2012, p. 79 do PDF]
- Tolera seca = 0,6: Tido como tolerante à seca pela capacidade de extrair água do subsolo. [fao66_2012, p. 79 do PDF]
- Pratylenchus = 0,5: Girassol está na lista de hospedeiras de P. brachyurus. [embrapa_ct202_2024, p. 7 do PDF]
- Cisto (Heterodera) = 0: Amendoim, arroz, algodão, sorgo, mamona, milho, milheto e girassol no verão, por uma safra, reduzem a população do NCS. [embrapa_ct202_2024, p. 2 do PDF]

### Nabo forrageiro (`nabo_forrageiro`)

- Palha (t/ha) = 2: Nabo-forrageiro na entressafra do milho no DF: 1,9 t/ha, com decomposição rápida (96 dias). [carvalho_ct181_2018, p. 3 do PDF]
- Galhas (Meloidogyne) = 0,2: O nabo-forrageiro contribui para reduzir M. javanica e M. incognita. [embrapa_ct202_2024, p. 6 do PDF]

### Braquiária ruziziensis (consórcio) (`braquiaria`)

- Palha (t/ha) = 7: Após a soja, U. ruziziensis com 7,0 t/ha ao fim da entressafra em Santo Antônio de Goiás e 6,2 t/ha em Rio Verde; U. brizantha chegou a 11,4 t/ha. [pacheco_2011, p. 5 do PDF]
- Palha (t/ha) = 7 **(diverge)**: Na entressafra do milho no DF, mais seca, U. ruziziensis com 2,3 t/ha. Vale para a braquiária semeada tarde, não para a da safrinha após a soja. [carvalho_ct181_2018, p. 3 do PDF]
- Pratylenchus = 0,9: B. ruziziensis e B. brizantha tiveram as maiores populações no bioensaio, acima do milho. [debiasi_2013, p. 2 do PDF]
- Pratylenchus = 0,9 **(diverge)**: Forrageiras hospedaram o nematoide (230 espécimes/10 g) muito abaixo do milho (2372). Mantido alto porque o ensaio de campo em soja (Debiasi) mediu o efeito na cultura seguinte. [fernandes_2015, p. 1 do PDF]

## Referências

- `embrapa_ct202_2024`: CASTRO, J. M. C.; MEYER, M. C.; SEIXAS, C. D. S. Principais nematoides em áreas produtoras de soja no Brasil. Londrina: Embrapa Soja, 2024. (Circular Técnica, 202). <https://www.infoteca.cnptia.embrapa.br/infoteca/bitstream/doc/1164703/1/Circ-Tec-202.pdf>
- `asmus_2016`: ASMUS, G. L.; INOMOTO, M. M.; BORGES, E. P. Manejo de Pratylenchus brachyurus com crotalária ou milheto em área de produção de soja. Dourados: Embrapa Agropecuária Oeste, 2016. (Boletim de Pesquisa e Desenvolvimento, 73). <https://www.infoteca.cnptia.embrapa.br/infoteca/bitstream/doc/1054764/1/BP732016.pdf>
- `debiasi_2013`: DEBIASI, H. et al. Manejo do solo durante a entressafra para redução da população e danos do nematoide das lesões radiculares em soja. In: CONGRESSO BRASILEIRO DE CIÊNCIA DO SOLO, 34., 2013, Florianópolis. Anais... Florianópolis: SBCS, 2013. 4 p. (Embrapa Soja, experimento em Vera, MT). <https://www.alice.cnptia.embrapa.br/alice/bitstream/doc/986687/1/Manejodosoloduranteaentressafraparareducaodapopulacaoedanosdonematoidedaslesoesradicularesemsoja.pdf>
- `fernandes_2015`: FERNANDES, C. D. et al. Hospedabilidade de gramíneas e leguminosas forrageiras a Pratylenchus brachyurus. In: CONGRESSO BRASILEIRO DE FITOPATOLOGIA, 48., 2015, São Pedro, SP. Anais. Sociedade Brasileira de Fitopatologia, 2015. Resumo (Embrapa Gado de Corte, ensaio em Chapadão do Sul, MS). <https://www.alice.cnptia.embrapa.br/alice/bitstream/doc/1166807/1/Hospedabilidade-gramineas-leguminosas-2015.pdf>
- `fao66_2012`: STEDUTO, P.; HSIAO, T. C.; FERERES, E.; RAES, D. Crop yield response to water. Roma: FAO, 2012. (FAO Irrigation and Drainage Paper, 66). Seção 3.4, Herbaceous crops. <https://www.fao.org/4/i2800e/i2800e07.pdf>
- `pacheco_2011`: PACHECO, L. P.; LEANDRO, W. M.; MACHADO, P. L. O. de A.; ASSIS, R. L. de; COBUCCI, T.; MADARI, B. E.; PETTER, F. A. Produção de fitomassa e acúmulo e liberação de nutrientes por plantas de cobertura na safrinha. Pesquisa Agropecuária Brasileira, Brasília, v. 46, n. 1, p. 17-25, 2011. (Ensaios em Santo Antônio de Goiás e Rio Verde, GO.) <https://www.alice.cnptia.embrapa.br/alice/bitstream/doc/882280/1/pab46.pdf>
- `carvalho_ct181_2018`: CARVALHO, A. M. de; OLIVEIRA, A. D. de; COSER, T. R.; GONÇALVES, A. D. M. de A.; MARCHÃO, R. L.; PULROLNIK, K.; SÁ, M. A. C. de. Plantas de cobertura do solo recomendadas para a entressafra de milho em Sistema Plantio Direto no cerrado. Planaltina, DF: Embrapa Cerrados, 2018. (Comunicado Técnico, 181). <https://www.infoteca.cnptia.embrapa.br/infoteca/bitstream/doc/1097400/1/CT181.pdf>
- `coelho_circ78_2006`: COELHO, A. M. Nutrição e adubação do milho. Sete Lagoas: Embrapa Milho e Sorgo, 2006. (Circular Técnica, 78). <https://www.infoteca.cnptia.embrapa.br/bitstream/doc/490410/1/Circ78.pdf>
- `coelho_circ111_2008`: COELHO, A. M.; RESENDE, A. V. de. Exigências nutricionais e adubação do milho safrinha. Sete Lagoas: Embrapa Milho e Sorgo, 2008. (Circular Técnica, 111). <https://www.infoteca.cnptia.embrapa.br/infoteca/bitstream/doc/491770/1/Circ111.pdf>
