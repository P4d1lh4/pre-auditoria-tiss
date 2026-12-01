"""Gera tests/golden/relatorio/: lotes de entrada e o relatório esperado de cada um.

Lotes (dados 100% sintéticos, derivados das amostras de tests/fixtures/):
- limpo: a SP/SADT válida, sem achados;
- erro_xsd: data inexistente (2026-02-30), erro de esquema; as regras não rodam;
- erro_hash: a SP/SADT válida com o hash do epílogo trocado;
- erro_regra: solicitação depois da execução de dois itens (erro) e CBO 999999 num executante
  (aviso), com hash recalculado;
- aviso_hash_utf8: acento no nome do contratado e hash calculado sobre UTF-8 (só aviso);
- guia_repetida: duas SP/SADT com o mesmo número no lote (achado do lote).

Uso: .venv/Scripts/python scripts/gerar_golden_relatorio.py
Os lotes são reescritos; os relatórios esperados saem do pipeline e devem ser revisados no diff.
"""
import copy
from collections.abc import Callable
from pathlib import Path

import duckdb
from lxml import etree

from tiss_auditoria import tuss
from tiss_auditoria.extracao import NAMESPACES
from tiss_auditoria.hash_epilogo import NS, Codificacao, calcular_hash
from tiss_auditoria.pipeline import auditar
from tiss_auditoria.relatorio import para_json
from tiss_auditoria.validacao_xsd import PARSER_SEGURO

TESTES = Path(__file__).resolve().parents[1] / "tests"
FIXTURES = TESTES / "fixtures"
DESTINO = TESTES / "golden" / "relatorio"
HASH_ERRADO = "0123456789abcdef0123456789abcdef"

type Mudanca = Callable[[etree._Element], None]


def _um(raiz: etree._Element, xpath: str) -> etree._Element:
    (elemento,) = raiz.xpath(xpath, namespaces=NAMESPACES)
    return elemento


def _variacao(
    origem: str, mudanca: Mudanca, codificacao: Codificacao | None = Codificacao.ISO_8859_1
) -> bytes:
    """Aplica a mudança numa cópia da amostra e recalcula o hash (None: mantém o informado)."""
    raiz = etree.fromstring((FIXTURES / origem).read_bytes(), PARSER_SEGURO)
    mudanca(raiz)
    if codificacao is not None:
        raiz.find(f".//{{{NS}}}epilogo/{{{NS}}}hash").text = calcular_hash(raiz, codificacao)
    return etree.tostring(raiz.getroottree(), xml_declaration=True, encoding="ISO-8859-1")


def _hash_errado(raiz: etree._Element) -> None:
    raiz.find(f".//{{{NS}}}epilogo/{{{NS}}}hash").text = HASH_ERRADO


def _solicitacao_tardia_e_cbo_desconhecido(raiz: etree._Element) -> None:
    _um(raiz, "//ans:dadosSolicitacao/ans:dataSolicitacao").text = "2026-11-04"
    _um(raiz, "//ans:procedimentoExecutado[3]/ans:equipeSadt/ans:CBOS").text = "999999"


def _nome_com_acento(raiz: etree._Element) -> None:
    _um(raiz, "//ans:nomeContratadoSolicitante").text = "Clínica Fictícia"


def _guia_duplicada(raiz: etree._Element) -> None:
    guia = _um(raiz, "//ans:guiaSP-SADT")
    guia.addnext(copy.deepcopy(guia))


def lotes() -> dict[str, bytes]:
    sadt = "spsadt_valido.xml"
    return {
        "limpo": (FIXTURES / sadt).read_bytes(),
        "erro_xsd": (FIXTURES / "data_invalida.xml").read_bytes(),
        "erro_hash": _variacao(sadt, _hash_errado, codificacao=None),
        "erro_regra": _variacao(sadt, _solicitacao_tardia_e_cbo_desconhecido),
        "aviso_hash_utf8": _variacao(sadt, _nome_com_acento, Codificacao.UTF_8),
        "guia_repetida": _variacao(sadt, _guia_duplicada),
    }


def main() -> None:
    con = duckdb.connect()
    tuss.carregar(con)
    vigencia = tuss.VigenciaTUSS(con)
    DESTINO.mkdir(parents=True, exist_ok=True)
    for nome, conteudo in lotes().items():
        lote = DESTINO / f"{nome}.xml"
        lote.write_bytes(conteudo)
        relatorio = auditar(conteudo, lote.name, lambda: vigencia)
        (DESTINO / f"{nome}.json").write_text(para_json(relatorio), encoding="utf-8", newline="\n")
        print(f"{lote.name}: {relatorio.situacao.value}")


if __name__ == "__main__":
    main()
