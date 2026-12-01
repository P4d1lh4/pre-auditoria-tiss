# pre-auditoria-tiss

Pré-auditoria de lotes de guias TISS em XML, antes do envio à operadora. Para cada guia, o relatório diz o que seria recusado, por quê e como corrigir.

Os números deste README vêm de scripts do repositório. Ao lado de cada número está o comando que o reproduz. Os dados de exemplo são 100% sintéticos.

## O problema

Glosa é receita perdida para hospitais e clínicas: a operadora deixa de pagar uma guia, um item ou o lote inteiro. Parte da glosa vem de erro de preenchimento que dava para pegar antes do envio. Exemplos: um campo fora do esquema, um código TUSS fora de vigência na data do atendimento, um total que não bate com a soma dos itens, um hash do epílogo errado. No hash, o manual da ANS diz que o erro faz o arquivo inteiro ser rejeitado.

Se o prestador só descobre um erro por vez, ele corrige, reenvia e descobre o próximo. Este projeto mostra todos os erros que consegue achar de uma vez, cada um com o caminho no XML, a linha, o motivo, a correção sugerida e, quando existe, o código de glosa da tabela TUSS 38.

## Escopo e limites

### O que o projeto cobre

- **Validação estrutural** contra o XSD oficial da ANS, com todos os erros do lote (não só o primeiro) e mensagem em português.
- **Hash do epílogo**: cálculo e conferência (veja o limite abaixo).
- **Guias de consulta e de SP/SADT**, extraídas para um modelo interno tipado. As regras leem esse modelo, nunca o XML.
- **Regras de coerência da guia**: datas em ordem, quantidade positiva, valor do item, somas da guia, número de guia repetido no mesmo lote e campos que o manual marca como condicionados. Lista e fontes nos ADRs [0003](docs/adr/0003-motor-de-regras.md) e [0004](docs/adr/0004-regras-de-terminologia-tuss.md).
- **Regras de terminologia TUSS**: o código do procedimento existe na tabela indicada e está vigente na data do atendimento ou da execução; a tabela combina com o tipo de item; CBO 999999 no executante vira aviso.
- **Vigência da TUSS como histórico**, em DuckDB: um código vale ou não na data do atendimento, não na data de hoje.
- **Relatório JSON estável** (mesmo lote, mesmos bytes), descrito em [`docs/relatorio.schema.json`](docs/relatorio.schema.json), e a CLI `tiss-auditar`.

### O que o projeto não cobre

- **Regras de contrato.** As regras de glosa de cada contrato entre operadora e prestador são privadas. O projeto cobre só o que é público e padronizado. **Ele não promete eliminar glosa.**
- **Outros tipos de guia**: internação, honorários, odontologia e anexo de outras despesas ficam fora. Na SP/SADT, as outras despesas (taxas, materiais, medicamentos) também não são extraídas.
- **Rol de Procedimentos e Diretrizes de Utilização (DUT)**: não há checagem de cobertura.
- **Guia duplicada entre lotes**: o projeto só acha número de guia repetido dentro do mesmo lote.
- **Tabela TUSS 19 (materiais e OPME)**: não é carregada.
- **Vigência antes de 2015-12**: a carga usa o histórico da ANS a partir da competência 201512 (`grep -n COMPETENCIA_MINIMA_HISTORICO src/tiss_auditoria/tuss.py`). Com as competências anteriores, a carga contradizia a foto atual. Para datas a partir de 2015-12-01, a resposta é confiável dentro do que a ANS publicou. Detalhes no [ADR 0002](docs/adr/0002-vigencia-tuss.md).
- **Restrição clínica** (sexo, idade): nenhuma regra desse tipo.
- **API HTTP e tela**: só a CLI e o relatório JSON.

### O limite do hash do epílogo

