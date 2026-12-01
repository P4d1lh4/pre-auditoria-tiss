"""Auditoria de um lote: ler -> XSD -> hash do epílogo -> extração -> regras -> relatório.

Se o XSD falhar, o relatório traz os erros estruturais e as regras não rodam (a extração só
aceita árvore válida). Decisões do formato no ADR 0005.

Os logs registram só nome do arquivo, contagens, situação e tempo; nunca valor de campo da guia.
"""
import logging
import time
from collections.abc import Callable, Iterable

from lxml import etree

from tiss_auditoria.extracao import LOTE, NAMESPACES, extrair
from tiss_auditoria.hash_epilogo import NS, Codificacao, conferir_hash
from tiss_auditoria.regras import Achado, ConsultorVigencia, Severidade, registro_padrao
from tiss_auditoria.regras.apoio import tuss
from tiss_auditoria.relatorio import (
    FORMATO,
    VERSAO_FORMATO,
    AchadoRelatorio,
    BlocoLote,
    ErroEstruturalRelatorio,
    GuiaRelatorio,
    Relatorio,
    Situacao,
    SituacaoHash,
    TipoGuia,
    ordenar,
    resumir,
)
from tiss_auditoria.validacao_xsd import ErroEstrutural, TipoErro, ler, validar
from tiss_auditoria.versao import COMPETENCIA_TUSS, VERSAO_TISS

log = logging.getLogger(__name__)

# Regras cujo achado é do lote, não de uma guia, mesmo apontando um campo dentro de uma guia.
REGRAS_DO_LOTE = frozenset({"guia-repetida-no-lote"})

# TUSS 38 202609: 5002 "NÃO FOI POSSÍVEL VALIDAR O ARQUIVO XML";
# 5014 "CÓDIGO HASH INVÁLIDO. MENSAGEM PODE ESTAR CORROMPIDA". Ver ADR 0005.
GLOSA_XML_INVALIDO = "5002"
GLOSA_HASH_INVALIDO = "5014"

FONTE_HASH = "Padrão TISS, Componente Organizacional 202609, item 148"
HASH_DIVERGENTE = "hash-epilogo-divergente"
HASH_UTF_8 = "hash-epilogo-utf-8"

GUIAS = " | ".join(
    f"{LOTE}/ans:guiasTISS/ans:{tag}" for tag in ("guiaConsulta", "guiaSP-SADT")
)
NUMERO_GUIA = " | ".join(
    f"ans:{cabecalho}/ans:numeroGuiaPrestador" for cabecalho in ("cabecalhoConsulta", "cabecalhoGuia")
)
TIPO_GUIA = {"guiaConsulta": TipoGuia.CONSULTA, "guiaSP-SADT": TipoGuia.SP_SADT}
SITUACAO_HASH = {
    Codificacao.ISO_8859_1: SituacaoHash.CONFERE_ISO_8859_1,
    Codificacao.UTF_8: SituacaoHash.CONFERE_UTF_8,
    None: SituacaoHash.NAO_CONFERE,
}


def auditar(
    conteudo: bytes, arquivo: str, obter_vigencia: Callable[[], ConsultorVigencia]
) -> Relatorio:
    """Audita o lote. `obter_vigencia` só é chamada se as regras rodarem (a carga leva ~4 s)."""
    inicio = time.perf_counter()
    log.info("Auditando %s (%d bytes).", arquivo, len(conteudo))
    erros = validar(conteudo)
    log.info("%s: %d erro(s) estrutural(is).", arquivo, len(erros))
    if any(erro.tipo is TipoErro.LEITURA for erro in erros):
        log.warning("%s: XML malformado; o lote não foi lido.", arquivo)
        lote = _bloco_lote(None, SituacaoHash.NAO_CONFERIDO, False, erros, ())
        return _relatorio(arquivo, lote, (), Situacao.FALHA_LEITURA)

    arvore = ler(conteudo)
    situacao_hash = SITUACAO_HASH[conferir_hash(arvore.getroot())]
    log.info("%s: hash do epílogo %s.", arquivo, situacao_hash.value)
    achados_hash = _achados_do_hash(arvore, situacao_hash)
    if erros:
        lote = _bloco_lote(None, situacao_hash, False, erros, achados_hash)
        relatorio = _relatorio(arquivo, lote, (), None)
    else:
        modelo = extrair(arvore)
        achados = registro_padrao().avaliar(modelo, obter_vigencia())
        do_lote, guias = _agrupar(arvore, achados)
        lote = _bloco_lote(
            modelo.numero_lote.valor, situacao_hash, True, (), [*achados_hash, *do_lote]
        )
        relatorio = _relatorio(arquivo, lote, guias, None)
        log.info("%s: %d guia(s), %d achado(s) de regra.", arquivo, len(guias), len(achados))
    log.info(
        "%s: %s em %.2f s.", arquivo, relatorio.situacao.value, time.perf_counter() - inicio
    )
    return relatorio


