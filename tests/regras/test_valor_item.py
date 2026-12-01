from decimal import Decimal

from conftest import com_item_sadt, trocar_valor

from tiss_auditoria.regras.catalogo.valor_item import REGRA, TOLERANCIA_ARREDONDAMENTO


def test_passa_produto_exato_arredondado_e_consulta_sem_quantidade(lote_sadt, lote_consulta):
    assert REGRA.avaliar(lote_sadt) == ()
    assert REGRA.avaliar(lote_consulta) == ()
    # 3 x 3,33 x 0,70 = 6,993: 6,99 (arredondado) e 7,00 (um centavo acima) cabem na tolerância.
    item = lote_sadt.guias_sp_sadt[0].itens[0]
    for total in ("6.99", "7.00"):
        lote = com_item_sadt(
            lote_sadt,
            0,
            quantidade=trocar_valor(item.quantidade, 3),
            valor_unitario=trocar_valor(item.valor_unitario, Decimal("3.33")),
            fator_reducao_acrescimo=trocar_valor(item.fator_reducao_acrescimo, Decimal("0.70")),
            valor_total=trocar_valor(item.valor_total, Decimal(total)),
        )
        assert REGRA.avaliar(lote) == ()


def test_falha_total_diferente_de_quantidade_vezes_unitario(lote_sadt):
    item = lote_sadt.guias_sp_sadt[0].itens[2]  # 2 x 6,25 x 1,00 = 12,50
    lote = com_item_sadt(lote_sadt, 2, valor_total=trocar_valor(item.valor_total, Decimal("12.52")))
    (achado,) = REGRA.avaliar(lote)
    assert achado.campo == item.valor_total.caminho
    assert f"R$ {TOLERANCIA_ARREDONDAMENTO}" in achado.mensagem
    assert "R$ 12.52" in achado.mensagem
