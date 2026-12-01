"""Na SP/SADT, o total de procedimentos (`valorProcedimentos`) = soma dos procedimentos.

O manual descreve o campo como "valor total de todos os procedimentos realizados" (p. 185 do
PDF). Quando o campo não vem, quem cobra é a regra `sadt-valor-procedimentos-condicionado`.
Tolerância: `apoio.TOLERANCIA_SOMA` (zero; soma de valores com 2 casas é exata).
"""
from collections.abc import Iterator
from decimal import Decimal

from tiss_auditoria.modelo import Lote
from tiss_auditoria.regras.apoio import TOLERANCIA_SOMA, manual, reais
from tiss_auditoria.regras.motor import Ocorrencia, Regra, Severidade


def verificar(lote: Lote) -> Iterator[Ocorrencia]:
    for guia in lote.guias_sp_sadt:
        if guia.valor_procedimentos is None:
            continue
        esperado = sum((i.valor_total.valor for i in guia.itens), Decimal(0))
        informado = guia.valor_procedimentos.valor
        if abs(informado - esperado) > TOLERANCIA_SOMA:
            yield Ocorrencia(
                campo=guia.valor_procedimentos.caminho,
                detalhe=f"Informado {reais(informado)}; soma dos procedimentos {reais(esperado)}.",
            )


REGRA = Regra(
    id="valor-procedimentos-soma-itens",
    severidade=Severidade.ERRO,
    campo="ans:valorTotal/ans:valorProcedimentos",
    mensagem=(
        "Total de procedimentos da guia difere da soma dos procedimentos executados "
        f"(tolerância de arredondamento: R$ {TOLERANCIA_SOMA})."
    ),
    correcao="Recalcule o total de procedimentos a partir dos valores totais de cada item.",
    fonte=manual(185),
    codigo_glosa="5042",
    verificar=verificar,
)
