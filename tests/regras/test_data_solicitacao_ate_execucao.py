from datetime import date

from conftest import com_guia_sadt, trocar_valor

from tiss_auditoria.regras.catalogo.data_solicitacao_ate_execucao import REGRA


def test_passa_solicitacao_antes_da_execucao_e_consulta_sem_datas(lote_sadt, lote_consulta):
    assert REGRA.avaliar(lote_sadt) == ()
    assert REGRA.avaliar(lote_consulta) == ()
    assert REGRA.avaliar(com_guia_sadt(lote_sadt, data_solicitacao=None)) == ()


def test_falha_solicitacao_depois_da_execucao(lote_sadt):
    guia = lote_sadt.guias_sp_sadt[0]
    lote = com_guia_sadt(
        lote_sadt, data_solicitacao=trocar_valor(guia.data_solicitacao, date(2026, 11, 4))
    )
    achados = REGRA.avaliar(lote)
    assert [a.campo for a in achados] == [
        guia.itens[0].data_execucao.caminho,
        guia.itens[1].data_execucao.caminho,
    ]
    assert "2026-11-04" in achados[0].mensagem
