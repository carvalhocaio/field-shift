# Catálogo de culturas: fontes de cada valor

Gerado por `make catalogo-fontes` a partir de `src/field_shift/domain/crops.yaml`. Não edite à mão.

33 de 156 valores têm fonte publicada. Os demais são **estimativas do projeto**: plausíveis para o Cerrado, mas sem revisão de agrônomo. A fonte confirma a direção e a ordem de grandeza; o número de 0 a 1 é uma escala do projeto, não um dado do artigo.

## Cobertura

`F` = valor com fonte, `F*` = a fonte diverge e a nota explica por que o valor foi mantido, `est.` = estimativa do projeto.

| Valor | soja | milho_verao | algodao_1a | milho_safrinha | algodao_2a | sorgo | milheto | crotalaria | feijao_caupi | gergelim | girassol | nabo_forrageiro | braquiaria |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Água no ciclo (mm) | 550 F | 600 F | 700 F | 450 F | 600 F | 450 F | 250 est. | 300 est. | 280 est. | 300 est. | 400 F | 250 est. | 300 est. |
| N deixado | 0,3 est. | 0 est. | 0 est. | 0 est. | 0 est. | 0 est. | 0 est. | 0,8 est. | 0,4 est. | 0 est. | 0 est. | 0,1 est. | 0 est. |
| N exigido | 0 est. | 0,7 est. | 0,7 est. | 0,6 est. | 0,7 est. | 0,4 est. | 0,2 est. | 0 est. | 0 est. | 0,3 est. | 0,4 est. | 0,2 est. | 0,2 est. |
| Palha (t/ha) | 3 est. | 8 est. | 3 est. | 6 est. | 3 est. | 5 est. | 6 est. | 6 est. | 2 est. | 2 est. | 3 est. | 3 est. | 8 est. |
| Sensível a calor | 0,4 est. | 0,5 est. | 0,3 est. | 0,5 est. | 0,3 est. | 0,2 est. | 0,1 est. | 0,2 est. | 0,3 est. | 0,2 est. | 0,3 est. | 0,6 est. | 0,1 est. |
| Sensível a geada | 0,8 est. | 0,8 est. | 0,9 est. | 0,8 est. | 0,9 est. | 0,7 est. | 0,6 est. | 0,7 est. | 0,8 est. | 0,8 est. | 0,6 est. | 0,2 est. | 0,5 est. |
| Tolera seca | 0,3 est. | 0,4 est. | 0,5 est. | 0,4 est. | 0,5 est. | 0,8 est. | 0,9 est. | 0,7 est. | 0,7 est. | 0,8 est. | 0,6 est. | 0,5 est. | 0,9 est. |
| Renda | 1 est. | 0,7 est. | 1 est. | 0,7 est. | 1 est. | 0,45 est. | 0,1 est. | 0,1 est. | 0,5 est. | 0,6 est. | 0,45 est. | 0,05 est. | 0,15 est. |
| Forragem | 0 est. | 0,5 est. | 0 est. | 0,5 est. | 0 est. | 0,5 est. | 0,6 est. | 0 est. | 0,2 est. | 0 est. | 0,2 est. | 0,3 est. | 1 est. |
| Pratylenchus | 1 F | 0,8 F | 0,7 F | 0,8 F | 0,7 F | 0,6 F | 0,5 F | 0 F | 0,6 est. | 0,3 est. | 0,5 F | 0,3 est. | 0,9 F* |
| Cisto (Heterodera) | 1 F | 0 F | 0 F | 0 F | 0 F | 0 F | 0 F | 0 est. | 0,3 est. | 0 est. | 0 F | 0,1 est. | 0 est. |
| Galhas (Meloidogyne) | 0,8 est. | 0,6 F | 0,8 F* | 0,6 F | 0,8 F* | 0,5 F | 0,3 F | 0 F | 0,9 est. | 0,7 est. | 0,7 est. | 0,2 F | 0,1 est. |

## O que cada fonte sustenta

### Soja (`soja`)

- Água no ciclo (mm) = 550: ET da soja entre 300 e 800 mm conforme clima, solo e cultivar. [fao66_2012, p. 40 do PDF]
- Pratylenchus = 1: Cultivo sucessivo de soja suscetível explica a alta frequência do nematoide no Cerrado. [asmus_2016, p. 9 do PDF]
- Cisto (Heterodera) = 1: O NCS parasita as raízes da soja; controle por rotação com não hospedeiras e cultivar resistente. [embrapa_ct202_2024, p. 2 do PDF]

### Milho verão (`milho_verao`)

- Água no ciclo (mm) = 600: ET sazonal do milho bem irrigado de menos de 500 a mais de 800 mm; típico 650 mm (clima temperado). [fao66_2012, p. 29 do PDF]
- Pratylenchus = 0,8: Milho está na lista de hospedeiras de P. brachyurus. [embrapa_ct202_2024, p. 7 do PDF]
- Pratylenchus = 0,8: Milho BRS-2020 com 2372 espécimes/10 g de raízes, bem acima das forrageiras. [fernandes_2015, p. 1 do PDF]
- Cisto (Heterodera) = 0: Amendoim, arroz, algodão, sorgo, mamona, milho, milheto e girassol no verão, por uma safra, reduzem a população do NCS. [embrapa_ct202_2024, p. 2 do PDF]
- Galhas (Meloidogyne) = 0,6: Indica milho resistente na rotação contra M. javanica e M. incognita: a hospedabilidade depende do híbrido. [embrapa_ct202_2024, p. 6 do PDF]

