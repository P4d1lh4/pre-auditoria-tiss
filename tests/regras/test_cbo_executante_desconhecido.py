from conftest import FIXTURES, com_item_sadt, trocar_valor

from tiss_auditoria.extracao import extrair
from tiss_auditoria.regras.catalogo.cbo_executante_desconhecido import REGRA
from tiss_auditoria.regras.motor import Severidade
from tiss_auditoria.validacao_xsd import ler


def test_passa_executantes_com_cbo_informado(lote_consulta, lote_sadt):
    assert REGRA.avaliar(lote_consulta) == ()
    assert REGRA.avaliar(lote_sadt) == ()


def test_passa_solicitante_com_999999_nao_e_conferido(lote_sadt):
    guia = lote_sadt.guias_sp_sadt[0]
    solicitante = guia.profissional_solicitante
    novo = solicitante.model_copy(update={"cbo": trocar_valor(solicitante.cbo, "999999")})
    lote = lote_sadt.model_copy(
        update={"guias_sp_sadt": (guia.model_copy(update={"profissional_solicitante": novo}),)}
    )
    assert REGRA.avaliar(lote) == ()


def test_falha_consulta_com_cbo_999999_gera_aviso():
    lote = extrair(ler((FIXTURES / "cbo_999999_desconhecido.xml").read_bytes()))
    (achado,) = REGRA.avaliar(lote)
    assert achado.severidade is Severidade.AVISO
    assert achado.campo == lote.guias_consulta[0].profissional_executante.cbo.caminho


def test_falha_sadt_executante_com_cbo_999999(lote_sadt):
    item = lote_sadt.guias_sp_sadt[0].itens[1]
    (executante,) = item.profissionais_executantes
    novo = executante.model_copy(update={"cbo": trocar_valor(executante.cbo, "999999")})
    lote = com_item_sadt(lote_sadt, 1, profissionais_executantes=(novo,))
    (achado,) = REGRA.avaliar(lote)
    assert achado.campo == executante.cbo.caminho
