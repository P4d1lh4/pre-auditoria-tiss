"""Montagem de mensagens TISS sintéticas (lote de consulta ou de SP/SADT) a partir de dados tipados.

Usada por `gerar_amostra_spsadt.py` e `gerar_lotes.py`. Todos os dados são fictícios: operadora
999999, prestador PREST0001, CNES 9999999. O hash do epílogo vem de `tiss_auditoria.hash_epilogo`.
Os textos devem caber em ISO-8859-1 (codificação do arquivo e do hash).
"""
from collections.abc import Sequence
from dataclasses import dataclass
from decimal import Decimal

from lxml import etree

from tiss_auditoria.hash_epilogo import NS, calcular_hash
from tiss_auditoria.validacao_xsd import PARSER_SEGURO
from tiss_auditoria.versao import VERSAO_TISS

REGISTRO_ANS = "999999"
PRESTADOR = "PREST0001"
CNES = "9999999"
CONSELHO_CRM = "06"
UF_PE = "26"
DATA_REGISTRO = "2026-11-30"
MARCADOR_HASH = "HASH"
DECLARACAO = b'<?xml version="1.0" encoding="ISO-8859-1"?>\n'


@dataclass(frozen=True)
class Profissional:
    numero_conselho: str
    cbo: str


@dataclass(frozen=True)
class ItemSADT:
    sequencial: int
    data_execucao: str
    codigo: str
    descricao: str
    quantidade: int
    valor_unitario: Decimal
    valor_total: Decimal
    executante: Profissional
    tabela: str = "22"
    reducao_acrescimo: Decimal = Decimal("1.00")
    hora_inicial: str | None = None
    hora_final: str | None = None


@dataclass(frozen=True)
class GuiaSADT:
    numero: str
    carteira: str
    solicitante: Profissional
    data_solicitacao: str
    carater_atendimento: str
    tipo_atendimento: str
    itens: tuple[ItemSADT, ...]
    valor_procedimentos: Decimal | None
    valor_total_geral: Decimal
    tipo_consulta: str | None = None


@dataclass(frozen=True)
class GuiaConsulta:
    numero: str
    carteira: str
    executante: Profissional
    data_atendimento: str
    codigo: str
    valor: Decimal
    tabela: str = "22"
    tipo_consulta: str = "1"


type Guia = GuiaConsulta | GuiaSADT


def _reais(valor: Decimal) -> str:
    return f"{valor:.2f}"


def _opcional(elemento: str, valor: str | None) -> str:
    return "" if valor is None else f"<ans:{elemento}>{valor}</ans:{elemento}>"


def _equipe(profissional: Profissional) -> str:
    return (
        "<ans:equipeSadt><ans:codProfissional>"
        "<ans:codigoPrestadorNaOperadora>PROF0002</ans:codigoPrestadorNaOperadora>"
        "</ans:codProfissional><ans:nomeProf>Profissional Ficticio</ans:nomeProf>"
        f"<ans:conselho>{CONSELHO_CRM}</ans:conselho><ans:numeroConselhoProfissional>"
        f"{profissional.numero_conselho}</ans:numeroConselhoProfissional><ans:UF>{UF_PE}</ans:UF>"
        f"<ans:CBOS>{profissional.cbo}</ans:CBOS></ans:equipeSadt>"
    )


def _item_sadt(item: ItemSADT) -> str:
    return (
        "<ans:procedimentoExecutado>"
        f"<ans:sequencialItem>{item.sequencial}</ans:sequencialItem>"
        f"<ans:dataExecucao>{item.data_execucao}</ans:dataExecucao>"
        f"{_opcional('horaInicial', item.hora_inicial)}{_opcional('horaFinal', item.hora_final)}"
        f"<ans:procedimento><ans:codigoTabela>{item.tabela}</ans:codigoTabela>"
        f"<ans:codigoProcedimento>{item.codigo}</ans:codigoProcedimento>"
        f"<ans:descricaoProcedimento>{item.descricao}</ans:descricaoProcedimento></ans:procedimento>"
        f"<ans:quantidadeExecutada>{item.quantidade}</ans:quantidadeExecutada>"
        f"<ans:reducaoAcrescimo>{_reais(item.reducao_acrescimo)}</ans:reducaoAcrescimo>"
        f"<ans:valorUnitario>{_reais(item.valor_unitario)}</ans:valorUnitario>"
        f"<ans:valorTotal>{_reais(item.valor_total)}</ans:valorTotal>"
        f"{_equipe(item.executante)}</ans:procedimentoExecutado>\n"
    )


