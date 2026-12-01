from conftest import com_item_sadt, trocar_valor

from tiss_auditoria.regras.catalogo.quantidade_positiva import REGRA


def test_passa_quantidades_positivas_e_consulta_sem_quantidade(lote_sadt, lote_consulta):
    assert REGRA.avaliar(lote_sadt) == ()
    assert lote_consulta.guias_consulta[0].itens[0].quantidade is None
    assert REGRA.avaliar(lote_consulta) == ()


def test_falha_quantidade_zero(lote_sadt):
    item = lote_sadt.guias_sp_sadt[0].itens[2]
    lote = com_item_sadt(lote_sadt, 2, quantidade=trocar_valor(item.quantidade, 0))
    (achado,) = REGRA.avaliar(lote)
    assert achado.campo == item.quantidade.caminho
    assert achado.codigo_glosa == "1806"
