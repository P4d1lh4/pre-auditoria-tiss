"""O número da guia do prestador não se repete dentro do mesmo lote.

O número "identifica a guia no prestador" (p. 179 do PDF); duas guias com o mesmo número no
mesmo lote tornam a identificação ambígua. Confere consulta e SP/SADT juntas. Aponta cada
repetição depois da primeira.
"""
from collections.abc import Iterator

from tiss_auditoria.modelo import Lote
from tiss_auditoria.regras.apoio import guias, manual
from tiss_auditoria.regras.motor import Ocorrencia, Regra, Severidade


def verificar(lote: Lote) -> Iterator[Ocorrencia]:
    primeira: dict[str, str] = {}
    for guia in guias(lote):
        numero = guia.numero_guia_prestador
        if numero.valor in primeira:
            yield Ocorrencia(
                campo=numero.caminho,
                detalhe=f"Número {numero.valor} já usado em {primeira[numero.valor]}.",
            )
        else:
            primeira[numero.valor] = numero.caminho


REGRA = Regra(
    id="guia-repetida-no-lote",
    severidade=Severidade.ERRO,
    campo=(
        "ans:cabecalhoGuia/ans:numeroGuiaPrestador (SP/SADT) e "
        "ans:cabecalhoConsulta/ans:numeroGuiaPrestador (consulta)"
    ),
    mensagem="Número da guia do prestador repetido no mesmo lote.",
    correcao="Dê um número único a cada guia do lote ou retire a guia duplicada.",
    fonte=manual(179),
    codigo_glosa=None,
    verificar=verificar,
)
