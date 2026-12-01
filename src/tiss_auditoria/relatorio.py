"""Relatório JSON da auditoria de um lote. Formato em `docs/relatorio.schema.json`; ADR 0005.

A ordem das chaves é a ordem dos campos dos modelos abaixo. O relatório não tem data nem hora de
execução: o mesmo lote dá sempre os mesmos bytes.
"""
import json
from enum import StrEnum
from typing import Literal

from tiss_auditoria.modelo import Imutavel
from tiss_auditoria.regras import Severidade
from tiss_auditoria.validacao_xsd import TipoErro

FORMATO = "tiss-auditar/relatorio"
VERSAO_FORMATO = 1


class Situacao(StrEnum):
    SEM_ERROS = "sem-erros"
    COM_ERROS = "com-erros"
    FALHA_LEITURA = "falha-leitura"


# Código de saída da CLI para cada situação.
CODIGO_DE_SAIDA = {Situacao.SEM_ERROS: 0, Situacao.COM_ERROS: 1, Situacao.FALHA_LEITURA: 2}


class SituacaoHash(StrEnum):
    CONFERE_ISO_8859_1 = "confere-iso-8859-1"
    CONFERE_UTF_8 = "confere-utf-8"
    NAO_CONFERE = "nao-confere"
    NAO_CONFERIDO = "nao-conferido"


class TipoGuia(StrEnum):
    CONSULTA = "consulta"
    SP_SADT = "sp-sadt"


class AchadoRelatorio(Imutavel):
    regra: str
    severidade: Severidade
    campo: str
    linha: int | None
    motivo: str
    correcao: str
    codigo_glosa_tuss_38: str | None
    fonte: str


class ErroEstruturalRelatorio(Imutavel):
    tipo: TipoErro
    linha: int | None
    caminho: str
    motivo: str
    detalhe_tecnico: str
    codigo_glosa_tuss_38: str


class BlocoLote(Imutavel):
    numero_lote: str | None
    hash_epilogo: SituacaoHash
    regras_avaliadas: bool
    erros_estruturais: tuple[ErroEstruturalRelatorio, ...]
    achados: tuple[AchadoRelatorio, ...]


class GuiaRelatorio(Imutavel):
    numero_guia_prestador: str
    tipo: TipoGuia
    caminho: str
    achados: tuple[AchadoRelatorio, ...]


class Resumo(Imutavel):
    erros: int
    avisos: int
    guias: int


class Relatorio(Imutavel):
    formato: Literal["tiss-auditar/relatorio"]
    versao_formato: Literal[1]
    versao_tiss: str
    competencia_tuss: str
    arquivo: str
    situacao: Situacao
    resumo: Resumo
    lote: BlocoLote
    guias: tuple[GuiaRelatorio, ...]


def ordenar(achados: list[AchadoRelatorio]) -> tuple[AchadoRelatorio, ...]:
    """Ordem determinística: linha (sem linha por último), campo, regra e motivo."""
    return tuple(
        sorted(achados, key=lambda a: (a.linha is None, a.linha or 0, a.campo, a.regra, a.motivo))
    )


def resumir(lote: BlocoLote, guias: tuple[GuiaRelatorio, ...]) -> Resumo:
    achados = [*lote.achados, *(a for guia in guias for a in guia.achados)]
    erros = sum(a.severidade is Severidade.ERRO for a in achados)
    return Resumo(
        erros=len(lote.erros_estruturais) + erros,
        avisos=len(achados) - erros,
        guias=len(guias),
    )


def para_json(relatorio: Relatorio) -> str:
    """JSON estável: UTF-8 sem escapes, indentação 2, fim de linha LF e quebra no fim."""
    return json.dumps(relatorio.model_dump(mode="json"), ensure_ascii=False, indent=2) + "\n"


def codigo_de_saida(relatorio: Relatorio) -> int:
    return CODIGO_DE_SAIDA[relatorio.situacao]
