"""Testes do motor e do catálogo inteiro: metadados, código de glosa, extensão e isolamento."""
import ast
import sys
from functools import cache
from pathlib import Path

import openpyxl
import pytest
from conftest import vigencia_das_amostras

from tiss_auditoria.regras import (
    Achado,
    Ocorrencia,
    Registro,
    Regra,
    Severidade,
    catalogo,
    descobrir,
    registro_padrao,
)
from tiss_auditoria.versao import COMPETENCIA_TUSS, RAIZ_PROJETO

PACOTE_REGRAS = RAIZ_PROJETO / "src" / "tiss_auditoria" / "regras"
TESTES_REGRAS = Path(__file__).resolve().parent
PLANILHA_TAB38 = RAIZ_PROJETO / "fontes-ans" / f"tuss-{COMPETENCIA_TUSS}" / "tuss_demais.xlsx"
REGRAS = registro_padrao().regras


@cache
def codigos_tabela_38() -> frozenset[str]:
    """Coluna "Código do Termo" da aba Tab 38, a partir da linha do cabeçalho.

    No modo read_only, o openpyxl devolve linhas vazias antes do título; por isso o cabeçalho é
    procurado em vez de lido numa linha fixa.
    """
    livro = openpyxl.load_workbook(PLANILHA_TAB38, read_only=True, data_only=True)
    try:
        linhas = livro["Tab 38"].iter_rows(values_only=True)
        cabecalho = next(linha for linha in linhas if linha and "Código do Termo" in linha)
        coluna = cabecalho.index("Código do Termo")
        return frozenset(
            str(int(c) if isinstance(c, float) else c).strip()
            for linha in linhas
            if (c := linha[coluna]) is not None
        )
    finally:
        livro.close()


def _modulo(regra: Regra) -> str:
    return regra.verificar.__module__.rsplit(".", 1)[-1]


def test_catalogo_tem_as_regras_da_historia():
    assert {r.id for r in REGRAS} == {
        "data-solicitacao-ate-execucao",
        "quantidade-positiva",
        "valor-item-quantidade-unitario",
        "valor-total-guia-soma-itens",
        "valor-procedimentos-soma-itens",
        "guia-repetida-no-lote",
        "sadt-tipo-consulta-condicionado",
        "sadt-hora-urgencia-condicionado",
        "sadt-valor-procedimentos-condicionado",
        "tuss-codigo-vigente",
        "tuss-tabela-procedimento",
        "tuss-tabela-propria",
        "cbo-executante-desconhecido",
    }


def test_tabela_38_lida_da_planilha():
    codigos = codigos_tabela_38()
    assert len(codigos) > 400
    assert {"1806", "5042"} <= codigos


@pytest.mark.parametrize("regra", REGRAS, ids=lambda r: r.id)
def test_regra_tem_metadados_e_glosa_da_tabela_38(regra: Regra):
    assert isinstance(regra.severidade, Severidade)
    for nome in ("id", "campo", "mensagem", "correcao", "fonte"):
        assert getattr(regra, nome).strip(), f"{regra.id}: metadado {nome} vazio"
    assert callable(regra.verificar)
    if regra.codigo_glosa is not None:
        assert regra.codigo_glosa in codigos_tabela_38(), (
            f"{regra.id}: código {regra.codigo_glosa} não existe na tabela TUSS 38"
        )


@pytest.mark.parametrize("regra", REGRAS, ids=lambda r: r.id)
def test_regra_tem_teste_que_passa_e_teste_que_falha(regra: Regra):
    arquivo = TESTES_REGRAS / f"test_{_modulo(regra)}.py"
    assert arquivo.exists(), f"{regra.id}: falta {arquivo.name}"
    nomes = {
        no.name
        for no in ast.walk(ast.parse(arquivo.read_text(encoding="utf-8")))
        if isinstance(no, ast.FunctionDef)
    }
    assert any(n.startswith("test_passa") for n in nomes), f"{arquivo.name}: falta test_passa*"
    assert any(n.startswith("test_falha") for n in nomes), f"{arquivo.name}: falta test_falha*"


