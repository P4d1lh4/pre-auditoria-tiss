"""Testa interpretações do hash do epílogo contra XML TISS públicos no GitHub.

Uso: python -I investigar_hash.py   (precisa do `gh` autenticado)

Os XML encontrados podem conter dados reais de pacientes. O script baixa para uma pasta
temporária, calcula só os hashes, imprime contagens e apaga a pasta. Nunca imprime conteúdo.
"""
import base64
import collections
import hashlib
import json
import re
import subprocess
import tempfile
from pathlib import Path

from lxml import etree

NS = "http://www.ans.gov.br/padroes/tiss/schemas"
PARSER = etree.XMLParser(resolve_entities=False, no_network=True, load_dtd=False)
REPO_EXCLUIDO = "petrinhu/TISS_ANS_hash"  # vetores sintéticos gerados pela própria lib: circular


def gh(*args: str) -> str:
    return subprocess.run(["gh", *args], capture_output=True, text=True, check=True).stdout


def baixar(destino: Path) -> dict[Path, str]:
    achados = json.loads(gh("search", "code", "ans:epilogo", "--extension", "xml",
                            "--limit", "100", "--json", "repository,path,sha"))
    origem = {}
    for i, a in enumerate(achados):
        repo = a["repository"]["nameWithOwner"]
        if repo == REPO_EXCLUIDO:
            continue
        conteudo = gh("api", f"repos/{repo}/git/blobs/{a['sha']}", "--jq", ".content")
        arquivo = destino / f"{i}.xml"
        arquivo.write_bytes(base64.b64decode(conteudo))
        origem[arquivo] = repo
    return origem


def textos_folha(raiz: etree._Element, so_corpo: bool, com_comentarios: bool) -> str:
    partes, dentro = [], not so_corpo
    for el in raiz.iter():
        e_elemento = isinstance(el.tag, str)
        nome = etree.QName(el).localname if e_elemento else None
        if nome in ("prestadorParaOperadora", "operadoraParaPrestador"):
            dentro = True
        if nome == "epilogo":
            break
        if not e_elemento and not com_comentarios:
            continue
        if dentro and len(el) == 0:
            partes.append(el.text or "")
    return "".join(partes)


def com_espaco_entre_tags(raiz: etree._Element) -> str:
    partes = []
    for el in raiz.iter():
        if isinstance(el.tag, str) and etree.QName(el).localname == "epilogo":
            break
        partes += [el.text or "", el.tail or ""]
    return "".join(partes)


def variantes(raiz: etree._Element) -> dict[str, str]:
    textos = {
        "cabecalho+corpo, sem comentarios": textos_folha(raiz, so_corpo=False, com_comentarios=False),
        "cabecalho+corpo, com comentarios": textos_folha(raiz, so_corpo=False, com_comentarios=True),
        "so corpo": textos_folha(raiz, so_corpo=True, com_comentarios=False),
        "com espaco entre tags": com_espaco_entre_tags(raiz),
    }
    saida = {}
    for nome, texto in textos.items():
        for codificacao in ("iso-8859-1", "utf-8"):
            try:
                saida[f"{nome} | {codificacao}"] = hashlib.md5(texto.encode(codificacao)).hexdigest()
            except UnicodeEncodeError:
                pass
    return saida


def main() -> None:
    acertos, casos = collections.Counter(), collections.Counter()
    caixa, repos = collections.defaultdict(collections.Counter), set()
    with tempfile.TemporaryDirectory() as pasta:
        for arquivo, repo in baixar(Path(pasta)).items():
            try:
                raiz = etree.fromstring(arquivo.read_bytes(), PARSER)
            except etree.XMLSyntaxError:
                casos["xml invalido"] += 1
                continue
            informado = (raiz.findtext(f".//{{{NS}}}hash") or "").strip()
            if not re.fullmatch(r"[0-9a-fA-F]{32}", informado):
                casos["sem hash"] += 1
                continue
            repos.add(repo)
            casos["testados"] += 1
            caixa[repo]["maiusculas" if informado.isupper() else "minusculas"] += 1
            texto = textos_folha(raiz, so_corpo=False, com_comentarios=True)
            casos["com acento"] += any(ord(c) > 127 for c in texto)
            casos["com comentario"] += any(not isinstance(e.tag, str) for e in raiz.iter())
            bateram = [n for n, h in variantes(raiz).items() if h == informado.lower()]
            casos["bateu alguma"] += bool(bateram)
            acertos.update(bateram)
    print(f"repositorios: {len(repos)} | casos: {dict(casos)}")
    print("acertos por variante:")
    for nome in sorted(acertos, key=acertos.get, reverse=True):
        print(f"  {acertos[nome]:3} | {nome}")
    print("caixa do hash por repositorio:", {r: dict(c) for r, c in caixa.items()})


if __name__ == "__main__":
    main()
