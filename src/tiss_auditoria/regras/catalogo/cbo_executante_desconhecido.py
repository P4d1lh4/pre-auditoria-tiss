"""CBO 999999 ("desconhecido ou não informado") no profissional executante vira aviso.

O XSD já confere se o CBO pertence ao domínio (dm_CBOS); esta regra não repete essa checagem.
Na tabela 24 da TUSS, 999999 é "CBO do prestador solicitante desconhecido ou não informado", e
o manual (p. 321 do PDF) diz que esse código só serve quando o executante não consegue o CBO do
solicitante. No executante ele indica CBO não informado. Executante: na consulta, o profissional
executante da guia; na SP/SADT, cada profissional da equipe de cada procedimento. O CBO do
solicitante não é conferido, porque é nele que o 999999 tem uso previsto.
"""
from collections.abc import Iterator

from tiss_auditoria.modelo import Lote, Profissional
from tiss_auditoria.regras.apoio import manual, tuss
from tiss_auditoria.regras.motor import Ocorrencia, Regra, Severidade

CBO_DESCONHECIDO = "999999"


def _executantes(lote: Lote) -> Iterator[Profissional]:
    for consulta in lote.guias_consulta:
        yield consulta.profissional_executante
    for sadt in lote.guias_sp_sadt:
        for item in sadt.itens:
            yield from item.profissionais_executantes


def verificar(lote: Lote) -> Iterator[Ocorrencia]:
    for profissional in _executantes(lote):
        if profissional.cbo.valor == CBO_DESCONHECIDO:
            yield Ocorrencia(
                campo=profissional.cbo.caminho,
                detalhe=f"CBO informado: {CBO_DESCONHECIDO}.",
            )


REGRA = Regra(
    id="cbo-executante-desconhecido",
    severidade=Severidade.AVISO,
    campo="ans:CBOS do profissional executante",
    mensagem="CBO do executante informado como desconhecido ou não informado (999999).",
    correcao="Informe o CBO do profissional que executou o procedimento.",
    fonte=f"{tuss('24')}; {manual(185, 321, 472)}",
    codigo_glosa=None,
    verificar=verificar,
)
