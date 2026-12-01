"""CLI `tiss-auditar` instalada pelo pyproject: códigos de saída 0, 1 e 2."""
import os
import subprocess
import sys
from pathlib import Path

import pytest

from tests.test_relatorio import CONTEUDO_DE_GUIA, GOLDEN, MALFORMADO

NOME = "tiss-auditar.exe" if sys.platform == "win32" else "tiss-auditar"
EXECUTAVEL = Path(sys.executable).parent / NOME


def _rodar(*args: str | Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [str(EXECUTAVEL), *map(str, args)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=120,
        check=False,
        env={**os.environ, "PYTHONIOENCODING": "utf-8"},
    )


def test_cli_instalada():
    assert EXECUTAVEL.exists()


@pytest.mark.parametrize(("nome", "codigo"), [("limpo", 0), ("erro_regra", 1), ("erro_hash", 1)])
def test_saida_0_sem_erros_e_1_com_erros(tmp_path, nome, codigo):
    saida = tmp_path / "relatorio.json"
    resultado = _rodar(GOLDEN / f"{nome}.xml", "--saida", saida)
    assert resultado.returncode == codigo, resultado.stderr
    esperado = (GOLDEN / f"{nome}.json").read_text(encoding="utf-8").replace("\r\n", "\n")
    assert saida.read_bytes() == esperado.encode("utf-8")
    for valor in CONTEUDO_DE_GUIA:
        assert valor not in resultado.stderr


def test_saida_1_com_erro_de_xsd_e_relatorio_na_saida_padrao():
    resultado = _rodar(GOLDEN / "erro_xsd.xml")
    assert resultado.returncode == 1
    assert '"situacao": "com-erros"' in resultado.stdout


def test_saida_2_com_xml_malformado(tmp_path):
    lote = tmp_path / "quebrado.xml"
    lote.write_bytes(MALFORMADO)
    saida = tmp_path / "relatorio.json"
    resultado = _rodar(lote, "--saida", saida)
    assert resultado.returncode == 2
    assert '"situacao": "falha-leitura"' in saida.read_text(encoding="utf-8")


def test_saida_2_com_arquivo_inexistente(tmp_path):
    saida = tmp_path / "relatorio.json"
    resultado = _rodar(tmp_path / "nao_existe.xml", "--saida", saida)
    assert resultado.returncode == 2
    assert not saida.exists()
