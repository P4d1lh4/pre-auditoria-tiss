from decimal import Decimal

from conftest import com_guia_sadt, trocar_valor

from tiss_auditoria.regras.catalogo.valor_procedimentos_guia import REGRA


def test_passa_total_de_procedimentos_igual_a_soma(lote_sadt, lote_consulta):
    assert REGRA.avaliar(lote_sadt) == ()
    assert REGRA.avaliar(lote_consulta) == ()
    assert REGRA.avaliar(com_guia_sadt(lote_sadt, valor_procedimentos=None)) == ()


def test_falha_total_de_procedimentos_diferente_da_soma(lote_sadt):
    campo = lote_sadt.guias_sp_sadt[0].valor_procedimentos
    lote = com_guia_sadt(lote_sadt, valor_procedimentos=trocar_valor(campo, Decimal("29.00")))
    (achado,) = REGRA.avaliar(lote)
    assert achado.campo == campo.caminho
    assert achado.codigo_glosa == "5042"
