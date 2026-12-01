"""SP/SADT com procedimento cobrado precisa informar o total de procedimentos.

O XSD deixa `valorProcedimentos` opcional (minOccurs=0). O manual o marca como "Condicionado.
Deve ser preenchido caso haja procedimento cobrado" (p. 185 do PDF, mensagem loteGuias; p. 530,
legenda da guia, campo 59).
"""
from collections.abc import Iterator

from tiss_auditoria.modelo import Lote
from tiss_auditoria.regras.apoio import irmao, manual
from tiss_auditoria.regras.motor import Ocorrencia, Regra, Severidade


def verificar(lote: Lote) -> Iterator[Ocorrencia]:
    for guia in lote.guias_sp_sadt:
        if guia.itens and guia.valor_procedimentos is None:
            yield Ocorrencia(
                campo=irmao(guia.valor_total.caminho, "ans:valorProcedimentos"),
                detalhe=f"Guia com {len(guia.itens)} procedimento(s) sem total de procedimentos.",
            )


REGRA = Regra(
    id="sadt-valor-procedimentos-condicionado",
    severidade=Severidade.ERRO,
    campo="ans:valorTotal/ans:valorProcedimentos",
    mensagem="Total de procedimentos obrigatório quando a guia cobra procedimento.",
    correcao="Informe em valorProcedimentos a soma dos valores totais dos procedimentos.",
    fonte=manual(185, 530),
    codigo_glosa=None,
    verificar=verificar,
)