def _profissional(profissional: Profissional) -> str:
    return (
        f"<ans:conselhoProfissional>{CONSELHO_CRM}</ans:conselhoProfissional>"
        f"<ans:numeroConselhoProfissional>{profissional.numero_conselho}"
        f"</ans:numeroConselhoProfissional><ans:UF>{UF_PE}</ans:UF>"
        f"<ans:CBOS>{profissional.cbo}</ans:CBOS>"
    )


def _beneficiario(carteira: str) -> str:
    return (
        f"<ans:dadosBeneficiario><ans:numeroCarteira>{carteira}</ans:numeroCarteira>"
        "<ans:atendimentoRN>N</ans:atendimentoRN></ans:dadosBeneficiario>\n"
    )


def _guia_sadt(guia: GuiaSADT) -> str:
    itens = "".join(_item_sadt(item) for item in guia.itens)
    valor_procedimentos = (
        None if guia.valor_procedimentos is None else _reais(guia.valor_procedimentos)
    )
    return (
        "<ans:guiaSP-SADT>\n"
        f"<ans:cabecalhoGuia><ans:registroANS>{REGISTRO_ANS}</ans:registroANS>"
        f"<ans:numeroGuiaPrestador>{guia.numero}</ans:numeroGuiaPrestador></ans:cabecalhoGuia>\n"
        f"{_beneficiario(guia.carteira)}"
        "<ans:dadosSolicitante><ans:contratadoSolicitante>"
        f"<ans:codigoPrestadorNaOperadora>{PRESTADOR}</ans:codigoPrestadorNaOperadora>"
        "</ans:contratadoSolicitante>"
        "<ans:nomeContratadoSolicitante>Clinica Ficticia</ans:nomeContratadoSolicitante>\n"
        f"<ans:profissionalSolicitante>{_profissional(guia.solicitante)}"
        "</ans:profissionalSolicitante></ans:dadosSolicitante>\n"
        f"<ans:dadosSolicitacao><ans:dataSolicitacao>{guia.data_solicitacao}</ans:dataSolicitacao>"
        f"<ans:caraterAtendimento>{guia.carater_atendimento}</ans:caraterAtendimento>"
        "</ans:dadosSolicitacao>\n"
        "<ans:dadosExecutante><ans:contratadoExecutante>"
        f"<ans:codigoPrestadorNaOperadora>{PRESTADOR}</ans:codigoPrestadorNaOperadora>"
        f"</ans:contratadoExecutante><ans:CNES>{CNES}</ans:CNES></ans:dadosExecutante>\n"
        f"<ans:dadosAtendimento><ans:tipoAtendimento>{guia.tipo_atendimento}</ans:tipoAtendimento>"
        "<ans:indicacaoAcidente>9</ans:indicacaoAcidente>"
        f"{_opcional('tipoConsulta', guia.tipo_consulta)}"
        "<ans:regimeAtendimento>01</ans:regimeAtendimento></ans:dadosAtendimento>\n"
        f"<ans:procedimentosExecutados>\n{itens}</ans:procedimentosExecutados>\n"
        f"<ans:valorTotal>{_opcional('valorProcedimentos', valor_procedimentos)}"
        f"<ans:valorTotalGeral>{_reais(guia.valor_total_geral)}</ans:valorTotalGeral>"
        "</ans:valorTotal>\n"
        "</ans:guiaSP-SADT>"
    )


