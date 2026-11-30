# 0001. lxml para ler o lote, xmlschema para validar contra o XSD do TISS 4.03.00

Status: aceito (2026-11-30)

## Contexto
A primeira etapa do pipeline valida o lote contra o XSD oficial da ANS. O XSD vem do componente de Comunicação 04.03.00 (raiz `tissV4_03_00.xsd`). Ele inclui `tissSimpleTypes`, `tissComplexTypes` e `tissGuias` e importa o `xmldsig-core-schema.xsd`. Os arquivos estão em ISO-8859-1 e seguem o XSD 1.0.

O relatório precisa mostrar **todos** os erros de cada guia, cada um com o caminho no XML e a linha. Se ele mostrar só o primeiro, o faturista corrige, reenvia e só então descobre o próximo. Isso é justamente a glosa em série que o projeto quer evitar.

## Opções avaliadas (2026-11-30, Python 3.13.7, Windows 11)
Script: `spike/comparar.py`. Amostras sintéticas de guia de consulta: `spike/gerar_amostras.py`. XSD: `fontes-ans/xsd-4.03.00/`.

Nas duas colunas, o XML é lido pelo `lxml`. O `xmlschema` valida a árvore do `lxml`, e é assim que ele consegue informar a linha (`sourceline`). Se receber o caminho do arquivo, ele usa o ElementTree da biblioteca padrão e não informa a linha.

| | `lxml` 6.2.1 (libxml2 2.11.9) | `xmlschema` 4.3.2 |
|---|---|---|
| Licença | BSD-3-Clause | MIT |
| Carrega o XSD raiz com includes e import local | sim, 0,01–0,06 s | sim, 0,7–1,5 s |
| Leitura + validação de 1 guia (mediana de 30) | ~0,2 ms | ~1,3 ms |
| Caminho e linha do erro | sim | sim |
| **Continua depois de um erro de estrutura** | **não** | **sim** |
| Mensagem | longa, com namespace completo | curta |
| XSD 1.1 | não | sim (não usado) |

Resultado nas 9 amostras:

| Amostra | `lxml` | `xmlschema` |
|---|---|---|
| válida; CBO 999999 (aceito pelo enum) | válido | válido |
| CBO fora do enum; tabela fora do `dm_tabela`; valor com 3 casas; data 30/02 | 1 erro cada | 1 erro cada |
| 4 erros de valor na mesma guia | 4 | 4 |
| elemento obrigatório faltando no fim de um grupo (`CNES`) + valor inválido | 2 | 2 |
| **elemento obrigatório faltando no meio da sequência (`indicacaoAcidente`) + valor inválido** | **1** (o valor inválido não aparece) | **2** |

No último caso, o libxml2 vê `dadosAtendimento` fora de ordem e não valida mais nada dentro dele. O `xmlschema` relata os dois erros, mas aponta o erro de estrutura na linha do elemento pai (`guiaConsulta`), não na do filho fora de ordem. O caminho continua correto.

Os tempos são de uma máquina, com uma guia por lote. Servem para comparar as bibliotecas; não são o número de desempenho do projeto.

## Decisão
- **Leitura:** `lxml`, com o parser `XMLParser(resolve_entities=False, no_network=True, load_dtd=False)`. O XML é lido como bytes, para o parser respeitar o `encoding="ISO-8859-1"` da declaração.
- **Validação:** `xmlschema.XMLSchema` sobre a árvore do `lxml`, com `iter_errors` para coletar todos os erros.
- O esquema é carregado **uma vez** por processo, a partir do mesmo ponto único que fixa a versão do TISS.
- Cada erro vira um item do relatório com linha, caminho e uma mensagem **reescrita em português**. A mensagem original vai num campo à parte, para depuração.
- A mesma árvore do `lxml` alimenta a extração para o modelo interno tipado.

## Por que não só `lxml`
- Ele é cerca de 6 vezes mais rápido, mas esconde erros depois de um erro de estrutura. Para o objetivo do projeto, mostrar tudo o que seria glosado de uma vez, isso pesa mais que a velocidade.
- A diferença de tempo é pequena em números absolutos: pela medição com uma guia, 1.000 guias levariam pouco mais de 1 s com `xmlschema`. **Esse número é estimado, não medido.** O teste de desempenho do projeto (10 lotes de 100) vai medir de verdade.

## Riscos
- **Entidade externa:** no `lxml` 6.2.1 o parser padrão já recusa entidade externa. Só `resolve_entities=True` leu o arquivo local no teste. Mesmo assim, o parser do projeto declara as opções seguras de forma explícita, para não depender do padrão de uma versão. Um teste com um XML que tenta ler um arquivo local precisa continuar falhando.
- As mensagens das bibliotecas mudam entre versões. Os golden files do relatório comparam só o código da regra, a linha e o caminho, nunca o texto original.
- No erro de estrutura, a linha informada é a do elemento pai. O relatório usa o caminho como referência principal e a linha como apoio.
- Duas bibliotecas de XML em vez de uma. O `xmlschema` é Python puro e depende só do `elementpath`.
- Se a carga de 0,7–1,5 s do esquema incomodar na CLI, dá para guardar o esquema já carregado em disco. Não vale a pena enquanto não for medido como problema.

## Consequências
- O relatório estrutural mostra todos os erros de cada guia, com caminho e linha.
- Fronteira com as regras de negócio: o XSD já confere CBO (enum `dm_CBOS`), tabela do procedimento (`dm_tabela`), datas, decimais e campos obrigatórios. Existência e vigência do código TUSS do procedimento ficam com as regras.
- A comparação pode ser refeita com `spike/comparar.py` quando sair uma versão nova do TISS ou das bibliotecas.
