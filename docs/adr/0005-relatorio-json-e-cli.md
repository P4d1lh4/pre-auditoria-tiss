# 0005. Relatório JSON estável e CLI `tiss-auditar`

Status: aceito (2026-12-01)

## Contexto
A H7 junta as peças num pipeline: ler -> XSD (ADR 0001) -> hash do epílogo -> extração -> regras (ADRs 0003 e 0004) -> relatório. O relatório é lido por pessoas e por outros sistemas. Ele precisa ser estável: o mesmo lote dá os mesmos bytes, para comparar execuções e versionar golden files. A extração só aceita árvore válida no XSD.

## Decisão
1. **Formato descrito em `docs/relatorio.schema.json`** (JSON Schema 2020-12, `additionalProperties: false`). Os modelos pydantic de `relatorio.py` definem a ordem das chaves. Toda chave aparece sempre; ausência de valor é `null`. `formato` e `versao_formato` (1) identificam o contrato. Mudança incompatível sobe a versão.
2. **Sem data nem hora de execução.** `arquivo` traz só o nome, sem diretório. O tempo de execução vai para o log. O JSON sai com `ensure_ascii=False`, indentação 2, LF e quebra de linha no fim.
3. **Ordem determinística.** Guias na ordem do documento. Achados por linha (sem linha por último), campo, regra e motivo. Erros estruturais na ordem do validador.
4. **XSD falhou: as regras não rodam.** `regras_avaliadas: false`, `guias: []` e `numero_lote: null`. A TUSS nem é carregada: o pipeline recebe uma função que a carrega só quando as regras vão rodar. O hash é conferido mesmo assim, porque só precisa da árvore lida.
5. **Achados por guia.** A guia de um achado é a guia (consulta ou SP/SADT) cujo caminho XML é prefixo do `campo`. Guias com o mesmo número ficam separadas pelo `caminho`. Regras de lote (`REGRAS_DO_LOTE` em `pipeline.py`; hoje `guia-repetida-no-lote`) e achados sem guia vão para `lote.achados`. Um teste confere que os ids de `REGRAS_DO_LOTE` existem no registro.
6. **Linha.** É o `sourceline` do elemento achado pelo caminho XML do campo na árvore lida. Fica `null` quando o elemento não existe (campo condicionado ausente).
7. **Hash no bloco do lote.** `hash_epilogo` vale `confere-iso-8859-1`, `confere-utf-8`, `nao-confere` ou `nao-conferido` (XML não lido). `confere-utf-8` gera o aviso `hash-epilogo-utf-8`. `nao-confere` gera o erro `hash-epilogo-divergente`.
8. **Código TUSS 38**, conferido na planilha da competência 202609, ambos vigentes e sem fim de vigência:
   - 5014 "CÓDIGO HASH INVÁLIDO. MENSAGEM PODE ESTAR CORROMPIDA" no `hash-epilogo-divergente`;
   - 5002 "NÃO FOI POSSÍVEL VALIDAR O ARQUIVO XML" em todo erro estrutural;
   - o aviso de hash em UTF-8 não tem código: o aviso não indica glosa (mesmo critério do ADR 0004).
9. **Situação e código de saída.** `sem-erros` (0) quando não há erro (avisos não contam); `com-erros` (1) com qualquer erro estrutural, de hash ou de regra; `falha-leitura` (2) com XML malformado. Nesse caso o relatório é gravado com o erro de leitura. Arquivo inacessível ou relatório que não pôde ser gravado também saem com 2, sem relatório.
10. **CLI** `tiss-auditar lote.xml [--saida relatorio.json]`, em `[project.scripts]`. Sem `--saida`, o relatório vai para a saída padrão. Os logs vão para a saída de erro.
11. **Logs** só com nome do arquivo, tamanho, contagens, situação e tempo. Nunca valor de campo nem trecho do XML. O relatório pode trazer valores no `motivo`, porque é o produto entregue ao prestador.

Alternativas descartadas:
- carimbo de data/hora num campo separado: obrigaria a ignorar o campo em toda comparação;
- agrupar só pelo número da guia: duas guias com o mesmo número virariam uma;
- erro estrutural como achado com id de regra: o XSD não é regra do catálogo, e o erro estrutural tem tipo e detalhe técnico próprios.

## Limites
- O relatório lista só guias de consulta e SP/SADT, as que o modelo extrai (ADR 0004).
- `detalhe_tecnico` repete a mensagem do lxml ou do xmlschema e pode mudar se as bibliotecas mudarem de versão. As versões estão fixadas no `pyproject.toml`.

## Testes
- `tests/golden/relatorio/`: lotes e relatórios esperados (limpo, erro de XSD, hash errado, erro de regra, hash só em UTF-8, guia repetida). `scripts/gerar_golden_relatorio.py` os regenera. O diff deve ser revisado.
- `tests/test_relatorio.py`: golden, validação contra o JSON Schema (com `jsonschema` fixado como dependência de dev), duas execuções iguais e logs sem conteúdo de guia (caplog).
- `tests/test_cli.py`: chama o executável instalado e confere as saídas 0, 1 e 2.

## Consequências
- Mudar o formato exige mudar o schema, os modelos e os golden juntos. O teste de schema e o golden pegam a divergência.
- Uma regra nova de escopo de lote precisa entrar em `REGRAS_DO_LOTE`. Se não entrar, o achado vai para a guia do campo que ela aponta.
