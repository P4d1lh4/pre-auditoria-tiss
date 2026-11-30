from pathlib import Path

from tiss_auditoria import versao

SRC = Path(__file__).resolve().parents[1] / "src"


def test_versao_e_o_unico_lugar_com_a_versao_tiss():
    com_versao = [
        p.relative_to(SRC).as_posix()
        for p in SRC.rglob("*.py")
        if "4.03.00" in p.read_text(encoding="utf-8")
    ]
    assert com_versao == ["tiss_auditoria/versao.py"]


def test_valores_da_versao():
    assert versao.VERSAO_TISS == "4.03.00"
    assert versao.COMPETENCIA_TUSS == "202609"
    assert versao.XSD_RAIZ.name == "tissV4_03_00.xsd"
    assert versao.XSD_RAIZ.is_file()
