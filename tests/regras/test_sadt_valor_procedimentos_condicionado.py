from conftest import com_guia_sadt

from tiss_auditoria.regras.catalogo.sadt_valor_procedimentos_condicionado import REGRA


def test_passa_total_de_procedimentos_informado_ou_guia_sem_procedimento(lote_sadt):
    assert REGRA.avaliar(lote_sadt) == ()
    assert REGRA.avaliar(com_guia_sadt(lote_sadt, itens=(), valor_procedimentos=None)) == ()


def test_falha_procedimento_cobrado_sem_total_de_procedimentos(lote_sadt):
    (achado,) = REGRA.avaliar(com_guia_sadt(lote_sadt, valor_procedimentos=None))
    assert achado.campo == lote_sadt.guias_sp_sadt[0].valor_procedimentos.caminho
