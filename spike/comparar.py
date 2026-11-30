"""Compara lxml e xmlschema validando amostras contra o XSD oficial TISS 4.03.00.

O xmlschema valida a árvore já lida pelo lxml, para ter o número da linha (sourceline).
Também confere se o parser do lxml resolve entidade externa.
"""
import statistics
import sys
import time
from pathlib import Path
from typing import Callable

import xmlschema
from lxml import etree

PARSER_SEGURO = etree.XMLParser(resolve_entities=False, no_network=True, load_dtd=False)


def ler(caminho: Path) -> etree._ElementTree:
    return etree.ElementTree(etree.fromstring(caminho.read_bytes(), PARSER_SEGURO))


def mediana_ms(fn: Callable[[], object], rodadas: int = 30) -> float:
    tempos = []
    for _ in range(rodadas):
        inicio = time.perf_counter()
        fn()
        tempos.append(time.perf_counter() - inicio)
    return statistics.median(tempos) * 1000


def comparar_amostras(lx: etree.XMLSchema, xs: xmlschema.XMLSchema, pasta: Path) -> None:
    for f in sorted(pasta.glob("*.xml")):
        print(f"\n=== {f.name}")
        arvore = ler(f)
        ok = lx.validate(arvore)
        print(f"lxml: {'válido' if ok else f'{len(lx.error_log)} erro(s)'}")
        for e in lx.error_log:
            print(f"   linha {e.line} | {e.path} | {e.message[:140]}")
        erros = list(xs.iter_errors(arvore))
        print(f"xmlschema: {'válido' if not erros else f'{len(erros)} erro(s)'}")
        for e in erros:
            print(f"   linha {e.sourceline} | {e.path} | {(e.reason or e.message)[:140]}")


def conferir_entidade_externa(pasta: Path) -> None:
    segredo = pasta / "segredo.txt"
    segredo.write_text("SEGREDO")
    try:
        xml = (
            b'<?xml version="1.0"?><!DOCTYPE r [<!ENTITY e SYSTEM "'
            + segredo.resolve().as_uri().encode()
            + b'">]><r>&e;</r>'
        )
        parsers = {
            "padrão": etree.XMLParser(),
            "resolve_entities=True": etree.XMLParser(resolve_entities=True),
            "seguro": PARSER_SEGURO,
        }
        print()
        for nome, parser in parsers.items():
            try:
                print(f"entidade externa, parser {nome}: {etree.tostring(etree.fromstring(xml, parser))!r}")
            except etree.XMLSyntaxError as e:
                print(f"entidade externa, parser {nome}: recusado ({e})")
    finally:
        segredo.unlink()


def main() -> None:
    xsd, pasta = Path(sys.argv[1]), Path(sys.argv[2])
    inicio = time.perf_counter()
    lx = etree.XMLSchema(etree.parse(str(xsd)))
    carga_lx = time.perf_counter() - inicio
    inicio = time.perf_counter()
    xs = xmlschema.XMLSchema(str(xsd))
    carga_xs = time.perf_counter() - inicio
    print(f"carga do XSD: lxml {carga_lx:.2f} s | xmlschema {carga_xs:.2f} s")

    comparar_amostras(lx, xs, pasta)
    conferir_entidade_externa(pasta)

    valido = pasta / "valido.xml"
    arvore = ler(valido)
    print(
        f"\nmediana de 30 rodadas, valido.xml:"
        f"\n  só validação (árvore já lida): lxml {mediana_ms(lambda: lx.validate(arvore)):.2f} ms"
        f" | xmlschema {mediana_ms(lambda: xs.is_valid(arvore)):.2f} ms"
        f"\n  leitura + validação: lxml {mediana_ms(lambda: lx.validate(ler(valido))):.2f} ms"
        f" | xmlschema {mediana_ms(lambda: xs.is_valid(ler(valido))):.2f} ms"
    )


if __name__ == "__main__":
    main()
