"""Gera lotes sintéticos de consulta e SP/SADT com erros injetados e um manifesto (H8).

Dados 100% sintéticos: carteira "SINT" + 12 dígitos sorteados, números de guia e de conselho
gerados; nada de CPF, CNS ou carteira real. Códigos TUSS das guias limpas: tabela 22, vigentes
nas datas usadas (out-nov/2026) na competência 202609.

Determinismo: tudo sai de um `random.Random(semente)`, sem relógio; a ordem de geração é fixa
(consulta, depois SP/SADT; lote a lote; guia a guia) e o manifesto é JSON com ordem fixa de
chaves. A mesma semente e os mesmos parâmetros dão os mesmos bytes.

Por tipo de guia são gerados `--lotes` lotes de `--guias` guias (no máximo 100, limite do XSD).
Uma parte das guias recebe exatamente um erro de regra de negócio (o arquivo continua válido no
XSD e com hash conferido, senão as regras não rodariam). Toda regra aplicável ao tipo recebe ao
menos um erro; a primeira guia de cada lote fica sempre limpa (a guia repetida copia o número de
uma anterior). Além disso, cada tipo ganha dois lotes extras de uma guia: um com erro de esquema
(regra esperada "erro-xsd") e um com hash do epílogo errado ("hash-epilogo-divergente").

Uso: .venv/Scripts/python scripts/gerar_lotes.py [--saida saida/lotes-sinteticos]
     [--semente 2026] [--lotes 5] [--guias 40] [--taxa-erro 0.3]
"""
import argparse
import json
import random
from collections.abc import Callable, Sequence
from dataclasses import dataclass, replace
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path

from montagem_tiss import (
    Guia,
    GuiaConsulta,
    GuiaSADT,
    ItemSADT,
    Profissional,
    com_hash,
    mensagem,
)

RAIZ = Path(__file__).resolve().parents[1]
SAIDA_PADRAO = RAIZ / "saida" / "lotes-sinteticos"
MANIFESTO = "manifesto.json"
FORMATO_MANIFESTO = "gerar-lotes/manifesto"
VERSAO_MANIFESTO = 1

SEMENTE_PADRAO = 2026
LOTES_PADRAO = 5
GUIAS_PADRAO = 40
TAXA_ERRO_PADRAO = 0.3
MAXIMO_GUIAS_XSD = 100

CONSULTA = "consulta"
SP_SADT = "sp-sadt"
PREFIXO = {CONSULTA: "C", SP_SADT: "S"}

REGRA_XSD = "erro-xsd"
REGRA_HASH = "hash-epilogo-divergente"
CATEGORIA_REGRA = "regra"
CATEGORIA_ESTRUTURAL = "estrutural"
CATEGORIA_HASH = "hash"
HASH_ERRADO = "0123456789abcdef0123456789abcdef"
DATA_INEXISTENTE = "2026-02-30"

# TUSS 22, vigentes em out-nov/2026 (competência 202609). Descrições em ASCII (ISO-8859-1).
CONSULTAS = ("10101012", "10101039")
EXAMES = (
    ("40304361", "Hemograma com contagem de plaquetas"),
    ("40302040", "Glicose - pesquisa e/ou dosagem"),
    ("40301630", "Creatinina - pesquisa e/ou dosagem"),
    ("40302318", "Potassio - pesquisa e/ou dosagem"),
    ("40301150", "Acido urico - pesquisa e/ou dosagem"),
    ("40302580", "Ureia - pesquisa e/ou dosagem"),
    ("40304590", "Tempo de protrombina - determinacao"),
    ("40316491", "T4 livre - pesquisa e/ou dosagem"),
    ("40302733", "Hemoglobina glicada - pesquisa e/ou dosagem"),
    ("40308391", "Proteina C reativa, quantitativa"),
    ("40311210", "Rotina de urina"),
    ("40801020", "RX - Cranio - 3 incidencias"),
    ("40901114", "US - Mamas"),
    ("41001010", "TC - Cranio ou sela turcica ou orbitas"),
)
# CBOs do domínio dm_CBOS (médicos); 999999 fica para o erro injetado.
CBOS = ("225125", "225120", "225133", "225124", "225142", "225112", "225270")
CBO_DESCONHECIDO = "999999"
# Código com fim de vigência conhecido (2026-12-31) usado numa data de 2027, e código inexistente.
CODIGO_FIM_VIGENCIA = "50000802"
DATA_APOS_FIM_VIGENCIA = "2027-01-15"
CODIGO_INEXISTENTE = "99999999"
TABELAS_OUTROS_ITENS = ("18", "19", "20")
TABELAS_PROPRIAS = ("00", "90", "98")

