"""Vigência da TUSS em DuckDB: foto da competência atual mais o histórico da ANS (SCD tipo 2).

Chave: (tabela, código, início de vigência). Decisões no ADR 0002.
"""
from collections.abc import Iterator
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path

import duckdb
import openpyxl

from tiss_auditoria.versao import COMPETENCIA_TUSS, RAIZ_PROJETO

DIR_FOTO = RAIZ_PROJETO / "fontes-ans" / f"tuss-{COMPETENCIA_TUSS}"
# Competências anteriores (201305, 201311, 201405) contradizem a foto: ver ADR 0002.
COMPETENCIA_MINIMA_HISTORICO = "201512"
CSV_HISTORICO = RAIZ_PROJETO / "fontes-ans" / "tuss-historico" / "historico_tuss.csv"

# arquivo da foto -> [(tabela, aba)]; aba None = segunda aba (a primeira é a capa).
ABAS_FOTO = {
    "tuss_18.xlsx": [("18", None)],
    "tuss_20.xlsx": [("20", None)],
    "tuss_22.xlsx": [("22", None)],
    "tuss_demais.xlsx": [("24", "Tab 24"), ("38", "Tab 38")],
}
CABECALHO = {
    "codigo": "Código do Termo",
    "termo": "Termo",
    "inicio": "Data de início de vigência",
    "fim": "Data de fim de vigência",
}

DDL = """
CREATE OR REPLACE TABLE tuss_vigencia (
    tabela VARCHAR NOT NULL,
    codigo VARCHAR NOT NULL,
    inicio_vigencia DATE NOT NULL,
    fim_vigencia DATE,
    fim_inferido BOOLEAN NOT NULL,
    termo VARCHAR NOT NULL,
    competencia VARCHAR NOT NULL,
    fonte VARCHAR NOT NULL,
    PRIMARY KEY (tabela, codigo, inicio_vigencia)
)
"""

# Uma versão por chave: a foto vence; depois, a competência mais recente do histórico.
# Fim ausente é inferido (fim_inferido = true):
# - com versão posterior do mesmo código: véspera do início da versão seguinte (cobre o
#   "Inativado por alteração" que a foto não traz);
# - sem versão posterior e fora da foto: véspera do primeiro dia da competência da foto,
#   porque a foto lista tudo o que está vigente nela.
CARGA = """
INSERT INTO tuss_vigencia
WITH fontes AS (
    SELECT tabela, codigo, inicio_vigencia, fim_vigencia, termo, competencia,
           'foto' AS fonte, 0 AS prioridade
    FROM foto_tuss
    UNION ALL
    SELECT tabela, codigo, TRY_CAST(inicio_vigencia AS DATE), TRY_CAST(fim_vigencia AS DATE),
           termo, competencia, 'historico', 1
    FROM read_csv(?, header = true, all_varchar = true, delim = ',', quote = '"')
    WHERE TRY_CAST(inicio_vigencia AS DATE) IS NOT NULL AND termo <> ''
      AND competencia >= ?
),
unicas AS (
    SELECT * FROM fontes
    QUALIFY row_number() OVER (
        PARTITION BY tabela, codigo, inicio_vigencia
        ORDER BY prioridade, competencia DESC, fim_vigencia NULLS LAST, termo
    ) = 1
),
com_seguinte AS (
    SELECT *,
           lead(inicio_vigencia) OVER (
               PARTITION BY tabela, codigo ORDER BY inicio_vigencia
           ) AS inicio_seguinte,
           (tabela, codigo) IN (SELECT (tabela, codigo) FROM foto_tuss) AS na_foto
    FROM unicas
)
SELECT tabela, codigo, inicio_vigencia,
       CASE
           WHEN fim_vigencia IS NOT NULL THEN fim_vigencia
           WHEN inicio_seguinte IS NOT NULL THEN CAST(inicio_seguinte - INTERVAL 1 DAY AS DATE)
           WHEN NOT na_foto THEN CAST(CAST(? AS DATE) - INTERVAL 1 DAY AS DATE)
       END,
       fim_vigencia IS NULL AND (inicio_seguinte IS NOT NULL OR NOT na_foto),
       termo, competencia, fonte
FROM com_seguinte
"""

