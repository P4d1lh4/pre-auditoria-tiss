"""CLI `tiss-auditar lote.xml [--saida relatorio.json]`.

Códigos de saída: 0 sem erros (avisos não contam), 1 com erros, 2 quando o lote não pôde ser lido
(arquivo inacessível ou XML malformado) ou o relatório não pôde ser gravado. Sem `--saida`, o
relatório vai para a saída padrão. Os logs vão para a saída de erro. ADR 0005.
"""
import argparse
import logging
import sys
from pathlib import Path

import duckdb

from tiss_auditoria import tuss
from tiss_auditoria.pipeline import auditar
from tiss_auditoria.relatorio import CODIGO_DE_SAIDA, Situacao, codigo_de_saida, para_json

log = logging.getLogger("tiss_auditoria.cli")

SAIDA_FALHA_LEITURA = CODIGO_DE_SAIDA[Situacao.FALHA_LEITURA]


def _argumentos() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="tiss-auditar",
        description="Pré-auditoria de um lote TISS: XSD, hash do epílogo e regras de coerência.",
    )
    parser.add_argument("lote", type=Path, help="arquivo XML do lote")
    parser.add_argument(
        "--saida", type=Path, help="arquivo do relatório JSON (padrão: saída padrão)"
    )
    return parser


def _carregar_vigencia() -> tuss.VigenciaTUSS:
    con = duckdb.connect()
    linhas = tuss.carregar(con)
    log.info("TUSS %s carregada (%d versões de código).", tuss.COMPETENCIA_TUSS, linhas)
    return tuss.VigenciaTUSS(con)


def main(argv: list[str] | None = None) -> int:
    args = _argumentos().parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    try:
        conteudo = args.lote.read_bytes()
    except OSError as erro:
        log.error("Não foi possível ler %s: %s", args.lote.name, erro.strerror)
        return SAIDA_FALHA_LEITURA
    relatorio = auditar(conteudo, args.lote.name, _carregar_vigencia)
    texto = para_json(relatorio)
    if args.saida is None:
        sys.stdout.buffer.write(texto.encode("utf-8"))
        sys.stdout.flush()
    else:
        try:
            args.saida.write_text(texto, encoding="utf-8", newline="\n")
        except OSError as erro:
            log.error("Não foi possível gravar %s: %s", args.saida.name, erro.strerror)
            return SAIDA_FALHA_LEITURA
    return codigo_de_saida(relatorio)


if __name__ == "__main__":
    sys.exit(main())
