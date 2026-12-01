"""Valor total da guia = soma dos itens (mais as demais parcelas, na SP/SADT).

Consulta: `valorProcedimento` é o único valor e vira item e total, então a regra sempre fecha.
SP/SADT: `valorTotalGeral` é o "somatório de todos os valores totais de procedimentos realizados
e itens assistenciais utilizados" (p. 186 do PDF; p. 531 na legenda da guia). A regra soma o
valor total de cada procedimento executado e os demais totais informados no bloco `valorTotal`
(taxas e aluguéis, materiais, medicamentos, OPME, gases medicinais).
Tolerância: `apoio.TOLERANCIA_SOMA` (zero).
"""
from collections.abc import Iterator
from decimal import Decimal

from tiss_auditoria.modelo import GuiaSPSADT, Lote
from tiss_auditoria.regras.apoio import TOLERANCIA_SOMA, guias, manual, reais
from tiss_auditoria.regras.motor import Ocorrencia, Regra, Severidade


def verificar(lote: Lote) -> Iterator[Ocorrencia]:
    for guia in guias(lote):
        itens = sum((i.valor_total.valor for i in guia.itens), Decimal(0))
        outras = (
            sum((p.valor for p in guia.valor_outras_parcelas), Decimal(0))
            if isinstance(guia, GuiaSPSADT)
            else Decimal(0)
        )
        esperado = itens + outras
        informado = guia.valor_total.valor
        if abs(informado - esperado) > TOLERANCIA_SOMA:
            yield Ocorrencia(
                campo=guia.valor_total.caminho,
                detalhe=(
                    f"Informado {reais(informado)}; itens {reais(itens)} + demais parcelas "
                    f"{reais(outras)} = {reais(esperado)}."
                ),
            )


REGRA = Regra(
    id="valor-total-guia-soma-itens",
    severidade=Severidade.ERRO,
    campo="ans:valorTotal/ans:valorTotalGeral (SP/SADT) e ans:valorProcedimento (consulta)",
    mensagem=(
        "Valor total da guia difere da soma dos itens e demais parcelas "
        f"(tolerância de arredondamento: R$ {TOLERANCIA_SOMA})."
    ),
    correcao="Recalcule o valor total geral da guia a partir dos itens cobrados.",
    fonte=manual(185, 186, 531),
    codigo_glosa="5042",
    verificar=verificar,
)
