"""Gera tests/fixtures/spsadt_valido.xml: lote sintético com uma guia SP/SADT e três procedimentos.

Todos os dados são fictícios (carteira, guia, conselho, prestador). Os códigos de procedimento
são da TUSS 22 vigente na competência 202609. A montagem e o hash vêm de `montagem_tiss.py`.

Uso: .venv/Scripts/python scripts/gerar_amostra_spsadt.py
"""
from decimal import Decimal
from pathlib import Path

from montagem_tiss import GuiaSADT, ItemSADT, Profissional, com_hash, mensagem

DESTINO = Path(__file__).resolve().parents[1] / "tests" / "fixtures" / "spsadt_valido.xml"

EXECUTANTE = Profissional(numero_conselho="88888", cbo="225125")

# (sequencial, data, código TUSS 22, descrição, quantidade, valor unitário, valor total)
PROCEDIMENTOS = (
    (1, "2026-11-03", "40304361", "Hemograma com contagem de plaquetas", 1, "12.00", "12.00"),
    (2, "2026-11-03", "40302040", "Glicose - pesquisa e/ou dosagem", 1, "5.50", "5.50"),
    (3, "2026-11-04", "40301630", "Creatinina - pesquisa e/ou dosagem", 2, "6.25", "12.50"),
)
VALOR_TOTAL = Decimal("30.00")

GUIA = GuiaSADT(
    numero="S0001",
    carteira="0000000000000002",
    solicitante=Profissional(numero_conselho="99999", cbo="225125"),
    data_solicitacao="2026-11-02",
    carater_atendimento="1",
    tipo_atendimento="23",
    itens=tuple(
        ItemSADT(seq, data, codigo, descricao, qtd, Decimal(unit), Decimal(total), EXECUTANTE)
        for seq, data, codigo, descricao, qtd, unit, total in PROCEDIMENTOS
    ),
    valor_procedimentos=VALOR_TOTAL,
    valor_total_geral=VALOR_TOTAL,
)


def gerar() -> bytes:
    return com_hash(mensagem((GUIA,), numero_lote="2", sequencial=2, hora="11:00:00"))


if __name__ == "__main__":
    DESTINO.write_bytes(gerar())
    print(DESTINO)