- **A regra vem do manual.** O Componente Organizacional da ANS (seção "HASH MD-5") manda calcular o MD5, em hexadecimal, do conteúdo das tags, concatenado da esquerda para a direita, sem nomes de elementos nem de atributos, em ISO-8859-1.
- **O escopo veio da prática observada.** O manual não diz se o cabeçalho entra, se o espaço entre tags entra nem se o hash vai em maiúsculas ou minúsculas, e a ANS não publica exemplo. Esses pontos foram decididos recalculando o hash de XML TISS públicos do GitHub (`spike/investigar_hash.py`, executado em 2026-11-30; precisa do `gh` autenticado, e o resultado depende do que a busca do GitHub devolve no dia). A decisão: entra o texto de todo elemento folha, do cabeçalho até o fim do corpo; espaço entre tags e comentários XML não entram; a conferência ignora a caixa.
- **ISO-8859-1 ou UTF-8 diverge entre as fontes.** O manual manda ISO-8859-1. Alguns arquivos públicos só batem em UTF-8. O projeto gera em ISO-8859-1. Na conferência, aceita os dois e informa qual bateu: hash que só confere em UTF-8 vira **aviso**, não erro.
- **Isso mede os geradores em uso, não o que cada operadora aceita.** Os arquivos públicos não provam que foram aceitos. Quando houver um lote aceito por uma operadora, a regra deve ser conferida com ele.

Detalhes: seção "Hash do epílogo" do briefing do projeto e `src/tiss_auditoria/hash_epilogo.py`.

## Versão

| Padrão | Versão | Onde está |
|---|---|---|
| TISS (XSD do componente de Comunicação) | 4.03.00 | `fontes-ans/xsd-4.03.00/` |
| TUSS (Representação de Conceitos) | 202609 | `fontes-ans/tuss-202609/` e `fontes-ans/tuss-historico/` |

As duas versões mudam num ponto só, `src/tiss_auditoria/versao.py`. Para conferir:

```
.venv/Scripts/python -c "from tiss_auditoria.versao import VERSAO_TISS, COMPETENCIA_TUSS; print(VERSAO_TISS, COMPETENCIA_TUSS)"
```

A origem de cada arquivo da ANS, com URL e soma SHA-256, está em [`fontes-ans/FONTES.md`](fontes-ans/FONTES.md).

## Arquitetura

```mermaid
flowchart LR
    A[Lote XML] --> B[Validação XSD]
    B --> C[Hash do epílogo]
    C --> D[Extração para o modelo tipado]
    D --> E[Motor de regras]
    T[(TUSS com vigência em DuckDB)] --> E
    E --> F[Relatório JSON]
```

- Se o XSD falhar, o relatório traz os erros estruturais e as regras não rodam. O hash é conferido mesmo assim.
- A TUSS só é carregada quando as regras vão rodar.
- Cada regra é um módulo em `src/tiss_auditoria/regras/catalogo/`, com id estável, severidade, campo, mensagem, correção sugerida, fonte pública e, quando existe, o código de glosa da TUSS 38. Para adicionar uma regra, basta criar o módulo e o teste; o motor não muda.
- O pipeline está em `src/tiss_auditoria/pipeline.py`.

## Decisões

| ADR | Decisão |
|---|---|
| [0001](docs/adr/0001-validador-xsd.md) | `lxml` lê o lote com parser seguro; `xmlschema` valida a árvore do `lxml` e continua depois de um erro de estrutura. |
| [0002](docs/adr/0002-vigencia-tuss.md) | Vigência da TUSS: foto da competência mais o histórico da ANS, em DuckDB, com chave (tabela, código, início de vigência). Carga idempotente. |
| [0003](docs/adr/0003-motor-de-regras.md) | Motor de regras: um módulo por regra, descoberto pelo pacote; o achado aponta o caminho XML. |
| [0004](docs/adr/0004-regras-de-terminologia-tuss.md) | Regras de terminologia TUSS recebem um consultor de vigência injetado pelo motor. |
| [0005](docs/adr/0005-relatorio-json-e-cli.md) | Relatório JSON estável, situação e código de saída da CLI `tiss-auditar`. |

