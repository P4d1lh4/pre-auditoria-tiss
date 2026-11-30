"""Hash do epílogo TISS: cálculo e conferência.

Regra do Componente Organizacional 202609 (item 148): MD5 em hexadecimal do conteúdo das tags,
concatenado da esquerda para a direita, sem nomes de elementos nem atributos.

Escopo fixado pela investigação de 2026-11-30 (ver spike/investigar_hash.py e o briefing):
- entra o texto de todo elemento folha, do cabeçalho até o fim do corpo; o <ans:hash> fica de fora;
- o espaço entre tags (indentação) não entra;
- comentários XML não entram (não são conteúdo de tag);
- bytes: o manual manda ISO-8859-1, mas há geradores em uso que fazem MD5 sobre UTF-8.
  Por isso a conferência aceita os dois e informa qual bateu.
- a comparação ignora maiúsculas e minúsculas; o cálculo devolve minúsculas.
"""
import hashlib
from enum import Enum

from lxml import etree

NS = "http://www.ans.gov.br/padroes/tiss/schemas"


class Codificacao(str, Enum):
    ISO_8859_1 = "iso-8859-1"
    UTF_8 = "utf-8"


def concatenar(raiz: etree._Element) -> str:
    partes = []
    for el in raiz.iter(tag=etree.Element):
        nome = etree.QName(el).localname
        if nome == "epilogo":
            break
        if len(el) == 0:
            partes.append(el.text or "")
    return "".join(partes)


def calcular_hash(raiz: etree._Element, codificacao: Codificacao = Codificacao.ISO_8859_1) -> str:
    return hashlib.md5(concatenar(raiz).encode(codificacao.value)).hexdigest()


def conferir_hash(raiz: etree._Element) -> Codificacao | None:
    """Devolve a codificação cujo hash bate com o do epílogo, ou None se nenhuma bater."""
    informado = raiz.findtext(f".//{{{NS}}}epilogo/{{{NS}}}hash")
    if not informado:
        return None
    informado = informado.strip().lower()
    for codificacao in Codificacao:
        try:
            if calcular_hash(raiz, codificacao) == informado:
                return codificacao
        except UnicodeEncodeError:
            continue
    return None