CONSULTA = """
SELECT termo FROM tuss_vigencia
WHERE tabela = ? AND codigo = ? AND inicio_vigencia <= ?
  AND (fim_vigencia IS NULL OR ? <= fim_vigencia)
ORDER BY inicio_vigencia DESC
LIMIT 1
"""


def _como_data(valor: object) -> date | None:
    if isinstance(valor, datetime):
        return valor.date()
    if isinstance(valor, date):
        return valor
    return None


def _como_codigo(valor: object) -> str:
    if isinstance(valor, float) and valor.is_integer():
        valor = int(valor)
    return str(valor).strip()


def _linhas_da_aba(aba, tabela: str) -> Iterator[tuple]:
    linhas = aba.iter_rows(values_only=True)
    for linha in linhas:
        if linha and linha[0] == CABECALHO["codigo"]:
            indice = {chave: linha.index(nome) for chave, nome in CABECALHO.items()}
            break
    else:
        raise ValueError(f"cabeçalho não encontrado na aba {aba.title!r}")
    for linha in linhas:
        codigo, termo = linha[indice["codigo"]], linha[indice["termo"]]
        inicio = _como_data(linha[indice["inicio"]])
        if codigo is None or termo is None or inicio is None:
            continue
        yield (
            tabela, _como_codigo(codigo), inicio, _como_data(linha[indice["fim"]]),
            " ".join(str(termo).split()), COMPETENCIA_TUSS,
        )


def ler_foto(diretorio: Path = DIR_FOTO) -> list[tuple]:
    """Linhas (tabela, código, início, fim, termo, competência) da foto das tabelas usadas."""
    resultado: list[tuple] = []
    for arquivo, abas in ABAS_FOTO.items():
        livro = openpyxl.load_workbook(diretorio / arquivo, read_only=True, data_only=True)
        try:
            for tabela, nome_aba in abas:
                aba = livro[nome_aba] if nome_aba else livro.worksheets[1]
                resultado.extend(_linhas_da_aba(aba, tabela))
        finally:
            livro.close()
    return resultado


def carregar(
    con: duckdb.DuckDBPyConnection,
    foto: list[tuple] | None = None,
    historico: Path = CSV_HISTORICO,
) -> int:
    """(Re)cria tuss_vigencia a partir da foto e do histórico. Idempotente. Devolve as linhas."""
    linhas_foto = ler_foto() if foto is None else foto
    con.execute(
        "CREATE OR REPLACE TEMP TABLE foto_tuss (tabela VARCHAR, codigo VARCHAR, "
        "inicio_vigencia DATE, fim_vigencia DATE, termo VARCHAR, competencia VARCHAR)"
    )
    # executemany leva ~45 s para 55 mil linhas; unnest de listas por coluna leva menos de 1 s.
    colunas = [list(coluna) for coluna in zip(*linhas_foto, strict=True)] or [[]] * 6
    con.execute(
        "INSERT INTO foto_tuss SELECT unnest($1), unnest($2), unnest($3::DATE[]), "
        "unnest($4::DATE[]), unnest($5), unnest($6)",
        colunas,
    )
    con.execute(DDL)
    inicio_foto = date(int(COMPETENCIA_TUSS[:4]), int(COMPETENCIA_TUSS[4:]), 1)
    con.execute(CARGA, [str(historico), COMPETENCIA_MINIMA_HISTORICO, inicio_foto])
    con.execute("DROP TABLE foto_tuss")
    return con.execute("SELECT count(*) FROM tuss_vigencia").fetchall()[0][0]


def vigente_em(
    con: duckdb.DuckDBPyConnection, tabela: str, codigo: str, data: date
) -> str | None:
    """Termo vigente do código na data (fim de vigência inclusivo), ou None."""
    linhas = con.execute(CONSULTA, [tabela, codigo, data, data]).fetchall()
    return linhas[0][0] if linhas else None


@dataclass(frozen=True)
class VigenciaTUSS:
    """Consultor de vigência das regras (`regras.ConsultorVigencia`) sobre uma conexão já carregada.

    Uso: `con = duckdb.connect(); carregar(con); registro.avaliar(lote, VigenciaTUSS(con))`.
    """

    con: duckdb.DuckDBPyConnection

    def vigente_em(self, tabela: str, codigo: str, data: date) -> str | None:
        return vigente_em(self.con, tabela, codigo, data)
