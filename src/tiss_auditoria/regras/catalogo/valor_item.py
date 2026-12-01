"""Valor total do item = quantidade x valor unitário x fator de redução/acréscimo.

O manual define o valor total do procedimento "considerando a quantidade de procedimentos
realizados, o valor unitário e o fator de redução ou acréscimo" (p. 184 do PDF). O produto pode
ter até 4 casas (2 do unitário, 2 do fator) e o XML só aceita 2, então o prestador arredonda.
Arredondar para o centavo mais próximo erra no máximo R$ 0,005; truncar erra menos de R$ 0,01.
A tolerância de R$ 0,01 aceita os dois modos e ainda pega qualquer erro de um centavo a mais.
Na consulta quantidade, unitário e fator são None e o item não é conferido.
"""
from collections.abc import Iterator
from decimal import Decimal

from tiss_auditoria.modelo import Lote
from tiss_auditoria.regras.apoio import guias, manual, reais
from tiss_auditoria.regras.motor import Ocorrencia, Regra, Severidade

TOLERANCIA_ARREDONDAMENTO = Decimal("0.01")


def verificar(lote: Lote) -> Iterator[Ocorrencia]:
    for guia in guias(lote):
        for item in guia.itens:
            fatores = (item.quantidade, item.valor_unitario, item.fator_reducao_acrescimo)
            if any(f is None for f in fatores):
                continue
            quantidade, unitario, fator = (f.valor for f in fatores)
            esperado = quantidade * unitario * fator
            informado = item.valor_total.valor
            if abs(informado - esperado) > TOLERANCIA_ARREDONDAMENTO:
                yield Ocorrencia(
                    campo=item.valor_total.caminho,
                    detalhe=(
                        f"Informado {reais(informado)}; {quantidade} x {reais(unitario)} x "
                        f"{fator} = {reais(esperado)}."
                    ),
                )


REGRA = Regra(
    id="valor-item-quantidade-unitario",
    severidade=Severidade.ERRO,
    campo="ans:procedimentoExecutado/ans:valorTotal",
    mensagem=(
        "Valor total do procedimento difere de quantidade x valor unitário x fator de "
        f"redução/acréscimo (tolerância de arredondamento: R$ {TOLERANCIA_ARREDONDAMENTO})."
    ),
    correcao="Recalcule o valor total do procedimento ou corrija quantidade, unitário ou fator.",
    fonte=manual(184),
    codigo_glosa=None,
    verificar=verificar,
)
