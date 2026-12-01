from conftest import com_guia_sadt, trocar_valor

from tiss_auditoria.modelo import Campo
from tiss_auditoria.regras.apoio import irmao
from tiss_auditoria.regras.catalogo.sadt_tipo_consulta_condicionado import REGRA


def _atendimento_consulta(lote_sadt, tipo_consulta):
    guia = lote_sadt.guias_sp_sadt[0]
    return com_guia_sadt(
        lote_sadt,
        tipo_atendimento=trocar_valor(guia.tipo_atendimento, "04"),
        tipo_consulta=tipo_consulta,
    )


def test_passa_tipo_consulta_informado_ou_atendimento_nao_consulta(lote_sadt):
    assert REGRA.avaliar(lote_sadt) == ()  # tipo de atendimento 23, sem tipo de consulta
    caminho = irmao(lote_sadt.guias_sp_sadt[0].tipo_atendimento.caminho, "ans:tipoConsulta")
    informado = Campo(valor="1", caminho=caminho)
    assert REGRA.avaliar(_atendimento_consulta(lote_sadt, informado)) == ()


def test_falha_atendimento_consulta_sem_tipo_de_consulta(lote_sadt):
    (achado,) = REGRA.avaliar(_atendimento_consulta(lote_sadt, None))
    assert achado.campo.endswith("/ans:dadosAtendimento/ans:tipoConsulta")
