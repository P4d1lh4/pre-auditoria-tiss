"""Modelo interno tipado do lote TISS, entre o XML e as regras.

Todo campo lido do XML é um `Campo`: o valor já convertido (Decimal para dinheiro, date para
datas) e o caminho XML de origem, para o relatório apontar onde está o problema.
Os modelos são imutáveis (frozen) e as coleções são tuplas.
"""
from datetime import date, time
from decimal import Decimal

from pydantic import BaseModel, ConfigDict


class Imutavel(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")


class Campo[T](Imutavel):
    """Valor de um elemento do XML e o caminho dele.

    O caminho é o de `etree._ElementTree.getpath(elemento)` do lxml: absoluto, com o prefixo
    de namespace usado no próprio documento (`ans:` nas amostras) e índice `[n]` só quando há
    irmãos com o mesmo nome, por exemplo
    `/ans:mensagemTISS/.../ans:procedimentoExecutado[2]/ans:valorTotal`.
    """

    valor: T
    caminho: str


class Profissional(Imutavel):
    conselho: Campo[str]
    numero_conselho: Campo[str]
    uf: Campo[str]
    cbo: Campo[str]


class Item(Imutavel):
    """Procedimento da guia.

    Na consulta, o XML só traz um valor (`valorProcedimento`), que vira `valor_total`;
    quantidade, valor unitário, fator de redução/acréscimo, data e horas de execução ficam vazios.
    """

    tabela: Campo[str]
    codigo: Campo[str]
    quantidade: Campo[int] | None
    valor_unitario: Campo[Decimal] | None
    fator_reducao_acrescimo: Campo[Decimal] | None
    valor_total: Campo[Decimal]
    data_execucao: Campo[date] | None
    hora_inicial: Campo[time] | None
    hora_final: Campo[time] | None
    profissionais_executantes: tuple[Profissional, ...]


class GuiaConsulta(Imutavel):
    """Guia de consulta. O valor total é o `valorProcedimento`, único valor da guia."""

    registro_ans: Campo[str]
    numero_guia_prestador: Campo[str]
    numero_carteira: Campo[str]
    data_atendimento: Campo[date]
    profissional_executante: Profissional
    itens: tuple[Item, ...]
    valor_total: Campo[Decimal]


class GuiaSPSADT(Imutavel):
    """Guia SP/SADT. O executante de cada procedimento fica em `Item` (equipeSadt).

    `valor_total` é o `valorTotalGeral`; `valor_procedimentos` é o total dos procedimentos
    (`valorProcedimentos`), e `valor_outras_parcelas` traz os demais totais informados no bloco
    `valorTotal` (taxas e aluguéis, materiais, medicamentos, OPME, gases medicinais).
    """

    registro_ans: Campo[str]
    numero_guia_prestador: Campo[str]
    numero_carteira: Campo[str]
    data_solicitacao: Campo[date] | None
    carater_atendimento: Campo[str]
    profissional_solicitante: Profissional
    tipo_atendimento: Campo[str]
    tipo_consulta: Campo[str] | None
    itens: tuple[Item, ...]
    valor_procedimentos: Campo[Decimal] | None
    valor_outras_parcelas: tuple[Campo[Decimal], ...]
    valor_total: Campo[Decimal]


class Lote(Imutavel):
    numero_lote: Campo[str]
    guias_consulta: tuple[GuiaConsulta, ...]
    guias_sp_sadt: tuple[GuiaSPSADT, ...]