INICIO_PERIODO = date(2026, 10, 1)
DIAS_PERIODO = 50
CENTAVO = Decimal("0.01")


@dataclass(frozen=True)
class Injecao:
    guia: Guia
    descricao: str


type Injetor = Callable[[Guia, random.Random, Sequence[str]], Injecao]


# --- Guias limpas -------------------------------------------------------------------------


def _data(rng: random.Random, inicio: date = INICIO_PERIODO, dias: int = DIAS_PERIODO) -> date:
    return inicio + timedelta(days=rng.randrange(dias))


def _reais(rng: random.Random, minimo: int, maximo: int) -> Decimal:
    return Decimal(rng.randint(minimo * 100, maximo * 100)) / 100


def _carteira(rng: random.Random) -> str:
    return f"SINT{rng.randrange(10**12):012d}"


def _profissional(rng: random.Random) -> Profissional:
    return Profissional(numero_conselho=f"{rng.randint(10000, 99999)}", cbo=rng.choice(CBOS))


def _consulta(rng: random.Random, numero: str) -> GuiaConsulta:
    return GuiaConsulta(
        numero=numero,
        carteira=_carteira(rng),
        executante=_profissional(rng),
        data_atendimento=_data(rng).isoformat(),
        codigo=rng.choice(CONSULTAS),
        valor=_reais(rng, 80, 350),
        tipo_consulta=rng.choice("1234"),
    )


def _com_totais(guia: GuiaSADT) -> GuiaSADT:
    soma = sum((item.valor_total for item in guia.itens), Decimal(0))
    return replace(guia, valor_procedimentos=soma, valor_total_geral=soma)


def _item(rng: random.Random, sequencial: int, exame: tuple[str, str], data: date) -> ItemSADT:
    quantidade = rng.randint(1, 3)
    unitario = _reais(rng, 5, 400)
    return ItemSADT(
        sequencial=sequencial,
        data_execucao=data.isoformat(),
        codigo=exame[0],
        descricao=exame[1],
        quantidade=quantidade,
        valor_unitario=unitario,
        valor_total=quantidade * unitario,
        executante=_profissional(rng),
    )


def _com_horas(rng: random.Random, item: ItemSADT) -> ItemSADT:
    hora = rng.randint(0, 22)
    return replace(item, hora_inicial=f"{hora:02d}:00:00", hora_final=f"{hora + 1:02d}:00:00")


def _sadt(rng: random.Random, numero: str) -> GuiaSADT:
    solicitacao = _data(rng)
    exames = rng.sample(EXAMES, rng.randint(1, 4))
    itens = tuple(
        _item(rng, seq, exame, solicitacao + timedelta(days=rng.randint(0, 3)))
        for seq, exame in enumerate(exames, start=1)
    )
    carater = rng.choice("112")
    if carater == "2":
        itens = tuple(_com_horas(rng, item) for item in itens)
    tipo_atendimento = rng.choice(("23", "23", "04"))
    guia = GuiaSADT(
        numero=numero,
        carteira=_carteira(rng),
        solicitante=_profissional(rng),
        data_solicitacao=solicitacao.isoformat(),
        carater_atendimento=carater,
        tipo_atendimento=tipo_atendimento,
        tipo_consulta=rng.choice("1234") if tipo_atendimento == "04" else None,
        itens=itens,
        valor_procedimentos=None,
        valor_total_geral=Decimal(0),
    )
    return _com_totais(guia)


GERADORES: dict[str, Callable[[random.Random, str], Guia]] = {
    CONSULTA: _consulta,
    SP_SADT: _sadt,
}


# --- Injeção de erros de regra ------------------------------------------------------------


def _trocar_item(guia: GuiaSADT, indice: int, item: ItemSADT) -> GuiaSADT:
    itens = (*guia.itens[:indice], item, *guia.itens[indice + 1 :])
    return replace(guia, itens=itens)


def _indice(rng: random.Random, guia: GuiaSADT) -> int:
    return rng.randrange(len(guia.itens))


def _cbo_desconhecido(guia: Guia, rng: random.Random, _: Sequence[str]) -> Injecao:
    if isinstance(guia, GuiaConsulta):
        executante = replace(guia.executante, cbo=CBO_DESCONHECIDO)
        return Injecao(replace(guia, executante=executante), "CBO 999999 no executante")
    i = _indice(rng, guia)
    item = guia.itens[i]
    item = replace(item, executante=replace(item.executante, cbo=CBO_DESCONHECIDO))
    return Injecao(_trocar_item(guia, i, item), f"CBO 999999 na equipe do item {i + 1}")