def _guia_consulta(guia: GuiaConsulta) -> str:
    return (
        "<ans:guiaConsulta>\n"
        f"<ans:cabecalhoConsulta><ans:registroANS>{REGISTRO_ANS}</ans:registroANS>"
        f"<ans:numeroGuiaPrestador>{guia.numero}</ans:numeroGuiaPrestador>"
        "</ans:cabecalhoConsulta>\n"
        f"{_beneficiario(guia.carteira)}"
        "<ans:contratadoExecutante>"
        f"<ans:codigoPrestadorNaOperadora>{PRESTADOR}</ans:codigoPrestadorNaOperadora>"
        f"<ans:CNES>{CNES}</ans:CNES></ans:contratadoExecutante>\n"
        f"<ans:profissionalExecutante>{_profissional(guia.executante)}"
        "</ans:profissionalExecutante>\n"
        "<ans:indicacaoAcidente>9</ans:indicacaoAcidente>\n"
        "<ans:dadosAtendimento><ans:regimeAtendimento>01</ans:regimeAtendimento>"
        f"<ans:dataAtendimento>{guia.data_atendimento}</ans:dataAtendimento>"
        f"<ans:tipoConsulta>{guia.tipo_consulta}</ans:tipoConsulta>\n"
        f"<ans:procedimento><ans:codigoTabela>{guia.tabela}</ans:codigoTabela>"
        f"<ans:codigoProcedimento>{guia.codigo}</ans:codigoProcedimento>"
        f"<ans:valorProcedimento>{_reais(guia.valor)}</ans:valorProcedimento></ans:procedimento>"
        "</ans:dadosAtendimento>\n"
        "</ans:guiaConsulta>"
    )


def guia_xml(guia: Guia) -> str:
    return _guia_consulta(guia) if isinstance(guia, GuiaConsulta) else _guia_sadt(guia)


def mensagem(guias: Sequence[Guia], numero_lote: str, sequencial: int, hora: str) -> str:
    """Mensagem ENVIO_LOTE_GUIAS com as guias (um só tipo por lote, até 100, pelo XSD)."""
    corpo = "".join(guia_xml(guia) for guia in guias)
    return f"""<ans:mensagemTISS xmlns:ans="{NS}">
<ans:cabecalho>
<ans:identificacaoTransacao><ans:tipoTransacao>ENVIO_LOTE_GUIAS</ans:tipoTransacao><ans:sequencialTransacao>{sequencial}</ans:sequencialTransacao><ans:dataRegistroTransacao>{DATA_REGISTRO}</ans:dataRegistroTransacao><ans:horaRegistroTransacao>{hora}</ans:horaRegistroTransacao></ans:identificacaoTransacao>
<ans:origem><ans:identificacaoPrestador><ans:codigoPrestadorNaOperadora>{PRESTADOR}</ans:codigoPrestadorNaOperadora></ans:identificacaoPrestador></ans:origem>
<ans:destino><ans:registroANS>{REGISTRO_ANS}</ans:registroANS></ans:destino>
<ans:Padrao>{VERSAO_TISS}</ans:Padrao>
</ans:cabecalho>
<ans:prestadorParaOperadora><ans:loteGuias><ans:numeroLote>{numero_lote}</ans:numeroLote><ans:guiasTISS>{corpo}</ans:guiasTISS></ans:loteGuias></ans:prestadorParaOperadora>
<ans:epilogo><ans:hash>{MARCADOR_HASH}</ans:hash></ans:epilogo>
</ans:mensagemTISS>"""


def com_hash(texto: str, hash_informado: str | None = None) -> bytes:
    """Bytes ISO-8859-1 com declaração e o hash do epílogo (calculado, salvo se informado)."""
    conteudo = texto.encode("iso-8859-1")
    if hash_informado is None:
        hash_informado = calcular_hash(etree.fromstring(conteudo, PARSER_SEGURO))
    marcador = f"{MARCADOR_HASH}</ans:hash>".encode()
    return DECLARACAO + conteudo.replace(marcador, hash_informado.encode() + b"</ans:hash>")
