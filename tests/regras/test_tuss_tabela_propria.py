import pytest
from conftest import com_item_consulta, com_item_sadt, trocar_valor

from tiss_auditoria.regras.catalogo.tuss_tabela_propria import REGRA
from tiss_auditoria.regras.motor import Severidade


def test_passa_procedimento_na_tabela_22(lote_consulta, lote_sadt):
    assert REGRA.avaliar(lote_consulta) == ()
    assert REGRA.avaliar(lote_sadt) == ()


def test_falha_tabela_98_gera_aviso_e_nao_erro(lote_sadt):
    item = lote_sadt.guias_sp_sadt[0].itens[0]
    lote = com_item_sadt(lote_sadt, 0, tabela=trocar_valor(item.tabela, "98"))
    (achado,) = REGRA.avaliar(lote)
    assert achado.severidade is Severidade.AVISO
    assert achado.campo == item.tabela.caminho
    assert "98" in achado.mensagem


@pytest.mark.parametrize("tabela", ["90", "00"])
def test_falha_outras_tabelas_proprias_geram_aviso(lote_consulta, tabela):
    item = lote_consulta.guias_consulta[0].itens[0]
    lote = com_item_consulta(lote_consulta, tabela=trocar_valor(item.tabela, tabela))
    (achado,) = REGRA.avaliar(lote)
    assert achado.severidade is Severidade.AVISO