def _solicitacao_tardia(guia: GuiaSADT, rng: random.Random, _: Sequence[str]) -> Injecao:
    ultima = max(date.fromisoformat(item.data_execucao) for item in guia.itens)
    tardia = ultima + timedelta(days=rng.randint(1, 5))
    return Injecao(
        replace(guia, data_solicitacao=tardia.isoformat()),
        f"solicitação em {tardia}, depois da última execução ({ultima})",
    )


def _guia_repetida(guia: Guia, rng: random.Random, anteriores: Sequence[str]) -> Injecao:
    numero = rng.choice(anteriores)
    return Injecao(replace(guia, numero=numero), f"número {numero} de uma guia anterior")


def _quantidade_zero(guia: GuiaSADT, rng: random.Random, _: Sequence[str]) -> Injecao:
    i = _indice(rng, guia)
    item = replace(guia.itens[i], quantidade=0, valor_total=Decimal("0.00"))
    return Injecao(_com_totais(_trocar_item(guia, i, item)), f"quantidade 0 no item {i + 1}")


def _urgencia_sem_hora(guia: GuiaSADT, _rng: random.Random, _: Sequence[str]) -> Injecao:
    itens = tuple(replace(item, hora_inicial=None, hora_final=None) for item in guia.itens)
    return Injecao(
        replace(guia, carater_atendimento="2", itens=itens), "urgência sem hora inicial e final"
    )


def _consulta_sem_tipo(guia: GuiaSADT, _rng: random.Random, _: Sequence[str]) -> Injecao:
    return Injecao(
        replace(guia, tipo_atendimento="04", tipo_consulta=None),
        "tipo de atendimento 04 sem tipo de consulta",
    )


def _sem_valor_procedimentos(guia: GuiaSADT, _rng: random.Random, _: Sequence[str]) -> Injecao:
    return Injecao(replace(guia, valor_procedimentos=None), "sem valorProcedimentos")


def _codigo_fora_da_vigencia(guia: Guia, rng: random.Random, _: Sequence[str]) -> Injecao:
    vencido = rng.random() < 0.5
    codigo = CODIGO_FIM_VIGENCIA if vencido else CODIGO_INEXISTENTE
    descricao = (
        f"código {codigo} (fim de vigência 2026-12-31) em {DATA_APOS_FIM_VIGENCIA}"
        if vencido
        else f"código {codigo} inexistente na tabela 22"
    )
    if isinstance(guia, GuiaConsulta):
        data = DATA_APOS_FIM_VIGENCIA if vencido else guia.data_atendimento
        return Injecao(replace(guia, codigo=codigo, data_atendimento=data), descricao)
    i = _indice(rng, guia)
    item = guia.itens[i]
    data = DATA_APOS_FIM_VIGENCIA if vencido else item.data_execucao
    item = replace(item, codigo=codigo, descricao="Codigo ficticio", data_execucao=data)
    return Injecao(_trocar_item(guia, i, item), f"{descricao}, item {i + 1}")


def _tabela(guia: Guia, rng: random.Random, tabela: str, rotulo: str) -> Injecao:
    if isinstance(guia, GuiaConsulta):
        return Injecao(replace(guia, tabela=tabela), f"{rotulo} {tabela}")
    i = _indice(rng, guia)
    item = replace(guia.itens[i], tabela=tabela)
    return Injecao(_trocar_item(guia, i, item), f"{rotulo} {tabela} no item {i + 1}")


def _tabela_de_outro_item(guia: Guia, rng: random.Random, _: Sequence[str]) -> Injecao:
    return _tabela(guia, rng, rng.choice(TABELAS_OUTROS_ITENS), "procedimento na tabela")


def _tabela_propria(guia: Guia, rng: random.Random, _: Sequence[str]) -> Injecao:
    return _tabela(guia, rng, rng.choice(TABELAS_PROPRIAS), "procedimento na tabela própria")


def _diferenca(rng: random.Random) -> Decimal:
    """Diferença de R$ 0,02 a R$ 50,00: acima da tolerância de arredondamento (R$ 0,01)."""
    return Decimal(rng.randint(2, 5000)) * CENTAVO


def _valor_item_errado(guia: GuiaSADT, rng: random.Random, _: Sequence[str]) -> Injecao:
    i = _indice(rng, guia)
    diferenca = _diferenca(rng)
    item = replace(guia.itens[i], valor_total=guia.itens[i].valor_total + diferenca)
    return Injecao(
        _com_totais(_trocar_item(guia, i, item)), f"valor total do item {i + 1} + {diferenca}"
    )


