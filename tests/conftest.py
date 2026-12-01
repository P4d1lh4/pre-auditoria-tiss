"""Carga real da TUSS, feita uma vez por sessão de teste (cerca de 4 s)."""
import duckdb
import pytest

from tiss_auditoria import tuss


@pytest.fixture(scope="session")
def foto_tuss() -> list[tuple]:
    return tuss.ler_foto()


@pytest.fixture(scope="session")
def con_tuss(foto_tuss):
    conexao = duckdb.connect()
    tuss.carregar(conexao, foto_tuss)
    yield conexao
    conexao.close()


@pytest.fixture(scope="session")
def vigencia_tuss(con_tuss) -> tuss.VigenciaTUSS:
    return tuss.VigenciaTUSS(con_tuss)