## Como rodar

Requisitos: Python 3.13. Os comandos abaixo são para Windows com Git Bash. Em Linux ou macOS, troque `.venv/Scripts/` por `.venv/bin/`.

```
python -m venv .venv
.venv/Scripts/python -m pip install -e ".[dev]"
```

Auditar um lote:

```
.venv/Scripts/tiss-auditar tests/golden/relatorio/erro_regra.xml --saida relatorio.json
```

Códigos de saída: 0 sem erros (avisos não contam), 1 com erros, 2 quando o lote não pôde ser lido. Sem `--saida`, o relatório vai para a saída padrão.

Gerar lotes sintéticos com erros injetados:

```
.venv/Scripts/python scripts/gerar_lotes.py --saida saida/lotes-sinteticos
```

Verificações (as mesmas do CI em `.github/workflows/ci.yml`):

```
.venv/Scripts/python -m ruff check src tests scripts
.venv/Scripts/python -m pytest -q
.venv/Scripts/python scripts/validar_exemplos.py tests/fixtures/valido.xml tests/fixtures/spsadt_valido.xml tests/golden/relatorio/limpo.xml
.venv/Scripts/python scripts/medir_deteccao.py
```

O teste que reproduz o CSV do histórico da TUSS precisa do zip de arquivos auxiliares da ANS em `fontes-ans/brutos/` (fora do Git; veja `fontes-ans/FONTES.md`). Sem o zip, o teste é pulado.

## Resultados

### Detecção dos erros injetados

Comando: `.venv/Scripts/python scripts/medir_deteccao.py` (parâmetros padrão: semente 2026, 5 lotes por tipo de guia, 40 guias por lote, taxa de erro 0,3).

| Medida | Resultado |
|---|---|
| Lotes e guias | 14 lotes, 404 guias (280 limpas, 124 com erro injetado) |
| Taxa de detecção dos erros injetados | 124/124 = 100,0% |
| Taxa de falso positivo nas guias limpas | 0/280 = 0,0% |

O script também imprime o resultado por regra. Um erro conta como detectado quando o relatório traz um achado da regra esperada na guia do erro. Falso positivo é guia limpa com achado de severidade erro. O script sai com código 1 se algum erro injetado não for achado ou se houver qualquer falso positivo, e o CI usa esse código.

**Dado sintético mede a implementação, não o mundo real.** O gerador injeta os erros que as regras foram feitas para achar. As taxas mostram que cada regra acha o erro dela e não acusa guia limpa. Elas não dizem quanta glosa o projeto evitaria em lotes reais.

### Desempenho

Comando: `.venv/Scripts/python scripts/desempenho.py`.

O XSD aceita no máximo 100 guias de cada tipo por lote (`grep -n 'maxOccurs="100"' fontes-ans/xsd-4.03.00/tissGuiasV4_03_00.xsd`). Por isso as 1.000 guias são 10 lotes de 100: 5 de consulta e 5 de SP/SADT, gerados pelo mesmo gerador sintético. O pipeline roda em processo. A carga da TUSS e a do esquema XSD são feitas uma vez e medidas à parte.

| Medida | Faixa observada em 11 execuções em 2026-12-01 |
|---|---|
| Lotes e guias | 10 lotes, 1000 guias (igual em todas) |
| Tempo total do pipeline | 7,45 s a 15,65 s |
| Tempo por guia | 7,45 ms a 15,65 ms |
| Carga da TUSS em DuckDB (uma vez, fora do total) | 3,67 s a 15,58 s |
| Carga do esquema XSD (uma vez, fora do total) | 0,63 s a 2,07 s |

Máquina: Windows 11, Python 3.13.7. A carga da máquina muda o tempo, e outra execução pode cair fora dessa faixa. O que é estável é a ordem de grandeza, cerca de 10 ms por guia, e o número de lotes e de guias.
