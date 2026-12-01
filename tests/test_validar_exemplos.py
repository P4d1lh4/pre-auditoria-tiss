"""H9: scripts/validar_exemplos.py, usado no CI para validar os XML de exemplo."""
from pathlib import Path

import validar_exemplos

TESTES = Path(__file__).resolve().parent
EXEMPLOS = [
    TESTES / "fixtures" / "valido.xml",
    TESTES / "fixtures" / "spsadt_valido.xml",
    TESTES / "golden" / "relatorio" / "limpo.xml",
]


def test_passa_com_os_exemplos_validos():
    assert validar_exemplos.main([str(p) for p in EXEMPLOS]) == 0


def test_falha_quando_um_exemplo_tem_erro_de_xsd():
    invalido = TESTES / "fixtures" / "data_invalida.xml"
    assert validar_exemplos.main([str(EXEMPLOS[0]), str(invalido)]) == 1


def test_falha_sem_arquivo():
    assert validar_exemplos.main([]) == 2
