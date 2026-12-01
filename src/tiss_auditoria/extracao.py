"""Extração do modelo interno (`modelo.py`) a partir da árvore lxml de um lote já validado no XSD.

Como a árvore já passou pelo XSD, elemento obrigatório ausente é erro de programação e levanta
`ValueError`. O caminho de cada campo é `arvore.getpath(elemento)` (ver `modelo.Campo`).
"""
from collections.abc import Callable
from datetime import date, time
from decimal import Decimal

from lxml import etree

from tiss_auditoria.hash_epilogo import NS
from tiss_auditoria.modelo import Campo, GuiaConsulta, GuiaSPSADT, Item, Lote, Profissional

NAMESPACES = {"ans": NS}
LOTE = "ans:prestadorParaOperadora/ans:loteGuias"
# Totais do bloco valorTotal da SP/SADT, além de valorProcedimentos e valorTotalGeral.
OUTRAS_PARCELAS_SP_SADT = (
    "ans:valorTaxasAlugueis",
    "ans:valorMateriais",
    "ans:valorMedicamentos",
    "ans:valorOPME",
    "ans:valorGasesMedicinais",
)


class _Leitor:
    """Lê campos relativos a um elemento, guardando o caminho de cada um na árvore."""

    def __init__(self, arvore: etree._ElementTree) -> None:
        self._arvore = arvore

    def elementos(self, base: etree._Element, xpath: str) -> list[etree._Element]:
        return base.xpath(xpath, namespaces=NAMESPACES)

    def elemento(self, base: etree._Element, xpath: str) -> etree._Element:
        encontrados = self.elementos(base, xpath)
        if not encontrados:
            raise ValueError(f"Elemento obrigatório ausente: {xpath}")
        return encontrados[0]

    def campo[T](
        self, base: etree._Element, xpath: str, converter: Callable[[str], T] = str
    ) -> Campo[T]:
        el = self.elemento(base, xpath)
        return Campo(valor=converter((el.text or "").strip()), caminho=self._arvore.getpath(el))

    def opcional[T](
        self, base: etree._Element, xpath: str, converter: Callable[[str], T] = str
    ) -> Campo[T] | None:
        return self.campo(base, xpath, converter) if self.elementos(base, xpath) else None


def extrair(arvore: etree._ElementTree) -> Lote:
    leitor = _Leitor(arvore)
    raiz = arvore.getroot()
    lote = leitor.elemento(raiz, LOTE)
    guias = "ans:guiasTISS/"
    return Lote(
        numero_lote=leitor.campo(lote, "ans:numeroLote"),
        guias_consulta=tuple(
            _guia_consulta(leitor, g) for g in leitor.elementos(lote, guias + "ans:guiaConsulta")
        ),
        guias_sp_sadt=tuple(
            _guia_sp_sadt(leitor, g) for g in leitor.elementos(lote, guias + "ans:guiaSP-SADT")
        ),
    )


def _profissional(leitor: _Leitor, el: etree._Element, conselho: str) -> Profissional:
    return Profissional(
        conselho=leitor.campo(el, conselho),
        numero_conselho=leitor.campo(el, "ans:numeroConselhoProfissional"),
        uf=leitor.campo(el, "ans:UF"),
        cbo=leitor.campo(el, "ans:CBOS"),
    )


def _guia_consulta(leitor: _Leitor, guia: etree._Element) -> GuiaConsulta:
    procedimento = leitor.elemento(guia, "ans:dadosAtendimento/ans:procedimento")
    valor = leitor.campo(procedimento, "ans:valorProcedimento", Decimal)
    item = Item(
        tabela=leitor.campo(procedimento, "ans:codigoTabela"),
        codigo=leitor.campo(procedimento, "ans:codigoProcedimento"),
        quantidade=None,
        valor_unitario=None,
        fator_reducao_acrescimo=None,
        valor_total=valor,
        data_execucao=None,
        hora_inicial=None,
        hora_final=None,
        profissionais_executantes=(),
    )
    return GuiaConsulta(
        registro_ans=leitor.campo(guia, "ans:cabecalhoConsulta/ans:registroANS"),
        numero_guia_prestador=leitor.campo(guia, "ans:cabecalhoConsulta/ans:numeroGuiaPrestador"),
        numero_carteira=leitor.campo(guia, "ans:dadosBeneficiario/ans:numeroCarteira"),
        data_atendimento=leitor.campo(
            guia, "ans:dadosAtendimento/ans:dataAtendimento", date.fromisoformat
        ),
        profissional_executante=_profissional(
            leitor, leitor.elemento(guia, "ans:profissionalExecutante"), "ans:conselhoProfissional"
        ),
        itens=(item,),
        valor_total=valor,
    )


def _item_sp_sadt(leitor: _Leitor, el: etree._Element) -> Item:
    return Item(
        tabela=leitor.campo(el, "ans:procedimento/ans:codigoTabela"),
        codigo=leitor.campo(el, "ans:procedimento/ans:codigoProcedimento"),
        quantidade=leitor.campo(el, "ans:quantidadeExecutada", int),
        valor_unitario=leitor.campo(el, "ans:valorUnitario", Decimal),
        fator_reducao_acrescimo=leitor.campo(el, "ans:reducaoAcrescimo", Decimal),
        valor_total=leitor.campo(el, "ans:valorTotal", Decimal),
        data_execucao=leitor.campo(el, "ans:dataExecucao", date.fromisoformat),
        hora_inicial=leitor.opcional(el, "ans:horaInicial", time.fromisoformat),
        hora_final=leitor.opcional(el, "ans:horaFinal", time.fromisoformat),
        profissionais_executantes=tuple(
            _profissional(leitor, equipe, "ans:conselho")
            for equipe in leitor.elementos(el, "ans:equipeSadt")
        ),
    )


def _guia_sp_sadt(leitor: _Leitor, guia: etree._Element) -> GuiaSPSADT:
    solicitante = "ans:dadosSolicitante/ans:profissionalSolicitante"
    total = leitor.elemento(guia, "ans:valorTotal")
    return GuiaSPSADT(
        registro_ans=leitor.campo(guia, "ans:cabecalhoGuia/ans:registroANS"),
        numero_guia_prestador=leitor.campo(guia, "ans:cabecalhoGuia/ans:numeroGuiaPrestador"),
        numero_carteira=leitor.campo(guia, "ans:dadosBeneficiario/ans:numeroCarteira"),
        data_solicitacao=leitor.opcional(
            guia, "ans:dadosSolicitacao/ans:dataSolicitacao", date.fromisoformat
        ),
        carater_atendimento=leitor.campo(guia, "ans:dadosSolicitacao/ans:caraterAtendimento"),
        profissional_solicitante=_profissional(
            leitor, leitor.elemento(guia, solicitante), "ans:conselhoProfissional"
        ),
        tipo_atendimento=leitor.campo(guia, "ans:dadosAtendimento/ans:tipoAtendimento"),
        tipo_consulta=leitor.opcional(guia, "ans:dadosAtendimento/ans:tipoConsulta"),
        itens=tuple(
            _item_sp_sadt(leitor, el)
            for el in leitor.elementos(guia, "ans:procedimentosExecutados/ans:procedimentoExecutado")
        ),
        valor_procedimentos=leitor.opcional(total, "ans:valorProcedimentos", Decimal),
        valor_outras_parcelas=tuple(
            parcela
            for xpath in OUTRAS_PARCELAS_SP_SADT
            if (parcela := leitor.opcional(total, xpath, Decimal)) is not None
        ),
        valor_total=leitor.campo(total, "ans:valorTotalGeral", Decimal),
    )
