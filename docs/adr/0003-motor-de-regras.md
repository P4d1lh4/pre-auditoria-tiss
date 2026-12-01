# 0003. Motor de regras: um módulo por regra, descoberto pelo pacote, achado com caminho XML

Status: aceito (2026-12-01)

## Contexto
Depois do XSD (ADR 0001) e da extração para o modelo interno (`modelo.py`), o pipeline confere a coerência da guia: datas, quantidades, valores, números repetidos e campos que o manual marca como condicionados e o XSD deixa opcionais. O CLAUDE.md do projeto exige, para cada regra, id estável, severidade, campo, mensagem, correção sugerida, fonte pública e dois testes (um que passa e um que falha). Código de glosa só da tabela TUSS 38 e só quando existe nela. As regras não leem XML.

O catálogo vai crescer nas próximas histórias. Adicionar uma regra não pode exigir mudança no motor.

## Decisão
1. **Uma regra por módulo** em `src/tiss_auditoria/regras/catalogo/`. Cada módulo define `REGRA = Regra(...)` (`regras/motor.py`): `id`, `severidade` (`erro` ou `aviso`), `campo` (elementos XML conferidos), `mensagem`, `correcao`, `fonte` (documento público, com página do PDF quando é o manual), `codigo_glosa` (TUSS 38 ou `None`) e `verificar`.
2. **Função pura.** `verificar(lote: Lote)` devolve um iterável de `Ocorrencia(campo, detalhe)`. `Regra.avaliar(lote)` junta os metadados e devolve a tupla de `Achado`. A função não monta o achado inteiro, para não repetir metadados nem depender do objeto `REGRA` que ainda está sendo definido no mesmo módulo.
3. **Achado** (pydantic, imutável): `regra_id`, `severidade`, `campo`, `mensagem`, `correcao`, `fonte`, `codigo_glosa`. `campo` é o caminho XML do `Campo` envolvido (o mesmo `getpath` do lxml usado na extração). Quando a regra cobra um campo condicionado ausente, o caminho é o do elemento que deveria existir, montado a partir do irmão (`apoio.irmao`). `mensagem` é a da regra seguida do detalhe do caso (valores informados e esperados).
4. **Registro** imutável (`Registro`, dataclass frozen com tupla de regras). `Registro.com(*regras)` devolve um registro novo e recusa id repetido ou fora do padrão `minúsculas-com-hífen`. `descobrir(pacote)` importa cada módulo do pacote em ordem alfabética e registra o `REGRA` dele; módulo sem `REGRA` é erro. `registro_padrao()` é `descobrir(catalogo)`. Para adicionar uma regra, basta criar o módulo e o arquivo de teste. Um teste registra uma regra falsa com `com`, e outro descobre uma regra num pacote temporário. Nenhum dos dois edita o motor.
5. **Escopo do lote.** Toda regra recebe o `Lote` inteiro. Isso cobre regras de guia e de lote (número de guia repetido) com a mesma assinatura.
6. **Sem lxml.** Nenhum módulo de `regras/` importa lxml (teste por AST em `tests/regras/test_motor.py`).

## Tolerância de arredondamento
- `valor_item.TOLERANCIA_ARREDONDAMENTO = R$ 0,01`. O manual define o valor total do procedimento como quantidade x valor unitário x fator de redução/acréscimo (p. 184 do PDF). Unitário e fator têm 2 casas, então o produto tem até 4, e o XML aceita só 2. Arredondar para o centavo mais próximo erra no máximo R$ 0,005. Truncar erra menos de R$ 0,01. Um centavo cobre os dois modos. Diferença maior que isso é erro.
- `apoio.TOLERANCIA_SOMA = R$ 0,00`, nas regras de soma (total da guia e total de procedimentos). Somar valores que já têm 2 casas não arredonda, então qualquer diferença é erro de soma.
- As duas constantes aparecem na mensagem do achado.

O fator de redução/acréscimo (`reducaoAcrescimo`, obrigatório no XSD da SP/SADT) entrou no modelo por causa dessa regra. Sem ele, um procedimento com fator 0,70 daria falso positivo.

