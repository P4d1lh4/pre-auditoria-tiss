# 0004. Regras de terminologia TUSS: consultor de vigência injetado pelo motor

Status: aceito (2026-12-01)

## Contexto
A H6 traz regras que conferem a guia contra a TUSS: o código do procedimento existe na tabela indicada em `codigoTabela` e está vigente na data do atendimento ou da execução; a tabela combina com o tipo de item; o CBO 999999 vira aviso. A vigência vem de `tuss.vigente_em(con, tabela, codigo, data)` (ADR 0002), que consulta uma conexão DuckDB carregada em cerca de 4 s.

O motor da H5 (ADR 0003) define a regra como função pura `verificar(lote)`. A vigência é dado externo ao lote. A H6 não pode mudar as regras de coerência da H5.

## Decisão
1. **Consultor de vigência como dependência explícita.** `regras.motor.ConsultorVigencia` é um `Protocol` com um método: `vigente_em(tabela, codigo, data) -> str | None`. A implementação real é `tuss.VigenciaTUSS(con)`, que delega para `tuss.vigente_em`. As regras não importam DuckDB nem `tuss.py`.
2. **A regra declara que precisa dele.** `Regra` ganhou o campo `usa_vigencia: bool = False`. Com `True`, a função é `verificar(lote, vigencia)`. Ela continua pura: o resultado depende só do lote e das respostas do consultor. As regras da H5 não mudaram (o campo tem valor padrão e elas continuam com `verificar(lote)`).
3. **O motor repassa.** `Regra.avaliar(lote, vigencia=None)` e `Registro.avaliar(lote, vigencia=None)`. Se uma regra com `usa_vigencia` é avaliada sem consultor, o motor levanta `ValueError` com o id da regra. A auditoria não pula a checagem de terminologia sem avisar.
4. **Só uma regra usa o consultor.** As outras três regras de terminologia (`tuss-tabela-procedimento`, `tuss-tabela-propria`, `cbo-executante-desconhecido`) leem só o lote e são regras comuns.

Alternativas descartadas:
- um contexto genérico passado a todas as regras: mudaria a assinatura das 9 regras da H5 sem ganho, já que só uma regra precisa de dado externo;
- consultor global ou carregado na importação do módulo: esconderia a dependência, deixaria os testes lentos (4 s em cada importação) e impediria trocar a competência;
- pular a regra quando falta consultor: um lote "sem achados" poderia ter código vencido.

## Data de referência da vigência
- Consulta: `dataAtendimento` da guia.
- SP/SADT: `dataExecucao` do item. Se ela faltar, a `dataSolicitacao` da guia. O modelo da SP/SADT não tem data de atendimento. Item sem nenhuma das duas não é conferido. No XSD a `dataExecucao` é obrigatória, então o fallback só cobre modelos montados à mão.
- O fim de vigência é inclusivo (ADR 0002). Com a carga real, 50000802 passa em 2026-12-31 e falha em 2027-01-01.

## Tabelas
Tabela 87 da TUSS 202609 e `dm_tabela` do XSD: 18 (diárias, taxas e gases), 19 (materiais e OPME), 20 (medicamentos), 22 (procedimentos e eventos em saúde), 90, 98 e 00 (tabelas próprias).

- **Limite do MVP:** o modelo só tem procedimentos (consulta e SP/SADT). As outras despesas da SP/SADT ficam fora. Por isso a regra de coerência só confere o procedimento: 22 passa; 18, 19 e 20 são erro; 90, 98 e 00 viram aviso de tabela própria, sem checagem de código. Quando as outras despesas entrarem no modelo, a regra passa a conferir taxa em 18 e medicamento em 20.
- `tuss-codigo-vigente` confere as tabelas que `tuss.py` carrega com histórico: 18, 20 e 22. A 19 não está na carga. As tabelas próprias não têm conteúdo público. O código de um procedimento em 18 ou 20 também é conferido nessa tabela. Assim, um procedimento na tabela 18 com código que não existe nela gera dois erros, um de tabela e um de código.
- A mensagem de `tuss-codigo-vigente` não separa "código inexistente na tabela" de "código fora da vigência", porque o consultor só responde se há termo vigente na data. O achado aponta o caminho XML de `codigoProcedimento` e cita o caminho da data de referência.

## CBO 999999
O XSD já confere se o CBO pertence ao domínio (`dm_CBOS`, que inclui 999999). A regra não repete essa checagem. Na tabela 24 da TUSS, 999999 é "CBO do prestador solicitante desconhecido ou não informado". O manual (p. 321 do PDF) diz que o código só serve quando o executante não consegue o CBO do solicitante. Por isso a regra olha só o executante: na consulta, o profissional executante da guia; na SP/SADT, cada profissional da equipe de cada procedimento. O solicitante com 999999 não gera achado.

## Regras desta versão e código de glosa
| Id | Severidade | TUSS 38 | Fonte |
|---|---|---|---|
| `tuss-codigo-vigente` | erro | 1801 PROCEDIMENTO INVÁLIDO | TUSS 202609 tabelas 18, 20, 22; manual pp. 183, 473 |
| `tuss-tabela-procedimento` | erro | 3150 CÓDIGO DA TABELA INVÁLIDO | TUSS 202609 tabela 87; manual pp. 183, 473 |
| `tuss-tabela-propria` | aviso | — | TUSS 202609 tabela 87; manual pp. 183, 473 |
| `cbo-executante-desconhecido` | aviso | — | TUSS 202609 tabela 24; manual pp. 185, 321, 472 |

Códigos avaliados e deixados de fora:
- 3219 (CÓDIGO DO PROCEDIMENTO/ITEM ASSISTENCIAL PREENCHIDO INCORRETAMENTE) também serviria para código inexistente, mas não cobre código existente fora da vigência; 1801 cobre os dois casos;
- 3218 trata de código não identificado para autorização, faturamento ou glosa no documento enviado, não de vigência;
- 1213 (CBO (ESPECIALIDADE) INVÁLIDO): 999999 é valor válido do domínio, e a regra é aviso;
- tabela própria não tem código de glosa: o aviso não indica erro.

## Testes
- Cada regra tem `tests/regras/test_<módulo>.py` com `test_passa*` e `test_falha*`.
- Os testes de regra usam `VigenciaEmMemoria` (`tests/regras/conftest.py`), um consultor falso em memória.
- A carga real da TUSS fica em `tests/conftest.py`, com escopo de sessão, e é feita uma vez por execução do pytest. `tests/test_tuss.py` e os testes de regra usam a mesma carga. Com ela, `test_tuss_codigo_vigente.py` confere 50000802 em 2026-12-31 (passa) e em 2027-01-01 (falha), e um código inexistente na tabela 22 (erro com o caminho de `codigoProcedimento`). `test_motor.py` avalia as amostras válidas com o registro inteiro e a carga real.

## Consequências
- Quem chama o motor precisa carregar a TUSS e passar `VigenciaTUSS(con)` a `Registro.avaliar`. Sem isso, a avaliação do registro padrão falha.
- Uma regra nova que precise de dado externo segue o mesmo caminho: declarar `usa_vigencia` ou, se a dependência for outra, ganhar um protocolo próprio num ADR novo.
