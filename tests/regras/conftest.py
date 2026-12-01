"""Lotes de amostra já extraídos, ajudantes para montar variações com `model_copy` e um
consultor de vigência em memória para as regras de terminologia."""
from dataclasses import dataclass, field
from datetime import date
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


@dataclass(frozen=True)
class VigenciaEmMemoria:
    """Consultor de vigência falso: {(tabela, código): ((início, fim ou None, termo), ...)}."""

    versoes: dict[tuple[str, str], tuple[tuple[date, date | None, str], ...]] = field(
        default_factory=dict
    )

    def vigente_em(self, tabela: str, codigo: str, data: date) -> str | None:
        for inicio, fim, termo in self.versoes.get((tabela, codigo), ()):
            if inicio <= data and (fim is None or data <= fim):
                return termo
        return None


def vigencia_das_amostras(lote: Lote) -> VigenciaEmMemoria:
    """Todo código das amostras vigente desde 2000 e sem fim."""
    return VigenciaEmMemoria(
        {
            (item.tabela.valor, item.codigo.valor): ((date(2000, 1, 1), None, "termo"),)
            for guia in (*lote.guias_consulta, *lote.guias_sp_sadt)
            for item in guia.itens
        }
    )


def com_item_consulta(lote: Lote, **mudancas: object) -> Lote:
    (guia,) = lote.guias_consulta
    (item,) = guia.itens
    nova = guia.model_copy(update={"itens": (item.model_copy(update=mudancas),)})
    return lote.model_copy(update={"guias_consulta": (nova,)})
