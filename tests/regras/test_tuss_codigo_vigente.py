from datetime import date

import pytest
from conftest import (
    VigenciaEmMemoria,
    com_item_consulta,
    com_item_sadt,
    trocar_valor,
    vigencia_das_amostras,
)

from tiss_auditoria.regras.catalogo.tuss_codigo_vigente import REGRA

# 50000802 (tabela 22) tem fim de vigência em 2026-12-31 na TUSS 202609 (ADR 0002).
CODIGO_COM_FIM = "50000802"
ULTIMO_DIA = date(2026, 12, 31)
DIA_SEGUINTE = date(2027, 1, 1)
FALSO = VigenciaEmMemoria(
    {("22", CODIGO_COM_FIM): ((date(2020, 1, 1), ULTIMO_DIA, "termo sintético"),)}
)


def _consulta_em(lote_consulta, codigo: str, dia: date):
    guia = lote_consulta.guias_consulta[0]
    item = guia.itens[0]
    lote = com_item_consulta(lote_consulta, codigo=trocar_valor(item.codigo, codigo))
    nova = lote.guias_consulta[0].model_copy(
        update={"data_atendimento": trocar_valor(guia.data_atendimento, dia)}
    )
    return lote.model_copy(update={"guias_consulta": (nova,)})


# Consultor falso em memória


def test_passa_amostras_com_codigos_vigentes(lote_consulta, lote_sadt):
    assert REGRA.avaliar(lote_consulta, vigencia_das_amostras(lote_consulta)) == ()
    assert REGRA.avaliar(lote_sadt, vigencia_das_amostras(lote_sadt)) == ()


def test_passa_no_ultimo_dia_da_vigencia(lote_consulta):
    assert REGRA.avaliar(_consulta_em(lote_consulta, CODIGO_COM_FIM, ULTIMO_DIA), FALSO) == ()


def test_falha_no_dia_seguinte_ao_fim_da_vigencia(lote_consulta):
    lote = _consulta_em(lote_consulta, CODIGO_COM_FIM, DIA_SEGUINTE)
    (achado,) = REGRA.avaliar(lote, FALSO)
    assert achado.campo == lote.guias_consulta[0].itens[0].codigo.caminho
    assert "2027-01-01" in achado.mensagem
    assert achado.codigo_glosa == "1801"


def test_falha_sadt_usa_data_de_execucao_do_item(lote_sadt):
    # Vigente até a véspera da execução do item 3 (2026-11-04), e não depois.
    versoes = dict(vigencia_das_amostras(lote_sadt).versoes)
    item = lote_sadt.guias_sp_sadt[0].itens[2]
    versoes[("22", item.codigo.valor)] = ((date(2000, 1, 1), date(2026, 11, 3), "termo"),)
    (achado,) = REGRA.avaliar(lote_sadt, VigenciaEmMemoria(versoes))
    assert achado.campo == item.codigo.caminho
    assert item.data_execucao.caminho in achado.mensagem


def test_passa_sadt_sem_data_de_execucao_usa_a_de_solicitacao(lote_sadt):
    # Sem dataExecucao, a referência é a solicitação (2026-11-02), ainda dentro da vigência.
    versoes = dict(vigencia_das_amostras(lote_sadt).versoes)
    item = lote_sadt.guias_sp_sadt[0].itens[2]
    versoes[("22", item.codigo.valor)] = ((date(2000, 1, 1), date(2026, 11, 2), "termo"),)
    lote = com_item_sadt(lote_sadt, 2, data_execucao=None)
    assert REGRA.avaliar(lote, VigenciaEmMemoria(versoes)) == ()


def test_passa_tabela_propria_sem_consultar_codigo(lote_consulta):
    item = lote_consulta.guias_consulta[0].itens[0]
    lote = com_item_consulta(lote_consulta, tabela=trocar_valor(item.tabela, "98"))
    assert REGRA.avaliar(lote, VigenciaEmMemoria()) == ()


def test_falha_sem_consultor_de_vigencia(lote_consulta):
    with pytest.raises(ValueError, match="consultor de vigência"):
        REGRA.avaliar(lote_consulta)


# Carga real da TUSS 202609 (fixture de sessão em tests/conftest.py)


def test_passa_tuss_real_50000802_em_2026_12_31(lote_consulta, vigencia_tuss):
    lote = _consulta_em(lote_consulta, CODIGO_COM_FIM, ULTIMO_DIA)
    assert REGRA.avaliar(lote, vigencia_tuss) == ()


def test_falha_tuss_real_50000802_em_2027_01_01(lote_consulta, vigencia_tuss):
    lote = _consulta_em(lote_consulta, CODIGO_COM_FIM, DIA_SEGUINTE)
    (achado,) = REGRA.avaliar(lote, vigencia_tuss)
    assert achado.campo == lote.guias_consulta[0].itens[0].codigo.caminho


def test_falha_tuss_real_codigo_inexistente_na_tabela_22(lote_consulta, vigencia_tuss):
    lote = _consulta_em(lote_consulta, "99999999", date(2026, 11, 2))
    (achado,) = REGRA.avaliar(lote, vigencia_tuss)
    assert achado.severidade == "erro"
    assert achado.campo == (
        "/ans:mensagemTISS/ans:prestadorParaOperadora/ans:loteGuias/ans:guiasTISS/"
        "ans:guiaConsulta/ans:dadosAtendimento/ans:procedimento/ans:codigoProcedimento"
    )
    assert "99999999" in achado.mensagem


def test_passa_tuss_real_amostras_validas(lote_consulta, lote_sadt, vigencia_tuss):
    assert REGRA.avaliar(lote_consulta, vigencia_tuss) == ()
    assert REGRA.avaliar(lote_sadt, vigencia_tuss) == ()