def _relatorio(
    arquivo: str,
    lote: BlocoLote,
    guias: tuple[GuiaRelatorio, ...],
    situacao: Situacao | None,
) -> Relatorio:
    resumo = resumir(lote, guias)
    if situacao is None:
        situacao = Situacao.COM_ERROS if resumo.erros else Situacao.SEM_ERROS
    return Relatorio(
        formato=FORMATO,
        versao_formato=VERSAO_FORMATO,
        versao_tiss=VERSAO_TISS,
        competencia_tuss=COMPETENCIA_TUSS,
        arquivo=arquivo,
        situacao=situacao,
        resumo=resumo,
        lote=lote,
        guias=guias,
    )


def _bloco_lote(
    numero_lote: str | None,
    situacao_hash: SituacaoHash,
    regras_avaliadas: bool,
    erros: Iterable[ErroEstrutural],
    achados: Iterable[AchadoRelatorio],
) -> BlocoLote:
    return BlocoLote(
        numero_lote=numero_lote,
        hash_epilogo=situacao_hash,
        regras_avaliadas=regras_avaliadas,
        erros_estruturais=tuple(_erro_estrutural(erro) for erro in erros),
        achados=ordenar(list(achados)),
    )


def _erro_estrutural(erro: ErroEstrutural) -> ErroEstruturalRelatorio:
    return ErroEstruturalRelatorio(
        tipo=erro.tipo,
        linha=erro.linha,
        caminho=erro.caminho,
        motivo=erro.mensagem,
        detalhe_tecnico=erro.mensagem_original,
        codigo_glosa_tuss_38=GLOSA_XML_INVALIDO,
    )


def _achados_do_hash(
    arvore: etree._ElementTree, situacao: SituacaoHash
) -> tuple[AchadoRelatorio, ...]:
    if situacao is SituacaoHash.CONFERE_ISO_8859_1:
        return ()
    elemento = arvore.getroot().find(f".//{{{NS}}}epilogo/{{{NS}}}hash")
    campo = arvore.getpath(elemento) if elemento is not None else "ans:epilogo/ans:hash"
    linha = elemento.sourceline if elemento is not None else None
    if situacao is SituacaoHash.CONFERE_UTF_8:
        return (
            AchadoRelatorio(
                regra=HASH_UTF_8,
                severidade=Severidade.AVISO,
                campo=campo,
                linha=linha,
                motivo=(
                    "O hash do epílogo só confere com o MD5 calculado sobre o conteúdo em UTF-8;"
                    " o padrão manda calcular em ISO-8859-1."
                ),
                correcao="Calcule o hash MD5 sobre o conteúdo das tags codificado em ISO-8859-1.",
                codigo_glosa_tuss_38=None,
                fonte=FONTE_HASH,
            ),
        )
    return (
        AchadoRelatorio(
            regra=HASH_DIVERGENTE,
            severidade=Severidade.ERRO,
            campo=campo,
            linha=linha,
            motivo=(
                "O hash do epílogo não confere com o conteúdo da mensagem"
                " (MD5 calculado em ISO-8859-1 e em UTF-8)."
            ),
            correcao=(
                "Recalcule o hash MD5 do conteúdo das tags, em ISO-8859-1, depois da última"
                " alteração do arquivo."
            ),
            codigo_glosa_tuss_38=GLOSA_HASH_INVALIDO,
            fonte=f"{FONTE_HASH}; {tuss('38')}",
        ),
    )


def _agrupar(
    arvore: etree._ElementTree, achados: Iterable[Achado]
) -> tuple[tuple[AchadoRelatorio, ...], tuple[GuiaRelatorio, ...]]:
    """Separa os achados do lote e os de cada guia (pelo caminho XML do campo)."""
    elementos = arvore.getroot().xpath(GUIAS, namespaces=NAMESPACES)
    caminhos = [arvore.getpath(el) for el in elementos]

    def guia_de(achado: Achado) -> str | None:
        if achado.regra_id in REGRAS_DO_LOTE:
            return None
        return next((c for c in caminhos if achado.campo.startswith(f"{c}/")), None)

    convertidos = [(guia_de(a), _achado(arvore, a)) for a in achados]
    do_lote = tuple(a for guia, a in convertidos if guia is None)
    guias = tuple(
        GuiaRelatorio(
            numero_guia_prestador=el.xpath(NUMERO_GUIA, namespaces=NAMESPACES)[0].text.strip(),
            tipo=TIPO_GUIA[etree.QName(el).localname],
            caminho=caminho,
            achados=ordenar([a for guia, a in convertidos if guia == caminho]),
        )
        for el, caminho in zip(elementos, caminhos, strict=True)
    )
    return do_lote, guias


def _achado(arvore: etree._ElementTree, achado: Achado) -> AchadoRelatorio:
    return AchadoRelatorio(
        regra=achado.regra_id,
        severidade=achado.severidade,
        campo=achado.campo,
        linha=_linha(arvore, achado.campo),
        motivo=achado.mensagem,
        correcao=achado.correcao,
        codigo_glosa_tuss_38=achado.codigo_glosa,
        fonte=achado.fonte,
    )


def _linha(arvore: etree._ElementTree, caminho: str) -> int | None:
    """Linha do elemento no XML lido; None se o campo não existe (ex.: campo condicionado)."""
    prefixos = {p: uri for p, uri in arvore.getroot().nsmap.items() if p}
    try:
        encontrados = arvore.xpath(caminho, namespaces=prefixos)
    except etree.XPathError:
        return None
    return encontrados[0].sourceline if encontrados else None
