"""O código do procedimento existe na tabela TUSS indicada e está vigente na data de referência.

Data de referência: na consulta, `dataAtendimento`; na SP/SADT, a `dataExecucao` do item e, se
ela faltar, a `dataSolicitacao` da guia (o modelo da SP/SADT não tem data de atendimento). Item
sem nenhuma das duas não é conferido. O fim de vigência é inclusivo (ADR 0002).

Só as tabelas que `tuss.py` carrega com histórico de vigência são conferidas: 18, 20 e 22.
A 19 (OPME) não está na carga, e 90, 98 e 00 são tabelas próprias, sem conteúdo público.
Tabela 18 ou 20 num procedimento é tratada por `tuss-tabela-procedimento`.
"""
from collections.abc import Iterator
from datetime import date

from tiss_auditoria.modelo import Campo, Item, Lote
from tiss_auditoria.regras.apoio import manual, tuss
from tiss_auditoria.regras.motor import ConsultorVigencia, Ocorrencia, Regra, Severidade

TABELAS_COM_VIGENCIA = frozenset({"18", "20", "22"})


def _itens_com_data(lote: Lote) -> Iterator[tuple[Item, Campo[date]]]:
    for consulta in lote.guias_consulta:
        for item in consulta.itens:
            yield item, consulta.data_atendimento
    for sadt in lote.guias_sp_sadt:
        for item in sadt.itens:
            referencia = item.data_execucao or sadt.data_solicitacao
            if referencia is not None:
                yield item, referencia


def verificar(lote: Lote, vigencia: ConsultorVigencia) -> Iterator[Ocorrencia]:
    for item, data in _itens_com_data(lote):
        tabela, codigo = item.tabela.valor, item.codigo.valor
        if tabela not in TABELAS_COM_VIGENCIA:
            continue
        if vigencia.vigente_em(tabela, codigo, data.valor) is None:
            yield Ocorrencia(
                campo=item.codigo.caminho,
                detalhe=(
                    f"Código {codigo} não existe na tabela {tabela} ou não está vigente em "
                    f"{data.valor} (data de referência em {data.caminho})."
                ),
            )


REGRA = Regra(
    id="tuss-codigo-vigente",
    severidade=Severidade.ERRO,
    campo="ans:procedimento/ans:codigoProcedimento (na tabela de ans:codigoTabela)",
    mensagem="Código do procedimento fora da tabela TUSS indicada ou fora da vigência.",
    correcao=(
        "Use o código vigente na data do atendimento ou da execução, na tabela informada em "
        "codigoTabela, ou corrija a tabela."
    ),
    fonte=f"{tuss('18', '20', '22')}; {manual(183, 473)}",
    codigo_glosa="1801",
    verificar=verificar,
    usa_vigencia=True,
)