def _valor_procedimentos_errado(guia: GuiaSADT, rng: random.Random, _: Sequence[str]) -> Injecao:
    diferenca = _diferenca(rng)
    return Injecao(
        replace(guia, valor_procedimentos=guia.valor_procedimentos + diferenca),
        f"valorProcedimentos + {diferenca}",
    )


def _valor_total_errado(guia: GuiaSADT, rng: random.Random, _: Sequence[str]) -> Injecao:
    diferenca = _diferenca(rng)
    return Injecao(
        replace(guia, valor_total_geral=guia.valor_total_geral + diferenca),
        f"valorTotalGeral + {diferenca}",
    )


# Regra esperada -> injetor, por tipo de guia. Na consulta, quantidade, unitário, fator e
# totais não existem no XML (o total é o próprio valorProcedimento), então só cabem as regras
# de CBO, número repetido e terminologia.
INJETORES_COMUNS: dict[str, Injetor] = {
    "cbo-executante-desconhecido": _cbo_desconhecido,
    "guia-repetida-no-lote": _guia_repetida,
    "tuss-codigo-vigente": _codigo_fora_da_vigencia,
    "tuss-tabela-procedimento": _tabela_de_outro_item,
    "tuss-tabela-propria": _tabela_propria,
}
INJETORES: dict[str, dict[str, Injetor]] = {
    CONSULTA: INJETORES_COMUNS,
    SP_SADT: {
        **INJETORES_COMUNS,
        "data-solicitacao-ate-execucao": _solicitacao_tardia,
        "quantidade-positiva": _quantidade_zero,
        "sadt-hora-urgencia-condicionado": _urgencia_sem_hora,
        "sadt-tipo-consulta-condicionado": _consulta_sem_tipo,
        "sadt-valor-procedimentos-condicionado": _sem_valor_procedimentos,
        "valor-item-quantidade-unitario": _valor_item_errado,
        "valor-procedimentos-soma-itens": _valor_procedimentos_errado,
        "valor-total-guia-soma-itens": _valor_total_errado,
    },
}


def regras_cobertas() -> frozenset[str]:
    return frozenset(regra for injetores in INJETORES.values() for regra in injetores)


# --- Lotes e manifesto --------------------------------------------------------------------


def _sorteio_de_erros(
    rng: random.Random, tipo: str, lotes: int, guias: int, taxa: float
) -> dict[tuple[int, int], str]:
    """(lote, posição) -> regra. Cobre toda regra do tipo; a posição 0 de cada lote fica limpa."""
    regras = sorted(INJETORES[tipo])
    candidatas = [(lote, pos) for lote in range(lotes) for pos in range(1, guias)]
    quantidade = max(len(regras), round(taxa * lotes * guias))
    if quantidade > len(candidatas):
        raise ValueError(
            f"{tipo}: {quantidade} erros não cabem em {len(candidatas)} posições; "
            "aumente --lotes ou --guias"
        )
    posicoes = sorted(rng.sample(candidatas, quantidade))
    sequencia = [regras[i % len(regras)] for i in range(quantidade)]
    rng.shuffle(sequencia)
    return dict(zip(posicoes, sequencia, strict=True))


def _guia_manifesto(posicao: int, guia: Guia, erro: dict | None) -> dict:
    return {"posicao": posicao, "numero_guia_prestador": guia.numero, "erro": erro}


def _erro(categoria: str, regra: str, descricao: str) -> dict:
    return {"categoria": categoria, "regra": regra, "descricao": descricao}


@dataclass(frozen=True)
class Lote:
    arquivo: str
    tipo: str
    numero_lote: str
    conteudo: bytes
    guias: tuple[dict, ...]

    def manifesto(self) -> dict:
        return {
            "arquivo": self.arquivo,
            "tipo": self.tipo,
            "numero_lote": self.numero_lote,
            "guias": list(self.guias),
        }


def _lote_de_regras(
    rng: random.Random, tipo: str, indice: int, guias: int, erros: dict[tuple[int, int], str]
) -> tuple[str, list[Guia], list[dict]]:
    numero_lote = f"{PREFIXO[tipo]}{indice + 1:03d}"
    geradas: list[Guia] = []
    entradas: list[dict] = []
    for pos in range(guias):
        guia = GERADORES[tipo](rng, f"{numero_lote}-{pos + 1:04d}")
        regra = erros.get((indice, pos))
        erro = None
        if regra is not None:
            injecao = INJETORES[tipo][regra](guia, rng, [g.numero for g in geradas])
            guia = injecao.guia
            erro = _erro(CATEGORIA_REGRA, regra, injecao.descricao)
        geradas.append(guia)
        entradas.append(_guia_manifesto(pos + 1, guia, erro))
    return numero_lote, geradas, entradas


