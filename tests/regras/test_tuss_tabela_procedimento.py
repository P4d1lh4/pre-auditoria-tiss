import pytest
from conftest import com_item_consulta, com_item_sadt, trocar_valor

from tiss_auditoria.regras.catalogo.tuss_tabela_procedimento import REGRA


@pytest.mark.parametrize("tabela", ["22", "90", "98", "00"])
def test_passa_procedimento_em_tabela_22_ou_propria(lote_consulta, tabela):
    item = lote_consulta.guias_consulta[0].itens[0]
    lote = com_item_consulta(lote_consulta, tabela=trocar_valor(item.tabela, tabela))
    assert REGRA.avaliar(lote) == ()


def test_passa_amostras(lote_consulta, lote_sadt):
    assert REGRA.avaliar(lote_consulta) == ()
    assert REGRA.avaliar(lote_sadt) == ()


@pytest.mark.parametrize("tabela", ["18", "19", "20"])
def test_falha_procedimento_em_tabela_de_taxa_material_ou_medicamento(lote_sadt, tabela):
    item = lote_sadt.guias_sp_sadt[0].itens[1]
    lote = com_item_sadt(lote_sadt, 1, tabela=trocar_valor(item.tabela, tabela))
    (achado,) = REGRA.avaliar(lote)
    assert achado.severidade == "erro"
    assert achado.campo == item.tabela.caminho
    assert achado.codigo_glosa == "3150"
