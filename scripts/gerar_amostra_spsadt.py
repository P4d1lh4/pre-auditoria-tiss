"""Gera tests/fixtures/spsadt_valido.xml: lote sintético com uma guia SP/SADT e três procedimentos.

Todos os dados são fictícios (carteira, guia, conselho, prestador). Os códigos de procedimento
são da TUSS 22 vigente na competência 202609. O hash do epílogo vem de `tiss_auditoria.hash_epilogo`.

Uso: .venv/Scripts/python scripts/gerar_amostra_spsadt.py
"""
from pathlib import Path

from lxml import etree

from tiss_auditoria.hash_epilogo import NS, calcular_hash

DESTINO = Path(__file__).resolve().parents[1] / "tests" / "fixtures" / "spsadt_valido.xml"
MARCADOR_HASH = "HASH"

# (sequencial, data, código TUSS 22, descrição, quantidade, valor unitário, valor total)
PROCEDIMENTOS = (
    ("1", "2026-11-03", "40304361", "Hemograma com contagem de plaquetas", "1", "12.00", "12.00"),
    ("2", "2026-11-03", "40302040", "Glicose - pesquisa e/ou dosagem", "1", "5.50", "5.50"),
    ("3", "2026-11-04", "40301630", "Creatinina - pesquisa e/ou dosagem", "2", "6.25", "12.50"),
)
VALOR_TOTAL = "30.00"

EQUIPE = (
    "<ans:equipeSadt><ans:codProfissional>"
    "<ans:codigoPrestadorNaOperadora>PROF0002</ans:codigoPrestadorNaOperadora>"
    "</ans:codProfissional><ans:nomeProf>Profissional Ficticio</ans:nomeProf>"
    "<ans:conselho>06</ans:conselho><ans:numeroConselhoProfissional>88888"
    "</ans:numeroConselhoProfissional><ans:UF>26</ans:UF><ans:CBOS>225125</ans:CBOS>"
    "</ans:equipeSadt>"
)


def procedimento(seq, data, codigo, descricao, quantidade, unitario, total) -> str:
    return (
        "<ans:procedimentoExecutado>"
        f"<ans:sequencialItem>{seq}</ans:sequencialItem>"
        f"<ans:dataExecucao>{data}</ans:dataExecucao>"
        "<ans:procedimento><ans:codigoTabela>22</ans:codigoTabela>"
        f"<ans:codigoProcedimento>{codigo}</ans:codigoProcedimento>"
        f"<ans:descricaoProcedimento>{descricao}</ans:descricaoProcedimento></ans:procedimento>"
        f"<ans:quantidadeExecutada>{quantidade}</ans:quantidadeExecutada>"
        "<ans:reducaoAcrescimo>1.00</ans:reducaoAcrescimo>"
        f"<ans:valorUnitario>{unitario}</ans:valorUnitario>"
        f"<ans:valorTotal>{total}</ans:valorTotal>"
        f"{EQUIPE}</ans:procedimentoExecutado>\n"
    )


def corpo() -> str:
    itens = "".join(procedimento(*p) for p in PROCEDIMENTOS)
    return f"""<ans:mensagemTISS xmlns:ans="{NS}">
<ans:cabecalho>
<ans:identificacaoTransacao><ans:tipoTransacao>ENVIO_LOTE_GUIAS</ans:tipoTransacao><ans:sequencialTransacao>2</ans:sequencialTransacao><ans:dataRegistroTransacao>2026-11-30</ans:dataRegistroTransacao><ans:horaRegistroTransacao>11:00:00</ans:horaRegistroTransacao></ans:identificacaoTransacao>
<ans:origem><ans:identificacaoPrestador><ans:codigoPrestadorNaOperadora>PREST0001</ans:codigoPrestadorNaOperadora></ans:identificacaoPrestador></ans:origem>
<ans:destino><ans:registroANS>999999</ans:registroANS></ans:destino>
<ans:Padrao>4.03.00</ans:Padrao>
</ans:cabecalho>
<ans:prestadorParaOperadora><ans:loteGuias><ans:numeroLote>2</ans:numeroLote><ans:guiasTISS><ans:guiaSP-SADT>
<ans:cabecalhoGuia><ans:registroANS>999999</ans:registroANS><ans:numeroGuiaPrestador>S0001</ans:numeroGuiaPrestador></ans:cabecalhoGuia>
<ans:dadosBeneficiario><ans:numeroCarteira>0000000000000002</ans:numeroCarteira><ans:atendimentoRN>N</ans:atendimentoRN></ans:dadosBeneficiario>
<ans:dadosSolicitante><ans:contratadoSolicitante><ans:codigoPrestadorNaOperadora>PREST0001</ans:codigoPrestadorNaOperadora></ans:contratadoSolicitante><ans:nomeContratadoSolicitante>Clinica Ficticia</ans:nomeContratadoSolicitante>
<ans:profissionalSolicitante><ans:conselhoProfissional>06</ans:conselhoProfissional><ans:numeroConselhoProfissional>99999</ans:numeroConselhoProfissional><ans:UF>26</ans:UF><ans:CBOS>225125</ans:CBOS></ans:profissionalSolicitante></ans:dadosSolicitante>
<ans:dadosSolicitacao><ans:dataSolicitacao>2026-11-02</ans:dataSolicitacao><ans:caraterAtendimento>1</ans:caraterAtendimento></ans:dadosSolicitacao>
<ans:dadosExecutante><ans:contratadoExecutante><ans:codigoPrestadorNaOperadora>PREST0001</ans:codigoPrestadorNaOperadora></ans:contratadoExecutante><ans:CNES>9999999</ans:CNES></ans:dadosExecutante>
<ans:dadosAtendimento><ans:tipoAtendimento>23</ans:tipoAtendimento><ans:indicacaoAcidente>9</ans:indicacaoAcidente><ans:regimeAtendimento>01</ans:regimeAtendimento></ans:dadosAtendimento>
<ans:procedimentosExecutados>
{itens}</ans:procedimentosExecutados>
<ans:valorTotal><ans:valorProcedimentos>{VALOR_TOTAL}</ans:valorProcedimentos><ans:valorTotalGeral>{VALOR_TOTAL}</ans:valorTotalGeral></ans:valorTotal>
</ans:guiaSP-SADT></ans:guiasTISS></ans:loteGuias></ans:prestadorParaOperadora>
<ans:epilogo><ans:hash>{MARCADOR_HASH}</ans:hash></ans:epilogo>
</ans:mensagemTISS>"""


def gerar() -> bytes:
    conteudo = corpo().encode("iso-8859-1")
    hash_md5 = calcular_hash(etree.fromstring(conteudo)).encode()
    conteudo = conteudo.replace(f"{MARCADOR_HASH}</ans:hash>".encode(), hash_md5 + b"</ans:hash>")
    return b'<?xml version="1.0" encoding="ISO-8859-1"?>\n' + conteudo


if __name__ == "__main__":
    DESTINO.write_bytes(gerar())
    print(DESTINO)
