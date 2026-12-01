"""Valida XML de exemplo contra o XSD do TISS 4.03.00 e sai com 1 se algum tiver erro (CI, H9).

Uso: .venv/Scripts/python scripts/validar_exemplos.py arquivo.xml [arquivo.xml ...]
"""
import sys
from pathlib import Path

from tiss_auditoria.validacao_xsd import validar
from tiss_auditoria.versao import VERSAO_TISS


def main(argv: list[str] | None = None) -> int:
    arquivos = [Path(a) for a in (sys.argv[1:] if argv is None else argv)]
    if not arquivos:
        print("Informe ao menos um arquivo XML.", file=sys.stderr)
        return 2
    com_erro = 0
    for arquivo in arquivos:
        erros = validar(arquivo.read_bytes())
        print(f"{arquivo.as_posix()}: {len(erros)} erro(s) no XSD TISS {VERSAO_TISS}")
        for erro in erros:
            print(f"  linha {erro.linha}: {erro.caminho} {erro.mensagem}")
        com_erro += bool(erros)
    return 1 if com_erro else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
