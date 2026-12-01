from decimal import Decimal

from conftest import com_guia_sadt, trocar_valor

from tiss_auditoria.modelo import Campo
from tiss_auditoria.regras.apoio import TOLERANCIA_SOMA
from tiss_auditoria.regras.catalogo.valor_total_guia import REGRA


def test_passa_total_igual_a_soma_com_outras_parcelas(lote_sadt, lote_consulta):
    assert REGRA.avaliar(lote_sadt) == ()
    assert REGRA.avaliar(lote_consulta) == ()
    guia = lote_sadt.guias_sp_sadt[0]
    materiais = Campo(
        valor=Decimal("4.00"), caminho=guia.valor_total.caminho.replace("Geral", "Materiais")
    )
    lote = com_guia_sadt(
        lote_sadt,
        valor_outras_parcelas=(materiais,),
        valor_total=trocar_valor(guia.valor_total, Decimal("34.00")),
    )
    assert REGRA.avaliar(lote) == ()


def test_falha_total_diferente_da_soma_por_um_centavo(lote_sadt):
    guia = lote_sadt.guias_sp_sadt[0]
    lote = com_guia_sadt(lote_sadt, valor_total=trocar_valor(guia.valor_total, Decimal("30.01")))
    (achado,) = REGRA.avaliar(lote)
    assert achado.campo == guia.valor_total.caminho
    assert achado.codigo_glosa == "5042"
    assert f"R$ {TOLERANCIA_SOMA}" in achado.mensagem
