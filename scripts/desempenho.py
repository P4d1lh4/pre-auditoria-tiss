"""Mede o tempo do pipeline de auditoria em 1.000 guias: 10 lotes de 100 (H9).

O XSD do TISS aceita no máximo 100 guias de cada tipo por lote (`maxOccurs="100"` em
`tissGuiasV4_03_00.xsd`). Por isso as 1.000 guias são 10 lotes: 5 de consulta e 5 de SP/SADT,
gerados por `gerar_lotes.py` numa pasta temporária, com a mesma semente e a mesma taxa de erro
da H8. Os lotes extras de uma guia (erro de XSD e hash errado) ficam fora da medição.

As cargas fixas são medidas à parte, uma vez: a TUSS em DuckDB e o esquema XSD. Depois, cada lote
é lido do disco antes do cronômetro e auditado em processo (`pipeline.auditar`). O tempo depende
da máquina; o número de lotes e de guias, não.

Uso: .venv/Scripts/python scripts/desempenho.py [--semente 2026] [--lotes 5] [--guias 100]
     [--taxa-erro 0.3]   (--lotes é por tipo de guia)
"""
import argparse
import sys
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path

import duckdb
import gerar_lotes

from tiss_auditoria import tuss
from tiss_auditoria.pipeline import auditar
from tiss_auditoria.regras import ConsultorVigencia
from tiss_auditoria.validacao_xsd import esquema

LOTES_POR_TIPO_PADRAO = 5
GUIAS_POR_LOTE_PADRAO = gerar_lotes.MAXIMO_GUIAS_XSD


@dataclass(frozen=True)
class Desempenho:
    lotes: int
    guias: int
    segundos: float

    @property
    def milissegundos_por_guia(self) -> float:
        return 1000 * self.segundos / self.guias if self.guias else 0.0


def lotes_medidos(pasta: Path, manifesto: dict) -> tuple[tuple[str, bytes, int], ...]:
    """Lotes com o número de guias pedido (sem os extras de uma guia), já lidos do disco."""
    guias = manifesto["guias_por_lote"]
    return tuple(
        (lote["arquivo"], (pasta / lote["arquivo"]).read_bytes(), len(lote["guias"]))
        for lote in manifesto["lotes"]
        if len(lote["guias"]) == guias
    )


def medir(lotes: tuple[tuple[str, bytes, int], ...], vigencia: ConsultorVigencia) -> Desempenho:
    inicio = time.perf_counter()
    for arquivo, conteudo, _ in lotes:
        auditar(conteudo, arquivo, lambda: vigencia)
    segundos = time.perf_counter() - inicio
    return Desempenho(lotes=len(lotes), guias=sum(n for *_, n in lotes), segundos=segundos)


def _cronometrar(funcao):
    inicio = time.perf_counter()
    resultado = funcao()
    return resultado, time.perf_counter() - inicio


def _carregar_vigencia() -> tuss.VigenciaTUSS:
    con = duckdb.connect()
    tuss.carregar(con)
    return tuss.VigenciaTUSS(con)


def argumentos() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--semente", type=int, default=gerar_lotes.SEMENTE_PADRAO)
    parser.add_argument(
        "--lotes", type=int, default=LOTES_POR_TIPO_PADRAO, help="lotes por tipo de guia"
    )
    parser.add_argument("--guias", type=int, default=GUIAS_POR_LOTE_PADRAO, help="guias por lote")
    parser.add_argument("--taxa-erro", type=float, default=gerar_lotes.TAXA_ERRO_PADRAO)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = argumentos().parse_args(argv)
    with tempfile.TemporaryDirectory(prefix="desempenho-") as temporaria:
        pasta = Path(temporaria)
        manifesto = gerar_lotes.gerar(pasta, args.semente, args.lotes, args.guias, args.taxa_erro)
        lotes = lotes_medidos(pasta, manifesto)
    vigencia, segundos_tuss = _cronometrar(_carregar_vigencia)
    _, segundos_xsd = _cronometrar(esquema)
    desempenho = medir(lotes, vigencia)
    print(f"Carga da TUSS em DuckDB (uma vez, fora do total): {segundos_tuss:.2f} s")
    print(f"Carga do esquema XSD (uma vez, fora do total): {segundos_xsd:.2f} s")
    print(f"Lotes: {desempenho.lotes}; guias: {desempenho.guias}")
    print(f"Tempo total do pipeline: {desempenho.segundos:.2f} s")
    print(f"Tempo por guia: {desempenho.milissegundos_por_guia:.2f} ms")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
