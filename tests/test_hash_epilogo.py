import hashlib
from pathlib import Path

import pytest
from lxml import etree

from tiss_auditoria.hash_epilogo import Codificacao, calcular_hash, conferir_hash

AMOSTRAS = sorted((Path(__file__).resolve().parents[1] / "spike" / "amostras").glob("*.xml"))
NS = "http://www.ans.gov.br/padroes/tiss/schemas"


def mensagem(conteudo: str, hash_informado: str) -> etree._Element:
    xml = (
        f'<ans:mensagemTISS xmlns:ans="{NS}">\n'
        f"<ans:cabecalho>{conteudo}</ans:cabecalho>\n"
        f"<ans:epilogo><ans:hash>{hash_informado}</ans:hash></ans:epilogo>\n"
        "</ans:mensagemTISS>"
    )
    return etree.fromstring(xml.encode("utf-8"))


def md5(texto: str, codificacao: str) -> str:
    return hashlib.md5(texto.encode(codificacao)).hexdigest()


def test_ha_amostras():
    assert AMOSTRAS


@pytest.mark.parametrize("caminho", AMOSTRAS, ids=lambda p: p.stem)
def test_amostras_do_spike_conferem_em_iso_8859_1(caminho):
    raiz = etree.parse(str(caminho)).getroot()
    assert conferir_hash(raiz) is Codificacao.ISO_8859_1


def test_hash_alterado_devolve_none():
    raiz = etree.parse(str(AMOSTRAS[0])).getroot()
    elemento = raiz.find(f".//{{{NS}}}epilogo/{{{NS}}}hash")
    elemento.text = "0" * 32
    assert conferir_hash(raiz) is None


def test_xml_com_acento_hash_em_utf_8_devolve_utf_8():
    texto = "Consulta médica"
    raiz = mensagem(f"<ans:a>{texto}</ans:a>", md5(texto, "utf-8"))
    assert md5(texto, "utf-8") != md5(texto, "iso-8859-1")
    assert conferir_hash(raiz) is Codificacao.UTF_8


def test_xml_com_acento_hash_em_iso_devolve_iso():
    texto = "Consulta médica"
    raiz = mensagem(f"<ans:a>{texto}</ans:a>", md5(texto, "iso-8859-1"))
    assert conferir_hash(raiz) is Codificacao.ISO_8859_1


def test_comentario_nao_entra_no_calculo():
    sem = mensagem("<ans:a>X</ans:a><ans:b>Y</ans:b>", md5("XY", "iso-8859-1"))
    com = mensagem(
        "<!-- comentario --><ans:a>X</ans:a><!-- outro --><ans:b>Y</ans:b>",
        md5("XY", "iso-8859-1"),
    )
    assert calcular_hash(com) == calcular_hash(sem) == md5("XY", "iso-8859-1")
    assert conferir_hash(com) is Codificacao.ISO_8859_1


def test_hash_informado_em_maiusculas_e_aceito():
    raiz = mensagem("<ans:a>X</ans:a>", md5("X", "iso-8859-1").upper())
    assert conferir_hash(raiz) is Codificacao.ISO_8859_1
