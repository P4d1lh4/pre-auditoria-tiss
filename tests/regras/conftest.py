"""Lotes de amostra já extraídos e ajudantes para montar variações com `model_copy`."""
from pathlib import Path

import pytest

from tiss_auditoria.extracao import extrair
from tiss_auditoria.modelo import Campo, Lote
from tiss_auditoria.validacao_xsd import ler

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures"


def _lote(nome: str) -> Lote:
    return extrair(ler((FIXTURES / f"{nome}.xml").read_bytes()))


@pytest.fixture(scope="session")
def lote_consulta() -> Lote:
    return _lote("valido")


@pytest.fixture(scope="session")
def lote_sadt() -> Lote:
    return _lote("spsadt_valido")


def trocar_valor[T](campo: Campo[T], valor: T) -> Campo[T]:
    return campo.model_copy(update={"valor": valor})


def com_guia_sadt(lote: Lote, **mudancas: object) -> Lote:
    (guia,) = lote.guias_sp_sadt
    return lote.model_copy(update={"guias_sp_sadt": (guia.model_copy(update=mudancas),)})


def com_item_sadt(lote: Lote, indice: int, **mudancas: object) -> Lote:
    itens = list(lote.guias_sp_sadt[0].itens)
    itens[indice] = itens[indice].model_copy(update=mudancas)
    return com_guia_sadt(lote, itens=tuple(itens))
