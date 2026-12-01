"""Procedimento em tabela própria (90, 98 ou 00) vira aviso, sem checagem de código.

As tabelas 90 (pacote odontológico), 98 (pacotes) e 00 (tabela própria da operadora) constam da
tabela 87 da TUSS, mas o conteúdo é de cada operadora e não é público. O código não é conferido;
o aviso diz que a cobrança depende do acordo com a operadora.
"""
from collections.abc import Iterator

from tiss_auditoria.modelo import Lote
from tiss_auditoria.regras.apoio import guias, manual, tuss
from tiss_auditoria.regras.motor import Ocorrencia, Regra, Severidade

TABELAS_PROPRIAS = {
    "00": "tabela própria das operadoras",
    "90": "tabela própria pacote odontológico",
    "98": "tabela própria de pacotes",
}


def verificar(lote: Lote) -> Iterator[Ocorrencia]:
    for guia in guias(lote):
        for item in guia.itens:
            nome = TABELAS_PROPRIAS.get(item.tabela.valor)
            if nome is not None:
                yield Ocorrencia(
                    campo=item.tabela.caminho,
                    detalhe=(
                        f"Procedimento {item.codigo.valor} na tabela {item.tabela.valor} "
                        f"({nome}); código não conferido."
                    ),
                )


REGRA = Regra(
    id="tuss-tabela-propria",
    severidade=Severidade.AVISO,
    campo="ans:procedimento/ans:codigoTabela",
    mensagem="Procedimento em tabela própria: o código não é conferido contra a TUSS.",
    correcao=(
        "Confira o código na tabela acordada com a operadora ou use o código da tabela 22, "
        "se existir."
    ),
    fonte=f"{tuss('87')}; {manual(183, 473)}",
    codigo_glosa=None,
    verificar=verificar,
)
