"""SP/SADT com tipo de atendimento Consulta precisa informar o tipo de consulta.

O XSD deixa `tipoConsulta` opcional (minOccurs=0). O manual o marca como "Condicionado. Deve ser
preenchido caso o campo Tipo de Atendimento seja igual a Consulta" (p. 182 do PDF, mensagem
loteGuias; p. 526, legenda da guia, campo 34). Consulta é o código 04 da tabela de domínio 50
(comentário de `dm_tipoAtendimento` no XSD da versão de `versao.py`).
"""
from collections.abc import Iterator

from tiss_auditoria.modelo import Lote
from tiss_auditoria.regras.apoio import irmao, manual
from tiss_auditoria.regras.motor import Ocorrencia, Regra, Severidade

TIPO_ATENDIMENTO_CONSULTA = "04"


def verificar(lote: Lote) -> Iterator[Ocorrencia]:
    for guia in lote.guias_sp_sadt:
        tipo = guia.tipo_atendimento
        if tipo.valor == TIPO_ATENDIMENTO_CONSULTA and guia.tipo_consulta is None:
            yield Ocorrencia(
                campo=irmao(tipo.caminho, "ans:tipoConsulta"),
                detalhe=f"Tipo de atendimento {tipo.valor} (Consulta) sem tipo de consulta.",
            )


REGRA = Regra(
    id="sadt-tipo-consulta-condicionado",
    severidade=Severidade.ERRO,
    campo="ans:dadosAtendimento/ans:tipoConsulta",
    mensagem="Tipo de consulta obrigatório quando o tipo de atendimento é Consulta.",
    correcao="Informe o tipo de consulta (tabela de domínio 52) ou corrija o tipo de atendimento.",
    fonte=manual(182, 526),
    codigo_glosa=None,
    verificar=verificar,
)
