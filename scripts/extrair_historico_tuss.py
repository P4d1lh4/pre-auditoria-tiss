"""Extrai do zip de arquivos auxiliares da ANS o histórico da TUSS das tabelas 18, 20, 22, 24 e 38.

Lê os .txt de "Histórico da TUSS" (um por competência, 201305 a 202609) direto do zip, sem
extrair em disco, e grava um CSV determinístico em fontes-ans/tuss-historico/.

Uso: python scripts/extrair_historico_tuss.py fontes-ans/brutos/Padrao_TISS_arquivos_auxiliares_202609.zip
"""
import argparse
import csv
import io
import re
import sys
import unicodedata
import zipfile
from pathlib import Path

TABELAS = ("18", "20", "22", "24", "38")
COLUNAS = (
    "competencia", "tabela", "codigo", "termo",
    "inicio_vigencia", "fim_vigencia", "fim_implantacao", "acao",
)
ACOES = {
    "incluido": "Incluído",
    "alterado": "Alterado",
    "inativado": "Inativado",
    "inativado por alteracao": "Inativado por alteração",
}
RAIZ = Path(__file__).resolve().parents[1]
SAIDA_PADRAO = RAIZ / "fontes-ans" / "tuss-historico" / "historico_tuss.csv"
PADRAO_ARQUIVO = re.compile(r"Hist.rico da TUSS - (\d{6})\.txt$")
PADRAO_DATA = re.compile(r"^(\d{2})/(\d{2})/(\d{4})$")


def nome_no_zip(info: zipfile.ZipInfo) -> str:
    if info.flag_bits & 0x800:
        return info.filename
    return info.filename.encode("cp437", "replace").decode("cp850", "replace")


def data_iso(valor: str) -> str:
    valor = valor.strip()
    if not valor:
        return ""
    achado = PADRAO_DATA.match(valor)
    if not achado:
        raise ValueError(f"data fora do formato dd/mm/aaaa: {valor!r}")
    dia, mes, ano = achado.groups()
    return f"{ano}-{mes}-{dia}"


def limpar_termo(valor: str) -> str:
    valor = valor.strip()
    return " ".join(valor.split())


def normalizar_acao(valor: str) -> str:
    """'alterado', 'Inativado por Alteração', 'incluido' -> forma canônica da ANS."""
    sem_acento = unicodedata.normalize("NFKD", valor.strip()).encode("ascii", "ignore").decode()
    return ACOES.get(sem_acento.casefold(), valor.strip())


def decodificar(bruto: bytes) -> str:
    try:
        return bruto.decode("utf-8")
    except UnicodeDecodeError:
        pass
    try:
        return bruto.decode("cp1252")
    except UnicodeDecodeError:
        return bruto.decode("latin-1")


def linhas_da_competencia(competencia: str, bruto: bytes) -> list[tuple[str, ...]]:
    texto = decodificar(bruto).lstrip("﻿")
    leitor = csv.reader(io.StringIO(texto, newline=""), delimiter="	")
    next(leitor)
    linhas = []
    for campos in leitor:
        if len(campos) < 9 or campos[1].strip() not in TABELAS:
            if len(campos) > 1 and len(campos) < 9:
                print(f"aviso: {competencia} linha {leitor.line_num} descartada "
                      f"({len(campos)} campos)", file=sys.stderr)
            continue
        linhas.append((
            competencia, campos[1].strip(), campos[3].strip(), limpar_termo(campos[4]),
            data_iso(campos[5]), data_iso(campos[6]), data_iso(campos[7]), normalizar_acao(campos[8]),
        ))
    return linhas


def extrair(caminho_zip: Path) -> list[tuple[str, ...]]:
    linhas: list[tuple[str, ...]] = []
    with zipfile.ZipFile(caminho_zip) as arquivo:
        for info in arquivo.infolist():
            achado = PADRAO_ARQUIVO.search(nome_no_zip(info))
            if achado:
                linhas.extend(linhas_da_competencia(achado.group(1), arquivo.read(info)))
    return sorted(set(linhas))


def serializar(linhas: list[tuple[str, ...]]) -> bytes:
    texto = io.StringIO()
    escritor = csv.writer(texto, lineterminator="\n")
    escritor.writerow(COLUNAS)
    escritor.writerows(linhas)
    return texto.getvalue().encode("utf-8")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("zip", type=Path)
    parser.add_argument("--saida", type=Path, default=SAIDA_PADRAO)
    args = parser.parse_args(argv)
    linhas = extrair(args.zip)
    args.saida.parent.mkdir(parents=True, exist_ok=True)
    args.saida.write_bytes(serializar(linhas))
    competencias = sorted({linha[0] for linha in linhas})
    print(f"{len(linhas)} linhas, {len(competencias)} competências "
          f"({competencias[0]} a {competencias[-1]}) -> {args.saida}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
