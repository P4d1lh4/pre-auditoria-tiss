"""SP/SADT de urgência ou emergência precisa da hora inicial e final de cada procedimento.

O XSD deixa `horaInicial` e `horaFinal` opcionais (minOccurs=0). O manual marca as duas como
"Condicionado. Deve ser preenchido sempre que houver procedimento realizado sendo informado e
tratar-se de atendimento de urgência ou emergência" (p. 183 do PDF, mensagem loteGuias; p. 527,
legenda da guia, campos 37 e 38). Urgência/Emergência é o código 2 do caráter do atendimento
(tabela de domínio 23; comentário de `dm_caraterAtendimento` no XSD da versão de `versao.py`).
"""
from collections.abc import Iterator

from tiss_auditoria.modelo import Lote
from tiss_auditoria.regras.apoio import irmao, manual
from tiss_auditoria.regras.motor import Ocorrencia, Regra, Severidade

CARATER_URGENCIA_EMERGENCIA = "2"


def verificar(lote: Lote) -> Iterator[Ocorrencia]:
    for guia in lote.guias_sp_sadt:
        if guia.carater_atendimento.valor != CARATER_URGENCIA_EMERGENCIA:
            continue
        for item in guia.itens:
            if item.data_execucao is None:
                continue
            ausentes = (
                ("ans:horaInicial", item.hora_inicial),
                ("ans:horaFinal", item.hora_final),
            )
            for elemento, hora in ausentes:
                if hora is None:
                    yield Ocorrencia(
                        campo=irmao(item.data_execucao.caminho, elemento),
                        detalhe=f"Atendimento de urgência/emergência sem {elemento}.",
                    )


REGRA = Regra(
    id="sadt-hora-urgencia-condicionado",
    severidade=Severidade.ERRO,
    campo="ans:procedimentoExecutado/ans:horaInicial e ans:horaFinal",
    mensagem="Hora inicial e final do procedimento obrigatórias em urgência ou emergência.",
    correcao="Informe a hora inicial e a hora final de cada procedimento realizado.",
    fonte=manual(183, 527),
    codigo_glosa=None,
    verificar=verificar,
)