def _quebrar_data(guia: Guia) -> Guia:
    if isinstance(guia, GuiaConsulta):
        return replace(guia, data_atendimento=DATA_INEXISTENTE)
    return replace(guia, data_solicitacao=DATA_INEXISTENTE)


def _lotes_do_tipo(
    rng: random.Random, tipo: str, lotes: int, guias: int, taxa: float, sequencial: int
) -> list[Lote]:
    erros = _sorteio_de_erros(rng, tipo, lotes, guias, taxa)
    resultado = []
    for indice in range(lotes):
        numero_lote, geradas, entradas = _lote_de_regras(rng, tipo, indice, guias, erros)
        texto = mensagem(geradas, numero_lote, sequencial + indice, "10:00:00")
        resultado.append(
            Lote(f"{tipo}_{indice + 1:03d}.xml", tipo, numero_lote, com_hash(texto), tuple(entradas))
        )

    estrutural = _quebrar_data(GERADORES[tipo](rng, f"{PREFIXO[tipo]}XSD-0001"))
    hash_errado = GERADORES[tipo](rng, f"{PREFIXO[tipo]}HASH-0001")
    extras = (
        ("estrutural", estrutural, None,
         _erro(CATEGORIA_ESTRUTURAL, REGRA_XSD, f"data inexistente {DATA_INEXISTENTE}")),
        ("hash", hash_errado, HASH_ERRADO,
         _erro(CATEGORIA_HASH, REGRA_HASH, "hash do epílogo trocado")),
    )
    for deslocamento, (nome, guia, hash_informado, erro) in enumerate(extras, start=lotes):
        numero_lote = f"{PREFIXO[tipo]}{nome.upper()[:3]}"
        texto = mensagem((guia,), numero_lote, sequencial + deslocamento, "10:00:00")
        resultado.append(
            Lote(
                f"{tipo}_{nome}.xml",
                tipo,
                numero_lote,
                com_hash(texto, hash_informado),
                (_guia_manifesto(1, guia, erro),),
            )
        )
    return resultado


def gerar(
    pasta: Path,
    semente: int = SEMENTE_PADRAO,
    lotes: int = LOTES_PADRAO,
    guias: int = GUIAS_PADRAO,
    taxa_erro: float = TAXA_ERRO_PADRAO,
) -> dict:
    """Grava os lotes e o manifesto na pasta e devolve o manifesto."""
    if lotes < 1 or not 2 <= guias <= MAXIMO_GUIAS_XSD:
        raise ValueError(f"Use --lotes >= 1 e --guias entre 2 e {MAXIMO_GUIAS_XSD}")
    if not 0 <= taxa_erro < 1:
        raise ValueError("Use --taxa-erro entre 0 e 1 (exclusive)")
    rng = random.Random(semente)
    todos: list[Lote] = []
    for tipo in (CONSULTA, SP_SADT):
        todos.extend(_lotes_do_tipo(rng, tipo, lotes, guias, taxa_erro, len(todos) + 1))
    pasta.mkdir(parents=True, exist_ok=True)
    for lote in todos:
        (pasta / lote.arquivo).write_bytes(lote.conteudo)
    manifesto = {
        "formato": FORMATO_MANIFESTO,
        "versao_formato": VERSAO_MANIFESTO,
        "semente": semente,
        "lotes_por_tipo": lotes,
        "guias_por_lote": guias,
        "taxa_erro": taxa_erro,
        "lotes": [lote.manifesto() for lote in todos],
    }
    texto = json.dumps(manifesto, ensure_ascii=False, indent=2) + "\n"
    (pasta / MANIFESTO).write_text(texto, encoding="utf-8", newline="\n")
    return manifesto


def argumentos() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--saida", type=Path, default=SAIDA_PADRAO, help="pasta dos lotes")
    parser.add_argument("--semente", type=int, default=SEMENTE_PADRAO)
    parser.add_argument("--lotes", type=int, default=LOTES_PADRAO, help="lotes por tipo de guia")
    parser.add_argument("--guias", type=int, default=GUIAS_PADRAO, help="guias por lote")
    parser.add_argument("--taxa-erro", type=float, default=TAXA_ERRO_PADRAO)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = argumentos().parse_args(argv)
    manifesto = gerar(args.saida, args.semente, args.lotes, args.guias, args.taxa_erro)
    print(f"{len(manifesto['lotes'])} lotes e {MANIFESTO} em {args.saida}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
