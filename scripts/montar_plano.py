"""Gera docs/acompanhamento.xlsx com as histórias do MVP (uso único; o plano vive na planilha)."""
import sys

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font

HISTORIAS = [
    (
        "H1",
        "Esqueleto do projeto, Git e CI mínimo",
        "Transformar a pasta em projeto Python 3.13 com src/tiss_auditoria, no molde do "
        "../motor-hl7-fhir (pyproject com setuptools, ruff line-length 100, pytest em tests/). "
        "Dependências fixas: lxml, xmlschema, openpyxl, duckdb, pydantic. Criar .venv com as "
        "dependências de dev. git init na pasta, com .gitignore que exclua .venv, caches, "
        "fontes-ans/manuais/*.pdf e fontes-ans/brutos/ (ver fontes-ans/FONTES.md). Mover o código "
        "de spike/hash_epilogo.py para src/tiss_auditoria/hash_epilogo.py sem mudar a regra; "
        "spike/ fica como registro histórico. Um módulo src/tiss_auditoria/versao.py é o ponto "
        "único da versão (TISS 4.03.00, caminho do XSD raiz, competência TUSS 202609).",
        "1) git log mostra o primeiro commit com pyproject.toml, .gitignore, CLAUDE.md, "
        "fontes-ans/ (sem PDFs e sem brutos/), docs/ e spike/. "
        "2) git check-ignore lista fontes-ans/manuais/componente_organizacional_202609.pdf e "
        "fontes-ans/brutos/Padrao_TISS_arquivos_auxiliares_202609.zip. "
        "3) tests/test_hash_epilogo.py cobre: as amostras de spike/amostras conferem em ISO-8859-1; "
        "hash alterado devolve None; um XML com acento cujo hash foi feito em UTF-8 devolve UTF_8; "
        "comentário XML não entra no cálculo; maiúsculas no hash informado são aceitas. "
        "4) versao.py é o único lugar em src/ com '4.03.00' (teste). "
        "5) .github/workflows/ci.yml roda ruff e pytest em Python 3.13. "
        "6) ruff e pytest passam.",
        None,
    ),
    (
        "H2",
        "Validação XSD com relatório de erros estruturais",
        "Módulo src/tiss_auditoria/validacao_xsd.py conforme docs/adr/0001-validador-xsd.md: ler "
        "bytes com o parser seguro do lxml, validar a árvore com xmlschema.XMLSchema carregado uma "
        "vez a partir de versao.py, devolver todos os erros com linha (sourceline), caminho (path), "
        "mensagem em português e a mensagem original em campo separado. XML malformado vira um erro "
        "de leitura, não exceção não tratada. Copiar as amostras de spike/amostras para "
        "tests/fixtures/ e usar como casos de teste.",
        "1) Valida as 9 amostras de tests/fixtures com o mesmo número de erros que "
        "spike/comparar.py mostra para o xmlschema (valido=0, varios_erros=4, "
        "estrutura_e_valor=2). 2) Cada erro tem linha, caminho, mensagem em português e mensagem "
        "original. 3) Teste de entidade externa: um XML que tenta ler um arquivo local não traz o "
        "conteúdo do arquivo. 4) XML malformado devolve um erro de leitura com linha. 5) O esquema "
        "é carregado uma vez por processo (teste). 6) ruff e pytest passam.",
        "H1",
    ),
    (
        "H3",
        "Modelo interno tipado de consulta e SP/SADT",
        "Modelos Pydantic imutáveis (frozen) para lote, guia de consulta e guia SP/SADT, com os "
        "campos que as regras do briefing usam: número da guia do prestador, registro ANS, carteira, "
        "datas (solicitação e execução/atendimento), profissional executante (conselho, UF, CBO), "
        "itens (tabela, código, quantidade, valor unitário e total) e valor total da guia. Extração "
        "em src/tiss_auditoria/extracao.py a partir da árvore lxml já validada, guardando o caminho "
        "XML de cada campo para o relatório. Criar uma amostra sintética de SP/SADT válida contra o "
        "XSD 4.03.00 (ctm_sp-sadtGuia em fontes-ans/xsd-4.03.00/tissGuiasV4_03_00.xsd), com pelo "
        "menos 3 procedimentos e hash calculado por hash_epilogo.",
        "1) tests/fixtures tem um lote SP/SADT sintético que valida sem erros no XSD e tem hash "
        "conferido (teste). 2) tests/golden/extracao/ tem o JSON esperado do modelo para o lote de "
        "consulta e o de SP/SADT, e o teste compara. 3) Cada campo do modelo guarda o caminho XML de "
        "origem. 4) Os modelos são frozen (teste que tenta alterar falha). 5) ruff e pytest passam.",
        "H2",
    ),
    (
        "H4",
        "Carga da TUSS com histórico de vigência (DuckDB)",
        "Script scripts/extrair_historico_tuss.py lê "
        "fontes-ans/brutos/Padrao_TISS_arquivos_auxiliares_202609.zip (caminho por argumento) e "
        "grava em fontes-ans/tuss-historico/ um CSV compacto só das tabelas 18, 20, 22, 24 e 38, com "
        "todas as competências de 201305 a 202609. Módulo src/tiss_auditoria/tuss.py carrega no "
        "DuckDB a foto 202609 (fontes-ans/tuss-202609/) mais o histórico, numa tabela com chave "
        "(tabela, código, início de vigência), SCD tipo 2. Consulta: vigente_em(tabela, codigo, data) "
        "devolve o termo ou None. O desenho precisa respeitar os achados do briefing, seção 'Tabelas "
        "TUSS (versão 202609)': a foto não traz o fim de vigência dos termos 'Inativado por "
        "alteração', e um código pode mudar de texto mantendo o número. Registrar a decisão no ADR "
        "0002, dizendo de qual competência em diante a carga é confiável.",
        "1) O CSV extraído é versionado e o script o reproduz byte a byte (teste ou comando "
        "registrado no ADR). 2) Carregar duas vezes não muda a contagem de linhas (teste). 3) Código "
        "40103072 da tabela 22: vigente com o termo antigo em 2026-09-30 e com o termo novo em "
        "2026-10-01 (teste). 4) 50000802 vigente em 2026-12-31 e não vigente em 2027-01-01 (teste). "
        "5) Código inexistente devolve None. 6) docs/adr/0002-vigencia-tuss.md existe e diz de qual "
        "competência em diante a carga é confiável. 7) ruff e pytest passam.",
        "H1",
    ),
    (
        "H5",
        "Motor de regras e regras de coerência da guia",
        "Motor em src/tiss_auditoria/regras/: cada regra é um módulo com metadados (id estável, "
        "severidade erro ou aviso, campo, mensagem, correção sugerida, fonte pública, código TUSS 38 "
        "opcional) e uma função pura modelo -> lista de achados. Adicionar uma regra não muda o "
        "motor. Regras desta história: datas em ordem (solicitação <= execução); quantidade "
        "positiva; valor total do item = quantidade x unitário e valor total da guia = soma dos "
        "itens, com tolerância de arredondamento documentada; número da guia do prestador repetido "
        "no mesmo lote; campos condicionados por tipo de guia que o XSD não exige, só os que o "
        "manual de Conteúdo e Estrutura 202511 marca como condicionados e que dá para conferir sem "
        "dado externo, citando a página (PDF em fontes-ans/manuais/).",
        "1) Cada regra tem 2 testes (passa e falha) em tests/regras/. 2) Um teste percorre todas as "
        "regras e falha se faltar metadado ou se o código TUSS 38 citado não existir na tabela 38 "
        "(fontes-ans/tuss-202609/tuss_demais.xlsx, aba Tab 38). 3) Um teste registra uma regra falsa "
        "sem editar o motor. 4) A tolerância de arredondamento está numa constante nomeada e "
        "aparece na mensagem. 5) Nenhuma regra importa lxml (teste). 6) ruff e pytest passam.",
        "H3",
    ),
    (
        "H6",
        "Regras de terminologia TUSS",
        "Regras que usam tuss.vigente_em: código do procedimento existe na tabela indicada em "
        "codigoTabela e está vigente na data de execução/atendimento; tabela coerente com o tipo de "
        "item (procedimento em 22, taxa em 18, medicamento em 20; 90, 98 e 00 viram aviso de tabela "
        "própria, sem checagem); CBO 999999 ('desconhecido ou não informado') vira aviso. O XSD já "
        "confere se o CBO existe (enum dm_CBOS); não duplicar essa checagem. Mesmo formato de regra "
        "da H5.",
        "1) Cada regra com 2 testes. 2) O mesmo código passa com data dentro da vigência e falha "
        "fora (50000802 e 2027-01-01). 3) Código inexistente na tabela 22 gera erro com o caminho XML "
        "do campo. 4) Tabela 98 gera aviso, não erro. 5) CBO 999999 gera aviso. 6) ruff e pytest "
        "passam.",
        "H4, H5",
    ),
    (
        "H7",
        "Relatório JSON e CLI tiss-auditar",
        "Pipeline: ler -> XSD -> hash do epílogo -> extração -> regras -> relatório. Se o XSD falhar, "
        "o relatório traz os erros estruturais e não roda as regras. Relatório JSON estável, por "
        "guia: número da guia e achados com regra, severidade, campo (caminho XML), linha quando "
        "houver, motivo, correção sugerida e código TUSS 38 quando houver; e um bloco do lote com o "
        "hash (conferido em ISO-8859-1; conferido só em UTF-8 = aviso; não confere = erro). CLI "
        "`tiss-auditar lote.xml --saida relatorio.json` instalada pelo pyproject, com saída 0 sem "
        "erros, 1 com erros e 2 em falha de leitura. Formato documentado num JSON Schema em docs/.",
        "1) tests/golden/relatorio/ tem lote de entrada e relatório esperado para um lote limpo e um "
        "com erro de cada camada (XSD, hash, regra). 2) O relatório valida contra o JSON Schema de "
        "docs/ (teste). 3) Códigos de saída 0, 1 e 2 testados chamando a CLI. 4) Duas execuções dão "
        "o mesmo relatório. 5) Nenhum log contém conteúdo de guia (teste com caplog). 6) ruff e "
        "pytest passam.",
        "H2, H5, H6",
    ),
    (
        "H8",
        "Gerador de lotes sintéticos com erros injetados",
        "scripts/gerar_lotes.py gera lotes de consulta e SP/SADT 100% sintéticos (carteira e números "
        "gerados, nunca CPF real), com semente fixa, e injeta erros, marcando num manifesto qual "
        "regra deveria pegar cada um. scripts/medir_deteccao.py roda o auditor e calcula a taxa de "
        "detecção dos erros injetados e a taxa de falso positivo nas guias limpas.",
        "1) Com a mesma semente, o gerador produz os mesmos arquivos (teste). 2) Todas as guias "
        "limpas validam no XSD e têm hash conferido. 3) Cada regra das H5 e H6 tem pelo menos um erro "
        "injetado no manifesto. 4) medir_deteccao.py imprime as duas taxas e sai com código diferente "
        "de 0 se algum erro injetado não for achado pela regra esperada. 5) ruff e pytest passam.",
        "H7",
    ),
    (
        "H9",
        "README, desempenho medido e CI completo",
        "README com: o problema (glosa); o que o projeto cobre e o que não cobre (as regras de "
        "contrato entre operadora e prestador são privadas; o projeto não promete eliminar glosa); "
        "versão fixada (TISS 4.03.00, TUSS 202609); diagrama Mermaid do pipeline; decisões com link "
        "para cada ADR; como rodar; as taxas da H8 com o comando que as reproduz e a nota de que dado "
        "sintético mede a implementação, não o mundo real; o limite do hash (prática observada, ver "
        "briefing). scripts/desempenho.py mede 10 lotes de 100 guias (o XSD limita 100 guias por "
        "lote). CI: ruff, pytest, validação XSD dos XML de exemplo e medir_deteccao.py.",
        "1) Todo número do README tem ao lado o comando que o reproduz, e rodar o comando dá o mesmo "
        "número (registrar no commit). 2) O README tem as seções problema, escopo e limites, versão, "
        "arquitetura, decisões, como rodar e resultados. 3) scripts/desempenho.py imprime o tempo "
        "total e por guia para 1.000 guias. 4) ci.yml roda ruff, pytest, validação dos exemplos e "
        "medir_deteccao.py. 5) ruff e pytest passam.",
        "H8",
    ),
]

CABECALHO = ("ID", "História", "Descrição", "Critério de aceite", "Depende de", "Status", "Commit",
             "Observação")
LARGURAS = (6, 40, 60, 80, 10, 16, 12, 40)


def main(destino: str) -> None:
    wb = Workbook()
    ws = wb.active
    ws.title = "Histórias"
    ws.append(CABECALHO)
    for celula in ws[1]:
        celula.font = Font(bold=True)
    for id_, titulo, descricao, criterio, depende in HISTORIAS:
        ws.append((id_, titulo, descricao, criterio, depende, "A fazer", None, None))
    for coluna, largura in zip("ABCDEFGH", LARGURAS):
        ws.column_dimensions[coluna].width = largura
    for linha in ws.iter_rows(min_row=2):
        for celula in linha:
            celula.alignment = Alignment(wrap_text=True, vertical="top")
    wb.save(destino)
    print(f"{len(HISTORIAS)} histórias em {destino}")


if __name__ == "__main__":
    main(sys.argv[1])
