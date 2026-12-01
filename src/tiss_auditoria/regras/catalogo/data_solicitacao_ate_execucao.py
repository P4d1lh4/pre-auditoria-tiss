"""Na SP/SADT, a data de solicitação não pode ser posterior à data de execução de um item.

Consulta não tem data de solicitação; SP/SADT sem `dataSolicitacao` (opcional no XSD) não é
conferida.
"""
from collections.abc import Iterator

from tiss_auditoria.modelo import Lote
from tiss_auditoria.regras.apoio import manual
from tiss_auditoria.regras.motor import Ocorrencia, Regra, Severidade


def verificar(lote: Lote) -> Iterator[Ocorrencia]:
    for guia in lote.guias_sp_sadt:
        if guia.data_solicitacao is None:
            continue
        solicitacao = guia.data_solicitacao.valor
        for item in guia.itens:
            execucao = item.data_execucao
            if execucao is not None and execucao.valor < solicitacao:
                yield Ocorrencia(
                    campo=execucao.caminho,
                    detalhe=f"Solicitação em {solicitacao}, execução em {execucao.valor}.",
                )


REGRA = Regra(
    id="data-solicitacao-ate-execucao",
    severidade=Severidade.ERRO,
    campo="ans:dadosSolicitacao/ans:dataSolicitacao e ans:procedimentoExecutado/ans:dataExecucao",
    mensagem="Procedimento executado antes da data de solicitação.",
    correcao="Corrija a data de solicitação ou a data de execução do procedimento.",
    fonte=manual(181, 183),
    codigo_glosa=None,
    verificar=verificar,
)
