"""Validação estrutural do lote contra o XSD do TISS, conforme o ADR 0001.

O `lxml` lê os bytes com o parser seguro e o `xmlschema` valida a árvore do `lxml`,
o que dá a linha (`sourceline`) de cada erro e continua depois de um erro de estrutura.
"""
from dataclasses import dataclass
from enum import StrEnum
from functools import cache

import xmlschema
from lxml import etree
from xmlschema.validators import XsdAtomicBuiltin, XsdEnumerationFacets, XsdFractionDigitsFacet

from tiss_auditoria.versao import XSD_RAIZ

PARSER_SEGURO = etree.XMLParser(resolve_entities=False, no_network=True, load_dtd=False)

MENSAGEM_GENERICA = "O conteúdo não segue o esquema TISS."


class TipoErro(StrEnum):
    LEITURA = "leitura"
    ESQUEMA = "esquema"


@dataclass(frozen=True, slots=True)
class ErroEstrutural:
    tipo: TipoErro
    linha: int | None
    caminho: str
    mensagem: str
    mensagem_original: str


@cache
def esquema() -> xmlschema.XMLSchema:
    """Esquema TISS da versão fixada em `versao.py`, carregado uma vez por processo."""
    return xmlschema.XMLSchema(str(XSD_RAIZ))


def ler(conteudo: bytes) -> etree._ElementTree:
    """Lê o XML como bytes, para o parser respeitar o encoding da declaração."""
    return etree.ElementTree(etree.fromstring(conteudo, PARSER_SEGURO))


def validar(conteudo: bytes) -> tuple[ErroEstrutural, ...]:
    """Devolve todos os erros estruturais do lote; tupla vazia quando ele é válido."""
    try:
        arvore = ler(conteudo)
    except etree.XMLSyntaxError as erro:
        return (_erro_de_leitura(erro),)
    return tuple(_erro_de_esquema(erro) for erro in esquema().iter_errors(arvore))


def _erro_de_leitura(erro: etree.XMLSyntaxError) -> ErroEstrutural:
    return ErroEstrutural(
        tipo=TipoErro.LEITURA,
        linha=erro.lineno,
        caminho="",
        mensagem="O arquivo não é um XML bem formado e não pôde ser lido.",
        mensagem_original=str(erro),
    )


def _erro_de_esquema(erro: xmlschema.XMLSchemaValidationError) -> ErroEstrutural:
    return ErroEstrutural(
        tipo=TipoErro.ESQUEMA,
        linha=erro.sourceline,
        caminho=erro.path or "",
        mensagem=_mensagem_em_portugues(erro),
        mensagem_original=erro.reason or erro.message,
    )


def _mensagem_em_portugues(erro: xmlschema.XMLSchemaValidationError) -> str:
    if isinstance(erro, xmlschema.XMLSchemaChildrenValidationError):
        return _mensagem_de_estrutura(erro)
    validador, valor = erro.validator, erro.obj
    if isinstance(validador, XsdEnumerationFacets):
        return f"O valor '{valor}' não está entre os valores permitidos pelo esquema."
    if isinstance(validador, XsdFractionDigitsFacet):
        return f"O valor '{valor}' tem mais de {validador.value} casas decimais."
    if isinstance(validador, XsdAtomicBuiltin):
        if validador.local_name == "decimal":
            return f"O valor '{valor}' não é um número decimal válido."
        if validador.local_name == "date":
            return f"A data '{valor}' é inválida."
    return MENSAGEM_GENERICA


def _mensagem_de_estrutura(erro: xmlschema.XMLSchemaChildrenValidationError) -> str:
    esperados = ", ".join(
        getattr(item, "local_name", None) or str(item) for item in (erro.expected or ())
    )
    pai = etree.QName(erro.elem).localname if erro.elem is not None else "elemento"
    if erro.invalid_tag is None:
        return f"O conteúdo de '{pai}' está incompleto. Falta: {esperados or 'não informado'}."
    inesperado = etree.QName(erro.invalid_tag).localname
    sufixo = f" Era esperado: {esperados}." if esperados else ""
    return f"O elemento '{inesperado}' não era esperado dentro de '{pai}'.{sufixo}"
