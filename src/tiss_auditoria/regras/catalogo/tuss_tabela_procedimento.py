"""A tabela informada num procedimento é coerente com o tipo de item.

No MVP o modelo só tem procedimentos (consulta e SP/SADT; outras despesas ficam fora). Por isso
a regra só confere que o procedimento não usa tabela de outro tipo de item: 18 (diárias, taxas e
gases), 19 (materiais e OPME) e 20 (medicamentos), conforme a tabela 87 da TUSS. A 22 é a de
procedimentos; 90, 98 e 00 (tabelas próprias) viram aviso em `tuss-tabela-propria`. Quando as
outras despesas entrarem no modelo, a regra passa a conferir taxa em 18 e medicamento em 20.
"""
from collections.abc import Iterator

from tiss_auditoria.modelo import Lote
from tiss_auditoria.regras.apoio import guias, manual, tuss
from tiss_auditoria.regras.motor import Ocorrencia, Regra, Severidade

TABELAS_DE_OUTROS_ITENS = {
    "18": "diárias, taxas e gases medicinais",
    "19": "materiais e OPME",
    "20": "medicamentos",
}


def verificar(lote: Lote) -> Iterator[Ocorrencia]:
    for guia in guias(lote):
        for item in guia.itens:
            tipo = TABELAS_DE_OUTROS_ITENS.get(item.tabela.valor)
            if tipo is not None:
                yield Ocorrencia(
                    campo=item.tabela.caminho,
                    detalhe=(
                        f"Procedimento {item.codigo.valor} informado na tabela "
                        f"{item.tabela.valor} ({tipo})."
                    ),
                )


REGRA = Regra(
    id="tuss-tabela-procedimento",
    severidade=Severidade.ERRO,
    campo="ans:procedimento/ans:codigoTabela",
    mensagem="Procedimento informado em tabela TUSS de outro tipo de item.",
    correcao="Informe o procedimento na tabela 22 (procedimentos e eventos em saúde).",
    fonte=f"{tuss('87')}; {manual(183, 473)}",
    codigo_glosa="3150",
    verificar=verificar,
)
