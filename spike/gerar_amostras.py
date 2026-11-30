"""Gera lotes sintéticos de guia de consulta TISS 4.03.00 (todos os dados são fictícios)."""
import sys
from pathlib import Path
from lxml import etree

from hash_epilogo import calcular_hash

NS = "http://www.ans.gov.br/padroes/tiss/schemas"

def corpo(cbo="225125", tabela="22", valor="150.00", data="2026-11-02", carteira="0000000000000001"):
    return f"""<ans:mensagemTISS xmlns:ans="{NS}">
<ans:cabecalho>
<ans:identificacaoTransacao><ans:tipoTransacao>ENVIO_LOTE_GUIAS</ans:tipoTransacao><ans:sequencialTransacao>1</ans:sequencialTransacao><ans:dataRegistroTransacao>2026-11-30</ans:dataRegistroTransacao><ans:horaRegistroTransacao>10:00:00</ans:horaRegistroTransacao></ans:identificacaoTransacao>
<ans:origem><ans:identificacaoPrestador><ans:codigoPrestadorNaOperadora>PREST0001</ans:codigoPrestadorNaOperadora></ans:identificacaoPrestador></ans:origem>
<ans:destino><ans:registroANS>999999</ans:registroANS></ans:destino>
<ans:Padrao>4.03.00</ans:Padrao>
</ans:cabecalho>
<ans:prestadorParaOperadora><ans:loteGuias><ans:numeroLote>1</ans:numeroLote><ans:guiasTISS><ans:guiaConsulta>
<ans:cabecalhoConsulta><ans:registroANS>999999</ans:registroANS><ans:numeroGuiaPrestador>G0001</ans:numeroGuiaPrestador></ans:cabecalhoConsulta>
<ans:dadosBeneficiario><ans:numeroCarteira>{carteira}</ans:numeroCarteira><ans:atendimentoRN>N</ans:atendimentoRN></ans:dadosBeneficiario>
<ans:contratadoExecutante><ans:codigoPrestadorNaOperadora>PREST0001</ans:codigoPrestadorNaOperadora><ans:CNES>9999999</ans:CNES></ans:contratadoExecutante>
<ans:profissionalExecutante><ans:conselhoProfissional>06</ans:conselhoProfissional><ans:numeroConselhoProfissional>99999</ans:numeroConselhoProfissional><ans:UF>26</ans:UF><ans:CBOS>{cbo}</ans:CBOS></ans:profissionalExecutante>
<ans:indicacaoAcidente>9</ans:indicacaoAcidente>
<ans:dadosAtendimento><ans:regimeAtendimento>01</ans:regimeAtendimento><ans:dataAtendimento>{data}</ans:dataAtendimento><ans:tipoConsulta>1</ans:tipoConsulta>
<ans:procedimento><ans:codigoTabela>{tabela}</ans:codigoTabela><ans:codigoProcedimento>10101012</ans:codigoProcedimento><ans:valorProcedimento>{valor}</ans:valorProcedimento></ans:procedimento></ans:dadosAtendimento>
</ans:guiaConsulta></ans:guiasTISS></ans:loteGuias></ans:prestadorParaOperadora>
<ans:epilogo><ans:hash>HASH</ans:hash></ans:epilogo>
</ans:mensagemTISS>"""

def gravar(nome, xml):
    b = xml.encode("iso-8859-1")
    b = b.replace(b"HASH</ans:hash>", calcular_hash(etree.fromstring(b)).encode() + b"</ans:hash>")
    Path(sys.argv[1], nome).write_bytes(b'<?xml version="1.0" encoding="ISO-8859-1"?>\n' + b)

gravar("valido.xml", corpo())
gravar("cbo_999999_desconhecido.xml", corpo(cbo="999999"))
gravar("cbo_fora_do_dominio.xml", corpo(cbo="123456"))
gravar("tabela_invalida.xml", corpo(tabela="21"))
gravar("valor_com_3_casas.xml", corpo(valor="150.001"))
gravar("data_invalida.xml", corpo(data="2026-02-30"))
gravar("varios_erros.xml", corpo(cbo="123456", tabela="21", valor="abc", data="2026-02-30"))
# erro de estrutura (elemento obrigatório removido) seguido de valor inválido na mesma guia
gravar("estrutura_e_valor.xml", corpo(valor="abc").replace("<ans:indicacaoAcidente>9</ans:indicacaoAcidente>", ""))
gravar("obrigatorio_faltando_e_valor.xml", corpo(valor="abc").replace("<ans:CNES>9999999</ans:CNES>", ""))
print("ok")
