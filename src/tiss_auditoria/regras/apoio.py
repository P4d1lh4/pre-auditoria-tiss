"""Funções e constantes compartilhadas pelas regras do catálogo. Sem lxml: só o modelo."""
from collections.abc import Iterator
from decimal import Decimal

from tiss_auditoria.modelo import GuiaConsulta, GuiaSPSADT, Lote

MANUAL = (
    "Padrão TISS, Componente de Conteúdo e Estrutura, novembro/2025 "
    "(componente_conteudo_estrutura_202511.pdf)"
)


# Tolerância das regras de soma: somar valores que já têm 2 casas não gera arredondamento, então
# qualquer diferença, mesmo de um centavo, é erro de soma. Ver ADR 0003.
TOLERANCIA_SOMA = Decimal("0.00")


def manual(*paginas: int) -> str:
    """Cita o manual pela página do PDF (o manual não imprime número de página)."""
    rotulo = "p." if len(paginas) == 1 else "pp."
    return f"{MANUAL}, {rotulo} {', '.join(map(str, paginas))} do PDF"


def guias(lote: Lote) -> Iterator[GuiaConsulta | GuiaSPSADT]:
    yield from lote.guias_consulta
    yield from lote.guias_sp_sadt


def irmao(caminho: str, elemento: str) -> str:
    """Caminho de um elemento no mesmo pai de `caminho` (para apontar um campo ausente)."""
    return f"{caminho.rsplit('/', 1)[0]}/{elemento}"


def reais(valor: object) -> str:
    return f"R$ {valor}"
