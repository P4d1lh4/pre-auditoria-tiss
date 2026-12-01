from datetime import time

from conftest import com_guia_sadt, trocar_valor

from tiss_auditoria.modelo import Campo
from tiss_auditoria.regras.apoio import irmao
from tiss_auditoria.regras.catalogo.sadt_hora_urgencia_condicionado import REGRA


def _urgencia(lote_sadt, com_horas: bool):
    guia = lote_sadt.guias_sp_sadt[0]

    def hora(item, elemento: str, valor: time) -> Campo | None:
        caminho = irmao(item.data_execucao.caminho, elemento)
        return Campo(valor=valor, caminho=caminho) if com_horas else None

    itens = tuple(
        item.model_copy(
            update={
                "hora_inicial": hora(item, "ans:horaInicial", time(10)),
                "hora_final": hora(item, "ans:horaFinal", time(11)),
            }
        )
        for item in guia.itens
    )
    return com_guia_sadt(
        lote_sadt,
        carater_atendimento=trocar_valor(guia.carater_atendimento, "2"),
        itens=itens,
    )


def test_passa_eletiva_sem_horas_e_urgencia_com_horas(lote_sadt):
    assert REGRA.avaliar(lote_sadt) == ()  # caráter 1 (eletiva), sem horas
    assert REGRA.avaliar(_urgencia(lote_sadt, com_horas=True)) == ()


def test_falha_urgencia_sem_horas(lote_sadt):
    achados = REGRA.avaliar(_urgencia(lote_sadt, com_horas=False))
    assert len(achados) == 6  # 3 procedimentos x (hora inicial, hora final)
    assert achados[0].campo.endswith("ans:procedimentoExecutado[1]/ans:horaInicial")
    assert achados[1].campo.endswith("ans:procedimentoExecutado[1]/ans:horaFinal")
