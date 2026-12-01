from conftest import trocar_valor

from tiss_auditoria.regras.catalogo.guia_repetida_no_lote import REGRA


def _lote_com_duas_guias(lote_consulta, lote_sadt, numero_sadt: str):
    sadt = lote_sadt.guias_sp_sadt[0]
    sadt = sadt.model_copy(
        update={"numero_guia_prestador": trocar_valor(sadt.numero_guia_prestador, numero_sadt)}
    )
    return lote_consulta.model_copy(update={"guias_sp_sadt": (sadt,)})


def test_passa_numeros_distintos(lote_consulta, lote_sadt):
    assert REGRA.avaliar(lote_sadt) == ()
    assert REGRA.avaliar(_lote_com_duas_guias(lote_consulta, lote_sadt, "S0001")) == ()


def test_falha_numero_repetido_entre_consulta_e_sp_sadt(lote_consulta, lote_sadt):
    numero = lote_consulta.guias_consulta[0].numero_guia_prestador
    lote = _lote_com_duas_guias(lote_consulta, lote_sadt, numero.valor)
    (achado,) = REGRA.avaliar(lote)
    assert achado.campo == lote.guias_sp_sadt[0].numero_guia_prestador.caminho
    assert numero.caminho in achado.mensagem
