import json
from decimal import Decimal
from pathlib import Path

import pytest
from pydantic import BaseModel, ValidationError

from tiss_auditoria.extracao import extrair
from tiss_auditoria.hash_epilogo import NS, Codificacao, conferir_hash
from tiss_auditoria.modelo import Campo, Lote
from tiss_auditoria.validacao_xsd import ler, validar

TESTES = Path(__file__).resolve().parent
FIXTURES = TESTES / "fixtures"
GOLDEN = TESTES / "golden" / "extracao"
LOTES = ("valido", "spsadt_valido")


def _conteudo(nome: str) -> bytes:
    return (FIXTURES / f"{nome}.xml").read_bytes()


def _extrair(nome: str) -> Lote:
    return extrair(ler(_conteudo(nome)))


def _campos(modelo: BaseModel):
    """Percorre o modelo e devolve todo `Campo` dele, em qualquer nível."""
    for nome in type(modelo).model_fields:
        valor = getattr(modelo, nome)
        for item in valor if isinstance(valor, tuple) else (valor,):
            if isinstance(item, Campo):
                yield item
            elif isinstance(item, BaseModel):
                yield from _campos(item)


def test_amostra_sp_sadt_valida_no_xsd_e_com_hash_conferido():
    conteudo = _conteudo("spsadt_valido")
    assert validar(conteudo) == ()
    assert conferir_hash(ler(conteudo).getroot()) is Codificacao.ISO_8859_1


@pytest.mark.parametrize("nome", LOTES)
def test_extracao_igual_ao_golden(nome):
    esperado = json.loads((GOLDEN / f"{nome}.json").read_text(encoding="utf-8"))
    assert _extrair(nome).model_dump(mode="json") == esperado


@pytest.mark.parametrize("nome", LOTES)
def test_caminho_de_cada_campo_aponta_para_o_elemento_de_origem(nome):
    arvore = ler(_conteudo(nome))
    campos = list(_campos(extrair(arvore)))
    assert campos
    for campo in campos:
        (elemento,) = arvore.xpath(campo.caminho, namespaces={"ans": NS})
        assert elemento.text.strip() == str(campo.valor)


def test_sp_sadt_tem_tres_itens_com_decimal_e_executante():
    (guia,) = _extrair("spsadt_valido").guias_sp_sadt
    assert len(guia.itens) == 3
    assert all(isinstance(i.valor_total.valor, Decimal) for i in guia.itens)
    assert sum(i.valor_total.valor for i in guia.itens) == guia.valor_total.valor == Decimal("30.00")
    assert guia.itens[2].quantidade.valor == 2
    assert guia.itens[0].profissionais_executantes[0].cbo.valor == "225125"
    assert guia.itens[1].valor_total.caminho.endswith("ans:procedimentoExecutado[2]/ans:valorTotal")


def test_consulta_extrai_executante_e_valor():
    (guia,) = _extrair("valido").guias_consulta
    assert guia.profissional_executante.conselho.valor == "06"
    assert guia.valor_total.valor == Decimal("150.00")
    assert _extrair("valido").guias_sp_sadt == ()


def test_modelos_sao_imutaveis():
    lote = _extrair("spsadt_valido")
    guia = lote.guias_sp_sadt[0]
    with pytest.raises(ValidationError):
        guia.numero_carteira = guia.numero_carteira
    with pytest.raises(ValidationError):
        guia.itens[0].valor_total.valor = Decimal(0)
    with pytest.raises(AttributeError):
        guia.itens.append(guia.itens[0])
