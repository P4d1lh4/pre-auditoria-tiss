"""Motor de regras: metadados de cada regra, achado e registro. Decisões no ADR 0003.

Uma regra é um módulo do pacote `catalogo` que define `REGRA = Regra(...)`. O motor descobre os
módulos sozinho, então adicionar uma regra não muda este arquivo.
"""
import importlib
import pkgutil
import re
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from enum import StrEnum
from types import ModuleType

from pydantic import BaseModel, ConfigDict

from tiss_auditoria.modelo import Lote

# Id estável: minúsculas, dígitos e hífen (ex.: "valor-item-quantidade-unitario").
PADRAO_ID = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")


class Severidade(StrEnum):
    ERRO = "erro"
    AVISO = "aviso"


class Ocorrencia(BaseModel):
    """O que a função da regra devolve: onde está o problema e o detalhe deste caso."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    campo: str
    detalhe: str


class Achado(BaseModel):
    """Ocorrência com os metadados da regra, pronta para o relatório.

    `campo` é o caminho XML do `Campo` envolvido (ou do elemento ausente, quando a regra cobra
    um campo condicionado). `mensagem` é a da regra seguida do detalhe do caso.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    regra_id: str
    severidade: Severidade
    campo: str
    mensagem: str
    correcao: str
    fonte: str
    codigo_glosa: str | None


type Verificacao = Callable[[Lote], Iterable[Ocorrencia]]


@dataclass(frozen=True)
class Regra:
    """Metadados da regra e a função pura que a verifica.

    `campo` descreve os elementos XML que a regra confere; `fonte` cita o documento público
    (com página, quando é o manual); `codigo_glosa` é um código da tabela TUSS 38 cuja descrição
    corresponde à regra, ou None quando nenhum corresponde.
    """

    id: str
    severidade: Severidade
    campo: str
    mensagem: str
    correcao: str
    fonte: str
    codigo_glosa: str | None
    verificar: Verificacao

    def avaliar(self, lote: Lote) -> tuple[Achado, ...]:
        return tuple(
            Achado(
                regra_id=self.id,
                severidade=self.severidade,
                campo=o.campo,
                mensagem=f"{self.mensagem} {o.detalhe}",
                correcao=self.correcao,
                fonte=self.fonte,
                codigo_glosa=self.codigo_glosa,
            )
            for o in self.verificar(lote)
        )


@dataclass(frozen=True)
class Registro:
    """Conjunto imutável de regras com id único. `com` devolve um registro novo."""

    regras: tuple[Regra, ...] = ()

    def com(self, *novas: Regra) -> "Registro":
        ids = [r.id for r in (*self.regras, *novas)]
        repetidos = sorted({i for i in ids if ids.count(i) > 1})
        if repetidos:
            raise ValueError(f"Id de regra repetido: {', '.join(repetidos)}")
        invalidos = [r.id for r in novas if not PADRAO_ID.match(r.id)]
        if invalidos:
            raise ValueError(f"Id de regra fora do padrão {PADRAO_ID.pattern}: {invalidos}")
        return Registro((*self.regras, *novas))

    def avaliar(self, lote: Lote) -> tuple[Achado, ...]:
        return tuple(achado for regra in self.regras for achado in regra.avaliar(lote))


def descobrir(pacote: ModuleType) -> Registro:
    """Importa cada módulo do pacote e registra o `REGRA` dele, em ordem alfabética de módulo."""
    regras = []
    for info in sorted(pkgutil.iter_modules(pacote.__path__), key=lambda m: m.name):
        modulo = importlib.import_module(f"{pacote.__name__}.{info.name}")
        regra = getattr(modulo, "REGRA", None)
        if not isinstance(regra, Regra):
            raise TypeError(f"O módulo {modulo.__name__} não define REGRA = Regra(...)")
        regras.append(regra)
    return Registro().com(*regras)
