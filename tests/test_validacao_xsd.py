import dataclasses
from pathlib import Path

import pytest
import xmlschema
from lxml import etree

from tiss_auditoria import validacao_xsd
from tiss_auditoria.validacao_xsd import TipoErro, validar

FIXTURES = Path(__file__).resolve().parent / "fixtures"

# Números de erros que spike/comparar.py mostra para o xmlschema em cada amostra.
ERROS_ESPERADOS = {
    "cbo_999999_desconhecido.xml": 0,
    "cbo_fora_do_dominio.xml": 1,
    "data_invalida.xml": 1,
    "estrutura_e_valor.xml": 2,
    "obrigatorio_faltando_e_valor.xml": 2,
    "spsadt_valido.xml": 0,
    "tabela_invalida.xml": 1,
    "valido.xml": 0,
    "valor_com_3_casas.xml": 1,
    "varios_erros.xml": 4,
}


def _validar_fixture(nome: str):
    return validar((FIXTURES / nome).read_bytes())


def test_todas_as_amostras_tem_numero_esperado():
    assert sorted(p.name for p in FIXTURES.glob("*.xml")) == sorted(ERROS_ESPERADOS)


@pytest.mark.parametrize(("nome", "quantidade"), ERROS_ESPERADOS.items())
def test_numero_de_erros_por_amostra(nome, quantidade):
    assert len(_validar_fixture(nome)) == quantidade


@pytest.mark.parametrize("nome", [n for n, q in ERROS_ESPERADOS.items() if q])
def test_cada_erro_tem_linha_caminho_e_mensagens(nome):
    for erro in _validar_fixture(nome):
        assert erro.tipo is TipoErro.ESQUEMA
        assert isinstance(erro.linha, int) and erro.linha > 0
        assert erro.caminho.startswith("/ans:mensagemTISS/")
        assert erro.mensagem and erro.mensagem != erro.mensagem_original
        assert erro.mensagem_original


def test_mensagens_em_portugues_por_tipo_de_erro():
    mensagens = {
        nome: [e.mensagem for e in _validar_fixture(nome)]
        for nome in (
            "cbo_fora_do_dominio.xml",
            "data_invalida.xml",
            "valor_com_3_casas.xml",
            "estrutura_e_valor.xml",
            "obrigatorio_faltando_e_valor.xml",
        )
    }
    assert "não está entre os valores permitidos" in mensagens["cbo_fora_do_dominio.xml"][0]
    assert "data '2026-02-30' é inválida" in mensagens["data_invalida.xml"][0]
    assert "mais de 2 casas decimais" in mensagens["valor_com_3_casas.xml"][0]
    estrutura = " ".join(mensagens["estrutura_e_valor.xml"])
    assert "'dadosAtendimento' não era esperado" in estrutura
    assert "indicacaoAcidente" in estrutura
    assert "não é um número decimal válido" in estrutura
    assert "'contratadoExecutante' está incompleto. Falta: CNES" in " ".join(
        mensagens["obrigatorio_faltando_e_valor.xml"]
    )


def test_linha_e_caminho_do_erro_de_valor():
    (erro,) = _validar_fixture("tabela_invalida.xml")
    assert erro.linha == 16
    assert erro.caminho.endswith("/ans:procedimento/ans:codigoTabela")


def test_erro_e_imutavel():
    (erro,) = _validar_fixture("tabela_invalida.xml")
    with pytest.raises(dataclasses.FrozenInstanceError):
        erro.linha = 1


def test_xml_malformado_vira_erro_de_leitura_com_linha():
    erros = validar(b'<?xml version="1.0"?>\n<a>\n<b></a>')
    assert len(erros) == 1
    (erro,) = erros
    assert erro.tipo is TipoErro.LEITURA
    assert erro.linha == 3
    assert erro.mensagem and erro.mensagem_original


def test_entidade_externa_nao_le_arquivo_local(tmp_path):
    segredo = tmp_path / "segredo.txt"
    segredo.write_text("SEGREDO-LOCAL")
    xml = (
        b'<?xml version="1.0"?><!DOCTYPE r [<!ENTITY e SYSTEM "'
        + segredo.resolve().as_uri().encode()
        + b'">]><r>&e;</r>'
    )
    try:
        lido = etree.tostring(validacao_xsd.ler(xml))
    except etree.XMLSyntaxError:
        lido = b""
    assert b"SEGREDO-LOCAL" not in lido
    for erro in validar(xml):
        assert "SEGREDO-LOCAL" not in erro.mensagem + erro.mensagem_original


def test_esquema_carregado_uma_vez_por_processo(monkeypatch):
    original = xmlschema.XMLSchema
    cargas = []

    def contar(*args, **kwargs):
        cargas.append(args)
        return original(*args, **kwargs)

    validacao_xsd.esquema.cache_clear()
    monkeypatch.setattr(validacao_xsd.xmlschema, "XMLSchema", contar)
    try:
        _validar_fixture("valido.xml")
        _validar_fixture("varios_erros.xml")
        assert validacao_xsd.esquema() is validacao_xsd.esquema()
        assert len(cargas) == 1
    finally:
        validacao_xsd.esquema.cache_clear()
