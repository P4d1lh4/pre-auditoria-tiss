# 0002. Vigência da TUSS: foto 202609 mais histórico da ANS, em DuckDB (SCD tipo 2)

Status: aceito (2026-11-30)

## Contexto
Uma guia é auditada contra a TUSS vigente **na data do atendimento**, não contra a versão atual. A foto 202609 (`fontes-ans/tuss-202609/tuss_*.xlsx`) traz um retrato e tem dois furos, já apontados no briefing (seção "Tabelas TUSS (versão 202609)"):

- ela não traz o fim de vigência dos termos "Inativado por alteração". O código 40103072 (tabela 22) aparece uma vez só, com o termo novo e início em 2026-10-01; o termo antigo, vigente até 2026-09-30, só existe no histórico;
- um código pode mudar de texto e manter o número. Por isso a chave não pode ser só (tabela, código).

O histórico completo está no zip de arquivos auxiliares da ANS (188 MB, fora do Git; SHA-256 em `fontes-ans/FONTES.md`): um `.txt` por competência, de 201305 a 202609, 60 competências.

## Decisão
1. **Extração** (`scripts/extrair_historico_tuss.py`). O script lê os `.txt` direto do zip, sem extrair em disco. Formato verificado: separado por tabulação, cp1252, registros terminados em `\r\n`, 9 colunas. Termos entre aspas podem ter quebra de linha (202609, 201311), por isso o parser é o `csv` com `delimiter="\t"`. Um arquivo não é cp1252 válido (byte 0x8f); para ele o script usa latin-1. O script guarda só as tabelas 18, 20, 22, 24 e 38, converte as datas para ISO, normaliza a ação ("alterado", "Inativado por Alteração", "incluido" passam à forma canônica) e ordena as linhas. Saída: `fontes-ans/tuss-historico/historico_tuss.csv`, UTF-8, `\n`, 70.405 linhas, 5,1 MB. Como fica abaixo de 20 MB, o CSV é versionado sem compactação. O `.gitattributes` marca o arquivo como `-text`, para o `core.autocrlf` não trocar o `\n`.
2. **Carga** (`src/tiss_auditoria/tuss.py`, `carregar`). Tabela `tuss_vigencia` com chave primária (tabela, código, início de vigência), SCD tipo 2. A carga faz `CREATE OR REPLACE`, então é idempotente. Para cada chave, a foto vence; na falta dela, vence a competência mais recente do histórico (e, dentro da competência, a linha que tem fim de vigência).
3. **Fim ausente** (coluna `fim_inferido = true`): se existe versão posterior do mesmo código, o fim é a véspera do início dela. Se não existe versão posterior e o código não está na foto, o fim é a véspera do primeiro dia da competência da foto (a foto lista tudo o que está vigente nela).
4. **Fim de vigência inclusivo**: `vigente_em(con, tabela, codigo, data)` devolve o termo com `inicio <= data <= fim` (ou fim nulo), e `None` quando não acha. 50000802 e 50001043 (fim 2026-12-31) estão vigentes em 2026-12-31 e não em 2027-01-01.

## Competência a partir da qual a carga é confiável: 201512
A carga usa o histórico a partir da competência **201512** (`COMPETENCIA_MINIMA_HISTORICO`). As competências 201305, 201311 e 201405 continuam no CSV, mas ficam fora da carga. Com elas, a carga gerava 799 versões abertas que contradiziam a foto. Por exemplo, 547 códigos da tabela 20 apareciam com início 2014-05-26 e, na foto, com outro início, e o 40808203 aparecia com texto em caixa alta e outro início. Também apareciam 280 pares de versões sobrepostas. Sem elas: zero versões abertas fora da foto, zero sobreposições, zero conflitos com a foto (medido com a carga de 2026-11-30; os testes de sobreposição e de chave única cobrem isso).

Consequência: para datas anteriores a 2015-12, o termo vem das versões com início antigo que sobreviveram na foto ou no histórico a partir de 201512. Alterações de texto feitas antes de 201512 podem não aparecer. A resposta para datas a partir de 2015-12-01 é confiável dentro do que a ANS publicou.

Outras perdas conhecidas: 6 linhas de 202411 vêm com as colunas deslocadas e sem início de vigência; ficam no CSV e são descartadas na carga.

## Reprodução
```
.venv/Scripts/python scripts/extrair_historico_tuss.py fontes-ans/brutos/Padrao_TISS_arquivos_auxiliares_202609.zip
sha256sum fontes-ans/tuss-historico/historico_tuss.csv
# f35ebe1202f36c43a942be85c9941c13663a48a9cef63e640f14ca946aeac865
```
O teste `tests/test_tuss.py::test_script_reproduz_o_csv_versionado_byte_a_byte` roda o script e compara a saída byte a byte com o CSV versionado. O teste é pulado quando o zip não está em `fontes-ans/brutos/`.

## Consequências
- A carga leva cerca de 4 s (a maior parte é o openpyxl lendo a foto). A foto entra no DuckDB por `unnest` de listas por coluna; com `executemany`, levava 45 s.
- Trocar de competência: baixar o novo zip, rodar o script, trocar `COMPETENCIA_TUSS` em `versao.py` e a foto em `fontes-ans/tuss-<competência>/`.
- A tabela 19 (OPME) fica fora, como na foto.
