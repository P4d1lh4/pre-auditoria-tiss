import importlib.util
from datetime import date
from pathlib import Path

import duckdb
import pytest

from tiss_auditoria import tuss

RAIZ = Path(__file__).resolve().parents[1]
ZIP_AUXILIARES = RAIZ / "fontes-ans" / "brutos" / "Padrao_TISS_arquivos_auxiliares_202609.zip"


@pytest.fixture(scope="module")
def foto():
    return tuss.ler_foto()


@pytest.fixture(scope="module")
def con(foto):
    conexao = duckdb.connect()
    tuss.carregar(conexao, foto)
    yield conexao
    conexao.close()


def test_carregar_duas_vezes_nao_muda_a_contagem(foto):
    conexao = duckdb.connect()
    primeira = tuss.carregar(conexao, foto)
    segunda = tuss.carregar(conexao, foto)
    assert primeira == segunda > 0


def test_chave_tabela_codigo_inicio_e_unica(con):
    repetidas = con.execute(
        "SELECT count(*) FROM (SELECT tabela, codigo, inicio_vigencia FROM tuss_vigencia "
        "GROUP BY ALL HAVING count(*) > 1)"
    ).fetchall()[0][0]
    assert repetidas == 0


def test_versoes_do_mesmo_codigo_nao_se_sobrepoem(con):
    sobrepostas = con.execute(
        "SELECT count(*) FROM (SELECT fim_vigencia, lead(inicio_vigencia) OVER "
        "(PARTITION BY tabela, codigo ORDER BY inicio_vigencia) AS seguinte FROM tuss_vigencia) "
        "WHERE seguinte <= fim_vigencia"
    ).fetchall()[0][0]
    assert sobrepostas == 0


def test_codigo_alterado_troca_de_termo_na_virada_da_vigencia(con):
    antigo = tuss.vigente_em(con, "22", "40103072", date(2026, 9, 30))
    novo = tuss.vigente_em(con, "22", "40103072", date(2026, 10, 1))
    assert antigo == "Audiometria tonal limiar com testes de discriminação"
    assert novo == "Audiometria tonal limiar"


@pytest.mark.parametrize("codigo", ["50000802", "50001043"])
def test_fim_de_vigencia_e_inclusivo(con, codigo):
    assert tuss.vigente_em(con, "22", codigo, date(2026, 12, 31)) is not None
    assert tuss.vigente_em(con, "22", codigo, date(2027, 1, 1)) is None


def test_antes_do_inicio_de_vigencia_nao_esta_vigente(con):
    assert tuss.vigente_em(con, "22", "40103072", date(2009, 2, 12)) is None


def test_codigo_inexistente_devolve_none(con):
    assert tuss.vigente_em(con, "22", "99999999", date(2026, 10, 1)) is None


def test_tabela_errada_devolve_none(con):
    assert tuss.vigente_em(con, "38", "40103072", date(2026, 10, 1)) is None


@pytest.mark.skipif(not ZIP_AUXILIARES.exists(), reason="zip bruto da ANS não versionado")
def test_script_reproduz_o_csv_versionado_byte_a_byte(tmp_path):
    spec = importlib.util.spec_from_file_location(
        "extrair_historico_tuss", RAIZ / "scripts" / "extrair_historico_tuss.py"
    )
    script = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(script)
    saida = tmp_path / "historico_tuss.csv"
    script.main([str(ZIP_AUXILIARES), "--saida", str(saida)])
    assert saida.read_bytes() == tuss.CSV_HISTORICO.read_bytes()
