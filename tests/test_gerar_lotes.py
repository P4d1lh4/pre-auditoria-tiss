"""H8: gerador de lotes sintéticos com erros injetados e medição da detecção."""
import json
from collections import Counter
from dataclasses import replace
from datetime import date
from pathlib import Path

import gerar_amostra_spsadt
import gerar_lotes
import medir_deteccao
import pytest
from lxml import etree

from tiss_auditoria.hash_epilogo import Codificacao, conferir_hash
from tiss_auditoria.regras import registro_padrao
from tiss_auditoria.validacao_xsd import PARSER_SEGURO, validar

FIXTURES = Path(__file__).resolve().parent / "fixtures"
# Pequeno: 1 lote por tipo; 16 guias cabem as 13 regras da SP/SADT e sobram guias limpas.
PEQUENO = {"semente": 7, "lotes": 1, "guias": 16}
CATEGORIAS_EXTRAS = {gerar_lotes.CATEGORIA_ESTRUTURAL, gerar_lotes.CATEGORIA_HASH}


@pytest.fixture(scope="module")
def gerado(tmp_path_factory) -> tuple[Path, dict]:
    pasta = tmp_path_factory.mktemp("lotes")
    return pasta, gerar_lotes.gerar(pasta, **PEQUENO)


def _arquivos(pasta: Path) -> dict[str, bytes]:
    return {p.name: p.read_bytes() for p in sorted(pasta.iterdir())}


def test_mesma_semente_gera_os_mesmos_arquivos(gerado, tmp_path):
    pasta, _ = gerado
    gerar_lotes.gerar(tmp_path, **PEQUENO)
    assert _arquivos(tmp_path) == _arquivos(pasta)


def test_semente_diferente_gera_outros_lotes(gerado, tmp_path):
    pasta, _ = gerado
    gerar_lotes.gerar(tmp_path, **{**PEQUENO, "semente": 8})
    assert _arquivos(tmp_path) != _arquivos(pasta)


def test_manifesto_gravado_e_lista_todos_os_lotes(gerado):
    pasta, manifesto = gerado
    assert json.loads((pasta / gerar_lotes.MANIFESTO).read_text(encoding="utf-8")) == manifesto
    xml = {p.name for p in pasta.glob("*.xml")}
    assert xml == {lote["arquivo"] for lote in manifesto["lotes"]}


def test_lotes_com_guias_limpas_validam_no_xsd_e_tem_hash_conferido(gerado):
    pasta, manifesto = gerado
    limpas = 0
    for lote in manifesto["lotes"]:
        categorias = {g["erro"]["categoria"] for g in lote["guias"] if g["erro"]}
        if categorias & CATEGORIAS_EXTRAS:
            continue
        limpas += sum(g["erro"] is None for g in lote["guias"])
        conteudo = (pasta / lote["arquivo"]).read_bytes()
        assert validar(conteudo) == (), lote["arquivo"]
        raiz = etree.fromstring(conteudo, PARSER_SEGURO)
        assert conferir_hash(raiz) is Codificacao.ISO_8859_1, lote["arquivo"]
    assert limpas > 0


def test_toda_regra_do_registro_tem_erro_injetado_no_manifesto(gerado):
    _, manifesto = gerado
    injetadas = {
        g["erro"]["regra"]
        for lote in manifesto["lotes"]
        for g in lote["guias"]
        if g["erro"] and g["erro"]["categoria"] == gerar_lotes.CATEGORIA_REGRA
    }
    assert {regra.id for regra in registro_padrao().regras} <= injetadas


def test_dados_sinteticos_sem_carteira_real(gerado):
    pasta, _ = gerado
    for arquivo in pasta.glob("*.xml"):
        raiz = etree.fromstring(arquivo.read_bytes(), PARSER_SEGURO)
        carteiras = raiz.xpath("//*[local-name()='numeroCarteira']/text()")
        assert carteiras and all(c.startswith("SINT") for c in carteiras)


def test_poucas_guias_para_cobrir_as_regras_falha(tmp_path):
    with pytest.raises(ValueError, match="não cabem"):
        gerar_lotes.gerar(tmp_path, semente=1, lotes=1, guias=5)


def test_medicao_acha_todos_os_erros_sem_falso_positivo(gerado, vigencia_tuss):
    pasta, manifesto = gerado
    medicao = medir_deteccao.medir(pasta, manifesto, lambda: vigencia_tuss)
    assert medicao.nao_detectados == ()
    assert medicao.total_achados == medicao.total_injetados > 0
    assert medicao.falsos_positivos == ()


class VigenciaTudoVigente:
    """Diz que todo código está vigente: a regra de vigência deixa de achar o erro injetado."""

    def vigente_em(self, tabela: str, codigo: str, data: date) -> str | None:
        return "termo"


def test_erro_nao_achado_pela_regra_esperada_sai_com_codigo_1(monkeypatch, capsys, tmp_path):
    monkeypatch.setattr(medir_deteccao, "_carregar_vigencia", VigenciaTudoVigente)
    argv = ["--saida", str(tmp_path), "--semente", "7", "--lotes", "1", "--guias", "16"]
    assert medir_deteccao.main(argv) == 1
    saida = capsys.readouterr().out
    assert "NÃO DETECTADO" in saida and "tuss-codigo-vigente" in saida


class VigenciaNadaVigente:
    """Diz que nenhum código está vigente: as guias limpas passam a ter achado de erro."""

    def vigente_em(self, tabela: str, codigo: str, data: date) -> str | None:
        return None


def test_falso_positivo_em_guia_limpa_sai_com_codigo_1(monkeypatch, capsys, tmp_path):
    monkeypatch.setattr(medir_deteccao, "_carregar_vigencia", VigenciaNadaVigente)
    argv = ["--saida", str(tmp_path), "--semente", "7", "--lotes", "1", "--guias", "16"]
    assert medir_deteccao.main(argv) == 1
    assert "FALSO POSITIVO" in capsys.readouterr().out


def test_codigo_de_saida_por_motivo():
    base = medir_deteccao.Medicao(
        lotes=1, guias_limpas=1, falsos_positivos=(), avisos_em_limpas=0,
        injetados=Counter(), achados=Counter(), nao_detectados=(),
    )
    assert medir_deteccao.codigo_saida(base) == 0
    assert medir_deteccao.codigo_saida(replace(base, falsos_positivos=("g1",))) == 1
    assert medir_deteccao.codigo_saida(replace(base, nao_detectados=("g2",))) == 1


def test_main_imprime_as_duas_taxas_e_sai_com_0(monkeypatch, capsys, tmp_path, vigencia_tuss):
    monkeypatch.setattr(medir_deteccao, "_carregar_vigencia", lambda: vigencia_tuss)
    argv = ["--saida", str(tmp_path), "--semente", "7", "--lotes", "1", "--guias", "16"]
    assert medir_deteccao.main(argv) == 0
    saida = capsys.readouterr().out
    assert "Taxa de detecção dos erros injetados: " in saida
    assert "Taxa de falso positivo nas guias limpas (achado de erro): 0/" in saida


def test_amostra_spsadt_reproduz_a_fixture():
    assert gerar_amostra_spsadt.gerar() == (FIXTURES / "spsadt_valido.xml").read_bytes()
