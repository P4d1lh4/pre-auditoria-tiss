"""A quantidade executada de cada procedimento deve ser maior que zero.

Na consulta a quantidade não vem no XML (fica None) e não é conferida.
"""
from collections.abc import Iterator

from tiss_auditoria.modelo import Lote
from tiss_auditoria.regras.apoio import guias, manual
from tiss_auditoria.regras.motor import Ocorrencia, Regra, Severidade


def verificar(lote: Lote) -> Iterator[Ocorrencia]:
    for guia in guias(lote):
        for item in guia.itens:
            if item.quantidade is not None and item.quantidade.valor <= 0:
                yield Ocorrencia(
                    campo=item.quantidade.caminho,
                    detalhe=f"Quantidade informada: {item.quantidade.valor}.",
                )


REGRA = Regra(
    id="quantidade-positiva",
    severidade=Severidade.ERRO,
    campo="ans:procedimentoExecutado/ans:quantidadeExecutada",
    mensagem="Quantidade do procedimento deve ser maior que zero.",
    correcao="Informe a quantidade realizada do procedimento (1 ou mais).",
    fonte=manual(183),
    codigo_glosa="1806",
    verificar=verificar,
)
