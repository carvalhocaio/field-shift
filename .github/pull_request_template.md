## O que muda

<!-- O que este pull request faz e por quê. Cite a issue, se houver. -->

## Como foi conferido

- [ ] `make check` passa (`ruff`, `mypy` e `pytest` offline)
- [ ] Se alterou `web/`: `make web-test && make web-build && make web-e2e` passam
- [ ] Teste novo para o comportamento novo
- [ ] Nenhuma gravação em `fixtures/http` contém token, senha ou chave
- [ ] Mudança no catálogo: cada nota diz só o que a página citada diz, e `make catalogo-fontes` foi rodado
- [ ] Mudança em prompt ou valor que altera o relatório: `make eval-report` rodado (ou diga que não pôde rodar)