### Algodão 1ª safra (`algodao_1a`)

- Água no ciclo (mm) = 700: Necessidade de água do algodão de 700 a 1.200 mm conforme ciclo, clima e cultivar. [fao66_2012, p. 69 do PDF]
- Pratylenchus = 0,7: Algodão está na lista de hospedeiras de P. brachyurus. [embrapa_ct202_2024, p. 7 do PDF]
- Pratylenchus = 0,7: Milho e algodoeiro são tidos como boas hospedeiras do nematoide. [asmus_2016, p. 9 do PDF]
- Cisto (Heterodera) = 0: Amendoim, arroz, algodão, sorgo, mamona, milho, milheto e girassol no verão, por uma safra, reduzem a população do NCS. [embrapa_ct202_2024, p. 2 do PDF]
- Galhas (Meloidogyne) = 0,8 **(diverge)**: Indica algodão na rotação contra M. javanica, mas não contra M. incognita. O valor alto foi mantido porque o laudo não separa as espécies de galha: é o caso conservador (M. incognita). [embrapa_ct202_2024, p. 6 do PDF]

### Milho safrinha (`milho_safrinha`)

- Água no ciclo (mm) = 450: ET sazonal do milho de menos de 500 a mais de 800 mm; a safrinha fica na ponta de baixo por ciclo mais curto. [fao66_2012, p. 29 do PDF]
- Pratylenchus = 0,8: Milho safrinha não foi eficiente para o manejo do nematoide (sucessão soja e milho como padrão). [asmus_2016, p. 7 do PDF]
- Pratylenchus = 0,8: Milho está na lista de hospedeiras de P. brachyurus. [embrapa_ct202_2024, p. 7 do PDF]
- Cisto (Heterodera) = 0: Amendoim, arroz, algodão, sorgo, mamona, milho, milheto e girassol no verão, por uma safra, reduzem a população do NCS. [embrapa_ct202_2024, p. 2 do PDF]
- Galhas (Meloidogyne) = 0,6: Indica milho resistente na rotação contra M. javanica e M. incognita: a hospedabilidade depende do híbrido. [embrapa_ct202_2024, p. 6 do PDF]

### Algodão 2ª safra (`algodao_2a`)

- Água no ciclo (mm) = 600: Uso de água medido de 410 a 780 mm por safra, conforme irrigação e déficit. [fao66_2012, p. 69 do PDF]
- Pratylenchus = 0,7: Algodão está na lista de hospedeiras de P. brachyurus. [embrapa_ct202_2024, p. 7 do PDF]
- Pratylenchus = 0,7: Milho e algodoeiro são tidos como boas hospedeiras do nematoide. [asmus_2016, p. 9 do PDF]
- Cisto (Heterodera) = 0: Amendoim, arroz, algodão, sorgo, mamona, milho, milheto e girassol no verão, por uma safra, reduzem a população do NCS. [embrapa_ct202_2024, p. 2 do PDF]
- Galhas (Meloidogyne) = 0,8 **(diverge)**: Indica algodão na rotação contra M. javanica, mas não contra M. incognita. O valor alto foi mantido porque o laudo não separa as espécies de galha: é o caso conservador (M. incognita). [embrapa_ct202_2024, p. 6 do PDF]

### Sorgo granífero (`sorgo`)

- Água no ciclo (mm) = 450: Consumo (ET) do sorgo de 110 a 130 dias entre 450 e 750 mm, conforme a demanda evaporativa. [fao66_2012, p. 60 do PDF]
- Pratylenchus = 0,6: Alguns híbridos de sorgo têm fator de reprodução abaixo de 1: valor intermediário. [embrapa_ct202_2024, p. 7 do PDF]
- Cisto (Heterodera) = 0: Amendoim, arroz, algodão, sorgo, mamona, milho, milheto e girassol no verão, por uma safra, reduzem a população do NCS. [embrapa_ct202_2024, p. 2 do PDF]
- Galhas (Meloidogyne) = 0,5: Indica sorgo resistente na rotação contra M. javanica e M. incognita: a hospedabilidade depende do híbrido. [embrapa_ct202_2024, p. 6 do PDF]

### Milheto (cobertura) (`milheto`)

