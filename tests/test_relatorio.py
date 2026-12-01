"""Relatório JSON (H7): golden por camada, JSON Schema de docs/, estabilidade e logs."""
import json
import logging
from pathlib import Path

import jsonschema
import pytest

from tiss_auditoria.pipeline import REGRAS_DO_LOTE, auditar
from tiss_auditoria.regras import registro_padrao
from tiss_auditoria.relatorio import Situacao, codigo_de_saida, para_json

RAIZ = Path(__file__).resolve().parents[1]
GOLDEN = RAIZ / "tests" / "golden" / "relatorio"
SCHEMA = json.loads((RAIZ / "docs" / "relatorio.schema.json").read_text(encoding="utf-8"))
LOTES = sorted(p.stem for p in GOLDEN.glob("*.xml"))
MALFORMADO = b"<?xml version='1.0'?><ans:mensagemTISS xmlns:ans='x'><a></b></ans:mensagemTISS>"


@pytest.fixture
def gerar(vigencia_tuss):
    def _gerar(nome: str, conteudo: bytes | None = None) -> str:
        if conteudo is None:
            conteudo = (GOLDEN / f"{nome}.xml").read_bytes()
        return para_json(auditar(conteudo, f"{nome}.xml", lambda: vigencia_tuss))

    return _gerar


def _esperado(nome: str) -> str:
    return (GOLDEN / f"{nome}.json").read_text(encoding="utf-8").replace("\r\n", "\n")


def test_golden_tem_lote_limpo_e_um_erro_de_cada_camada():
    assert {"limpo", "erro_xsd", "erro_hash", "erro_regra"} <= set(LOTES)
    for nome in LOTES:
        assert (GOLDEN / f"{nome}.json").exists()


@pytest.mark.parametrize("nome", LOTES)
def test_relatorio_igual_ao_golden(gerar, nome):
    assert gerar(nome) == _esperado(nome)


@pytest.mark.parametrize("nome", LOTES)
def test_duas_execucoes_dao_o_mesmo_relatorio(gerar, nome):
    assert gerar(nome) == gerar(nome)


@pytest.mark.parametrize("nome", LOTES)
def test_relatorio_valida_contra_o_json_schema(gerar, nome):
    jsonschema.validate(json.loads(gerar(nome)), SCHEMA)


def test_relatorio_de_falha_de_leitura_valida_contra_o_json_schema(gerar):
    relatorio = json.loads(gerar("malformado", MALFORMADO))
    jsonschema.validate(relatorio, SCHEMA)
    assert relatorio["situacao"] == "falha-leitura"
    assert relatorio["lote"]["hash_epilogo"] == "nao-conferido"
    assert relatorio["lote"]["erros_estruturais"][0]["tipo"] == "leitura"


def test_schema_rejeita_chave_desconhecida(gerar):
    relatorio = json.loads(gerar("limpo"))
    relatorio["lote"]["extra"] = 1
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(relatorio, SCHEMA)


def _relatorio(gerar, nome: str) -> dict:
    return json.loads(gerar(nome))


def test_limpo_sem_achados(gerar):
    relatorio = _relatorio(gerar, "limpo")
    assert relatorio["situacao"] == "sem-erros"
    assert relatorio["lote"]["hash_epilogo"] == "confere-iso-8859-1"
    assert relatorio["lote"]["achados"] == []
    assert [g["achados"] for g in relatorio["guias"]] == [[]]


def test_erro_xsd_traz_erros_estruturais_e_nao_roda_regras(gerar):
    relatorio = _relatorio(gerar, "erro_xsd")
    lote = relatorio["lote"]
    assert relatorio["situacao"] == "com-erros"
    assert lote["regras_avaliadas"] is False
    assert relatorio["guias"] == []
    assert [(e["tipo"], e["linha"]) for e in lote["erros_estruturais"]] == [("esquema", 15)]


def test_xsd_falho_nao_carrega_a_tuss():
    def nao_chamar():
        raise AssertionError("a TUSS não deveria ser carregada")

    relatorio = auditar((GOLDEN / "erro_xsd.xml").read_bytes(), "erro_xsd.xml", nao_chamar)
    assert relatorio.situacao is Situacao.COM_ERROS


def test_erro_hash_vira_achado_do_lote_com_glosa_5014(gerar):
    lote = _relatorio(gerar, "erro_hash")["lote"]
    assert lote["hash_epilogo"] == "nao-confere"
    assert [(a["regra"], a["severidade"], a["codigo_glosa_tuss_38"]) for a in lote["achados"]] == [
        ("hash-epilogo-divergente", "erro", "5014")
    ]


def test_hash_so_em_utf_8_e_aviso(gerar):
    relatorio = _relatorio(gerar, "aviso_hash_utf8")
    assert relatorio["situacao"] == "sem-erros"
    assert relatorio["resumo"] == {"erros": 0, "avisos": 1, "guias": 1}
    assert [a["regra"] for a in relatorio["lote"]["achados"]] == ["hash-epilogo-utf-8"]


def test_erro_regra_agrupado_na_guia_com_linha(gerar):
    relatorio = _relatorio(gerar, "erro_regra")
    (guia,) = relatorio["guias"]
    assert guia["numero_guia_prestador"] == "S0001"
    assert [(a["regra"], a["severidade"], a["linha"]) for a in guia["achados"]] == [
        ("data-solicitacao-ate-execucao", "erro", 18),
        ("data-solicitacao-ate-execucao", "erro", 19),
        ("cbo-executante-desconhecido", "aviso", 20),
    ]
    assert relatorio["lote"]["achados"] == []


def test_guia_repetida_fica_no_bloco_do_lote(gerar):
    relatorio = _relatorio(gerar, "guia_repetida")
    assert [a["regra"] for a in relatorio["lote"]["achados"]] == ["guia-repetida-no-lote"]
    assert [g["achados"] for g in relatorio["guias"]] == [[], []]


def test_regras_do_lote_existem_no_registro():
    assert REGRAS_DO_LOTE <= {regra.id for regra in registro_padrao().regras}


@pytest.mark.parametrize(
    ("nome", "codigo"), [("limpo", 0), ("aviso_hash_utf8", 0), ("erro_regra", 1), ("erro_xsd", 1)]
)
def test_codigo_de_saida_pela_situacao(vigencia_tuss, nome, codigo):
    relatorio = auditar((GOLDEN / f"{nome}.xml").read_bytes(), nome, lambda: vigencia_tuss)
    assert codigo_de_saida(relatorio) == codigo


# Valores de campo das amostras que não podem aparecer em log.
CONTEUDO_DE_GUIA = (
    "S0001",  # número da guia do prestador
    "0000000000000002",  # carteira
    "40304361",  # código de procedimento
    "999999",  # CBO e registro ANS
    "2026-11-03",  # data de execução
    "2026-02-30",  # data inválida da amostra do XSD
    "Ficticio",  # nome
    "Fictícia",
    "PREST0001",
    "mensagemTISS",  # nada do XML
)


@pytest.mark.parametrize("nome", [*LOTES, "malformado"])
def test_logs_nao_tem_conteudo_de_guia(gerar, caplog, nome):
    caplog.set_level(logging.DEBUG)
    gerar(nome, MALFORMADO if nome == "malformado" else None)
    assert caplog.records
    texto = "\n".join(r.getMessage() for r in caplog.records)
    for valor in CONTEUDO_DE_GUIA:
        assert valor not in texto