## Regras desta versão e código de glosa
| Id | Severidade | TUSS 38 | Fonte (página do PDF de Conteúdo e Estrutura 202511) |
|---|---|---|---|
| `data-solicitacao-ate-execucao` | erro | — | 181, 183 |
| `quantidade-positiva` | erro | 1806 QUANTIDADE DE PROCEDIMENTO DEVE SER MAIOR QUE ZERO | 183 |
| `valor-item-quantidade-unitario` | erro | — | 184 |
| `valor-total-guia-soma-itens` | erro | 5042 VALOR INFORMADO DA GUIA DIFERENTE DO SOMATÓRIO DO VALOR INFORMADO DOS ITENS | 185, 186, 531 |
| `valor-procedimentos-soma-itens` | erro | 5042 | 185 |
| `guia-repetida-no-lote` | erro | — | 179 |
| `sadt-tipo-consulta-condicionado` | erro | — | 182, 526 |
| `sadt-hora-urgencia-condicionado` | erro | — | 183, 527 |
| `sadt-valor-procedimentos-condicionado` | erro | — | 185, 530 |

Códigos avaliados e deixados de fora porque a descrição não corresponde à regra:
- 1805 (VALOR TOTAL DO PROCEDIMENTO DIFERENTE DO VALOR PROCESSADO) fala do valor que a operadora processou, não do produto informado;
- 1323 (DATA PREENCHIDA INCORRETAMENTE) é genérico demais;
- 1814 trata da data de autorização, não da data de solicitação;
- 1308 (GUIA JÁ APRESENTADA) trata de reapresentação, não de repetição dentro do mesmo lote;
- 3209 trata de cobrança de procedimento em duplicidade, não de número de guia.

O teste `test_regra_tem_metadados_e_glosa_da_tabela_38` lê a aba `Tab 38` de `fontes-ans/tuss-202609/tuss_demais.xlsx` e falha se o código citado não existir lá.

## Campos condicionados
Só entram campos que atendem a três condições: o XSD os deixa opcionais (`minOccurs="0"`), o manual os marca como "Condicionado", e a condição se decide com dados da própria guia. Ficaram três, todos da SP/SADT:
- `tipoConsulta`, quando `tipoAtendimento` = 04 (Consulta, tabela de domínio 50);
- `horaInicial` e `horaFinal` de cada procedimento, quando `caraterAtendimento` = 2 (Urgência/Emergência, tabela de domínio 23);
- `valorProcedimentos`, quando a guia tem procedimento executado.

Ficaram de fora porque a condição depende de dado externo ou de fato que a guia não registra:
- senha, data de autorização, validade da senha e número da guia na operadora (dependem de autorização da operadora);
- validade da carteira (só na contingência em papel);
- nome social (só a pedido do beneficiário);
- nome do profissional (depende de o contratado ser pessoa jurídica);
- indicação clínica (depende do tipo de procedimento e de diretriz de utilização);
- via de acesso e técnica (dependem de o procedimento ser cirúrgico, dado da TUSS fora do modelo);
- grau de participação e dados da equipe (dependem de haver honorário);
- motivo de encerramento (só em óbito);
- data de procedimentos seriados;
- totais de taxas, materiais, medicamentos, OPME e gases (dependem das outras despesas, que o modelo ainda não extrai).

Na guia de consulta, nenhum campo condicionado se decide sem dado externo. Por isso nenhuma regra desse tipo cobre a consulta.

## Consequências
- O modelo ganhou campos que as regras usam: no `Item`, `fator_reducao_acrescimo`, `hora_inicial` e `hora_final`; na `GuiaSPSADT`, `carater_atendimento`, `tipo_atendimento`, `tipo_consulta`, `valor_procedimentos` e `valor_outras_parcelas`. Os goldens de extração só ganharam chaves; nenhum valor antigo mudou.
- Na consulta, quantidade, unitário, fator, data e horas de execução do item são `None`. As regras pulam o item nesse caso, sem falso positivo.
- A ordem dos achados segue a ordem alfabética dos módulos e, dentro de cada regra, a ordem do documento.
- `tests/regras/test_motor.py` exige, para cada regra, `tests/regras/test_<módulo>.py` com uma função `test_passa*` e uma `test_falha*`.
- Adendo (H6): regras que dependem da vigência da TUSS recebem um consultor de vigência pelo motor (`usa_vigencia`, `Registro.avaliar(lote, vigencia)`). As regras desta tabela não mudaram. Ver ADR 0004.