@pytest.mark.parametrize(
    "arquivo",
    sorted(PACOTE_REGRAS.rglob("*.py")),
    ids=lambda p: p.relative_to(PACOTE_REGRAS).as_posix(),
)
def test_nenhum_modulo_de_regras_importa_lxml(arquivo: Path):
    arvore = ast.parse(arquivo.read_text(encoding="utf-8"))
    importados = set()
    for no in ast.walk(arvore):
        if isinstance(no, ast.Import):
            importados |= {a.name for a in no.names}
        elif isinstance(no, ast.ImportFrom) and no.module:
            importados.add(no.module)
    assert not {m for m in importados if m == "lxml" or m.startswith("lxml.")}


def _regra_falsa(id_: str = "regra-falsa") -> Regra:
    def verificar(lote):
        yield Ocorrencia(campo=lote.numero_lote.caminho, detalhe="sempre dispara.")

    return Regra(
        id=id_,
        severidade=Severidade.AVISO,
        campo="ans:numeroLote",
        mensagem="Regra de teste.",
        correcao="Nenhuma.",
        fonte="teste",
        codigo_glosa=None,
        verificar=verificar,
    )


def test_registra_regra_falsa_sem_editar_o_motor(lote_sadt):
    padrao = registro_padrao()
    estendido = padrao.com(_regra_falsa())
    assert len(padrao.regras) == len(REGRAS)  # registro original intacto
    assert estendido.avaliar(lote_sadt, vigencia_das_amostras(lote_sadt)) == (
        Achado(
            regra_id="regra-falsa",
            severidade=Severidade.AVISO,
            campo=lote_sadt.numero_lote.caminho,
            mensagem="Regra de teste. sempre dispara.",
            correcao="Nenhuma.",
            fonte="teste",
            codigo_glosa=None,
        ),
    )


def test_descobre_modulo_de_regra_novo_num_pacote(tmp_path, monkeypatch, lote_sadt):
    pacote = tmp_path / "regras_extras"
    pacote.mkdir()
    (pacote / "__init__.py").write_text("", encoding="utf-8")
    (pacote / "falsa.py").write_text(
        "from tiss_auditoria.regras.motor import Ocorrencia, Regra, Severidade\n"
        "REGRA = Regra(id='falsa-descoberta', severidade=Severidade.ERRO, campo='x',\n"
        "    mensagem='m.', correcao='c.', fonte='f', codigo_glosa=None,\n"
        "    verificar=lambda lote: [Ocorrencia(campo='x', detalhe='d.')])\n",
        encoding="utf-8",
    )
    monkeypatch.syspath_prepend(str(tmp_path))
    try:
        import regras_extras

        (achado,) = descobrir(regras_extras).avaliar(lote_sadt)
    finally:
        sys.modules.pop("regras_extras.falsa", None)
        sys.modules.pop("regras_extras", None)
    assert achado.regra_id == "falsa-descoberta"


def test_registro_recusa_id_repetido_ou_fora_do_padrao():
    with pytest.raises(ValueError, match="repetido"):
        Registro().com(_regra_falsa(), _regra_falsa())
    with pytest.raises(ValueError, match="padrão"):
        Registro().com(_regra_falsa("Regra Falsa"))


def test_catalogo_e_o_pacote_descoberto():
    assert descobrir(catalogo).regras == REGRAS


def test_amostras_validas_nao_geram_achado(lote_consulta, lote_sadt, vigencia_tuss):
    padrao = registro_padrao()
    assert padrao.avaliar(lote_consulta, vigencia_tuss) == ()
    assert padrao.avaliar(lote_sadt, vigencia_tuss) == ()


def test_regras_sem_vigencia_nao_recebem_consultor(lote_sadt):
    """As regras da H5 continuam com `verificar(lote)`; só as de terminologia pedem o consultor."""
    sem_vigencia = Registro().com(*(r for r in REGRAS if not r.usa_vigencia))
    assert {r.id for r in REGRAS if r.usa_vigencia} == {"tuss-codigo-vigente"}
    assert sem_vigencia.avaliar(lote_sadt) == ()


def test_registro_sem_consultor_recusa_regra_de_vigencia(lote_sadt):
    with pytest.raises(ValueError, match="tuss-codigo-vigente"):
        registro_padrao().avaliar(lote_sadt)