- Pratylenchus = 0,5: No bioensaio, milheto ADR 300 ficou em nível intermediário, abaixo das braquiárias e acima das crotalárias. [debiasi_2013, p. 2 do PDF]
- Pratylenchus = 0,5: Milheto ADR 300 usado como testemunha resistente frente às forrageiras. [fernandes_2015, p. 1 do PDF]
- Pratylenchus = 0,5: Milheto no outono não foi eficiente contra o nematoide; na primavera, sim. [asmus_2016, p. 7 do PDF]
- Cisto (Heterodera) = 0: Amendoim, arroz, algodão, sorgo, mamona, milho, milheto e girassol no verão, por uma safra, reduzem a população do NCS. [embrapa_ct202_2024, p. 2 do PDF]
- Galhas (Meloidogyne) = 0,3: Indica milheto resistente na rotação contra M. javanica e M. incognita. [embrapa_ct202_2024, p. 6 do PDF]

### Crotalária (spectabilis/ochroleuca) (`crotalaria`)

- Pratylenchus = 0: C. spectabilis, C. ochroleuca e C. juncea tiveram as menores populações na soja seguinte. [debiasi_2013, p. 2 do PDF]
- Pratylenchus = 0: C. spectabilis como testemunha resistente: 17,5 espécimes/10 g de raízes. [fernandes_2015, p. 1 do PDF]
- Pratylenchus = 0: A rotação da soja com crotalária deu a maior redução do nematoide. [asmus_2016, p. 7 do PDF]
- Galhas (Meloidogyne) = 0: Crotalaria spectabilis contribui para reduzir M. javanica e M. incognita. [embrapa_ct202_2024, p. 6 do PDF]

### Girassol (`girassol`)

- Água no ciclo (mm) = 400: ET abaixo de 450 mm em cultivares de ciclo curto; típico de 500 a 650 mm. [fao66_2012, p. 79 do PDF]
- Pratylenchus = 0,5: Girassol está na lista de hospedeiras de P. brachyurus. [embrapa_ct202_2024, p. 7 do PDF]
- Cisto (Heterodera) = 0: Amendoim, arroz, algodão, sorgo, mamona, milho, milheto e girassol no verão, por uma safra, reduzem a população do NCS. [embrapa_ct202_2024, p. 2 do PDF]

### Nabo forrageiro (`nabo_forrageiro`)

- Galhas (Meloidogyne) = 0,2: O nabo-forrageiro contribui para reduzir M. javanica e M. incognita. [embrapa_ct202_2024, p. 6 do PDF]

### Braquiária ruziziensis (consórcio) (`braquiaria`)

- Pratylenchus = 0,9: B. ruziziensis e B. brizantha tiveram as maiores populações no bioensaio, acima do milho. [debiasi_2013, p. 2 do PDF]
- Pratylenchus = 0,9 **(diverge)**: Forrageiras hospedaram o nematoide (230 espécimes/10 g) muito abaixo do milho (2372). Mantido alto porque o ensaio de campo em soja (Debiasi) mediu o efeito na cultura seguinte. [fernandes_2015, p. 1 do PDF]

## Referências

- `embrapa_ct202_2024`: CASTRO, J. M. C.; MEYER, M. C.; SEIXAS, C. D. S. Principais nematoides em áreas produtoras de soja no Brasil. Londrina: Embrapa Soja, 2024. (Circular Técnica, 202). <https://www.infoteca.cnptia.embrapa.br/infoteca/bitstream/doc/1164703/1/Circ-Tec-202.pdf>
- `asmus_2016`: ASMUS, G. L.; INOMOTO, M. M.; BORGES, E. P. Manejo de Pratylenchus brachyurus com crotalária ou milheto em área de produção de soja. Dourados: Embrapa Agropecuária Oeste, 2016. (Boletim de Pesquisa e Desenvolvimento, 73). <https://www.infoteca.cnptia.embrapa.br/infoteca/bitstream/doc/1054764/1/BP732016.pdf>
- `debiasi_2013`: DEBIASI, H. et al. Manejo do solo durante a entressafra para redução da população e danos do nematoide das lesões radiculares em soja. In: CONGRESSO BRASILEIRO DE CIÊNCIA DO SOLO, 34., 2013, Florianópolis. Anais... Florianópolis: SBCS, 2013. 4 p. (Embrapa Soja, experimento em Vera, MT). <https://www.alice.cnptia.embrapa.br/alice/bitstream/doc/986687/1/Manejodosoloduranteaentressafraparareducaodapopulacaoedanosdonematoidedaslesoesradicularesemsoja.pdf>
- `fernandes_2015`: FERNANDES, C. D. et al. Hospedabilidade de gramíneas e leguminosas forrageiras a Pratylenchus brachyurus. In: CONGRESSO BRASILEIRO DE FITOPATOLOGIA, 48., 2015, São Pedro, SP. Anais. Sociedade Brasileira de Fitopatologia, 2015. Resumo (Embrapa Gado de Corte, ensaio em Chapadão do Sul, MS). <https://www.alice.cnptia.embrapa.br/alice/bitstream/doc/1166807/1/Hospedabilidade-gramineas-leguminosas-2015.pdf>
- `fao66_2012`: STEDUTO, P.; HSIAO, T. C.; FERERES, E.; RAES, D. Crop yield response to water. Roma: FAO, 2012. (FAO Irrigation and Drainage Paper, 66). Seção 3.4, Herbaceous crops. <https://www.fao.org/4/i2800e/i2800e07.pdf>
