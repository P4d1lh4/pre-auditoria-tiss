"""Gera os lotes sintéticos (H8), audita cada um e mede a detecção dos erros injetados.

Duas taxas:
- detecção: erros injetados achados pela regra esperada no manifesto / erros injetados. Erro
  de regra conta como achado quando a guia dele (ou o lote, num achado que aponta um campo dessa
  guia, como a guia repetida) tem um achado da regra esperada, de qualquer severidade. "erro-xsd"
  conta quando o lote tem erro estrutural; "hash-epilogo-divergente", quando o lote tem esse
  achado. Achados de outras regras na mesma guia com erro não alteram nenhuma das taxas.
- falso positivo: guias limpas com pelo menos um achado de severidade erro / guias limpas.
  Avisos em guias limpas não são falso positivo; são contados à parte.

O pipeline roda em processo e a TUSS é carregada uma vez. Saída 1 se algum erro injetado não for
achado pela regra esperada ou se alguma guia limpa tiver falso positivo; 0 caso contrário.

Uso: .venv/Scripts/python scripts/medir_deteccao.py [--saida saida/lotes-sinteticos]
     [--semente 2026] [--lotes 5] [--guias 40] [--taxa-erro 0.3]
"""
import sys
from collections import Counter
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

import duckdb
import gerar_lotes

from tiss_auditoria import tuss
from tiss_auditoria.pipeline import HASH_DIVERGENTE, auditar
from tiss_auditoria.regras import ConsultorVigencia, Severidade
from tiss_auditoria.relatorio import AchadoRelatorio, Relatorio


@dataclass(frozen=True)
class Medicao:
    lotes: int = 0
    guias_limpas: int = 0
    falsos_positivos: tuple[str, ...] = ()
    avisos_em_limpas: int = 0
    injetados: Counter = field(default_factory=Counter)
    achados: Counter = field(default_factory=Counter)
    nao_detectados: tuple[str, ...] = ()

    @property
    def total_injetados(self) -> int:
        return sum(self.injetados.values())

    @property
    def total_achados(self) -> int:
        return sum(self.achados.values())


def _achados_da_guia(relatorio: Relatorio, posicao: int) -> tuple[AchadoRelatorio, ...]:
    if posicao > len(relatorio.guias):
        return ()
    guia = relatorio.guias[posicao - 1]
    do_lote = (a for a in relatorio.lote.achados if a.campo.startswith(f"{guia.caminho}/"))
    return (*guia.achados, *do_lote)


def _detectado(relatorio: Relatorio, posicao: int, regra: str) -> bool:
    if regra == gerar_lotes.REGRA_XSD:
        return bool(relatorio.lote.erros_estruturais)
    if regra == HASH_DIVERGENTE:
        return any(a.regra == HASH_DIVERGENTE for a in relatorio.lote.achados)
    return any(a.regra == regra for a in _achados_da_guia(relatorio, posicao))


def medir(
    pasta: Path, manifesto: dict, obter_vigencia: Callable[[], ConsultorVigencia]
) -> Medicao:
    limpas = 0
    avisos = 0
    falsos: list[str] = []
    injetados: Counter = Counter()
    achados: Counter = Counter()
    perdidos: list[str] = []
    for lote in manifesto["lotes"]:
        relatorio = auditar((pasta / lote["arquivo"]).read_bytes(), lote["arquivo"], obter_vigencia)
        for guia in lote["guias"]:
            rotulo = f"{lote['arquivo']} guia {guia['posicao']} ({guia['numero_guia_prestador']})"
            erro = guia["erro"]
            if erro is None:
                limpas += 1
                severidades = [a.severidade for a in _achados_da_guia(relatorio, guia["posicao"])]
                avisos += severidades.count(Severidade.AVISO)
                if Severidade.ERRO in severidades:
                    falsos.append(rotulo)
                continue
            injetados[erro["regra"]] += 1
            if _detectado(relatorio, guia["posicao"], erro["regra"]):
                achados[erro["regra"]] += 1
            else:
                perdidos.append(f"{rotulo}: {erro['regra']} ({erro['descricao']})")
    return Medicao(
        lotes=len(manifesto["lotes"]),
        guias_limpas=limpas,
        falsos_positivos=tuple(falsos),
        avisos_em_limpas=avisos,
        injetados=injetados,
        achados=achados,
        nao_detectados=tuple(perdidos),
    )


def _percentual(parte: int, todo: int) -> str:
    return f"{parte}/{todo} = {100 * parte / todo:.1f}%" if todo else f"{parte}/0"


def imprimir(medicao: Medicao) -> None:
    guias = medicao.guias_limpas + medicao.total_injetados
    print(f"Lotes: {medicao.lotes}; guias: {guias} ({medicao.guias_limpas} limpas, "
          f"{medicao.total_injetados} com erro injetado)")
    print(f"Taxa de detecção dos erros injetados: "
          f"{_percentual(medicao.total_achados, medicao.total_injetados)}")
    print(f"Taxa de falso positivo nas guias limpas (achado de erro): "
          f"{_percentual(len(medicao.falsos_positivos), medicao.guias_limpas)}")
    print(f"Avisos em guias limpas (fora da taxa): {medicao.avisos_em_limpas}")
    print("Por regra esperada (achados/injetados):")
    for regra in sorted(medicao.injetados):
        print(f"  {regra}: {medicao.achados[regra]}/{medicao.injetados[regra]}")
    for rotulo in medicao.falsos_positivos:
        print(f"FALSO POSITIVO: {rotulo}")
    for rotulo in medicao.nao_detectados:
        print(f"NÃO DETECTADO: {rotulo}")


def _carregar_vigencia() -> tuss.VigenciaTUSS:
    con = duckdb.connect()
    tuss.carregar(con)
    return tuss.VigenciaTUSS(con)


def codigo_saida(medicao: Medicao) -> int:
    return 1 if medicao.nao_detectados or medicao.falsos_positivos else 0


def main(argv: list[str] | None = None) -> int:
    args = gerar_lotes.argumentos().parse_args(argv)
    manifesto = gerar_lotes.gerar(args.saida, args.semente, args.lotes, args.guias, args.taxa_erro)
    vigencia = _carregar_vigencia()
    medicao = medir(args.saida, manifesto, lambda: vigencia)
    imprimir(medicao)
    return codigo_saida(medicao)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
