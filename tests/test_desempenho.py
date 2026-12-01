"""H9: scripts/desempenho.py com volume mínimo (o volume de 1.000 guias roda só pelo script)."""
import desempenho
import gerar_lotes


def test_mede_so_os_lotes_com_o_numero_de_guias_pedido(tmp_path, vigencia_tuss):
    manifesto = gerar_lotes.gerar(tmp_path, semente=7, lotes=1, guias=16)
    lotes = desempenho.lotes_medidos(tmp_path, manifesto)

    resultado = desempenho.medir(lotes, vigencia_tuss)

    # 1 lote de 16 guias por tipo (o mínimo em que cabem as regras da SP/SADT);
    # os 4 lotes extras de uma guia ficam de fora.
    assert len(manifesto["lotes"]) == 6
    assert (resultado.lotes, resultado.guias) == (2, 32)
    assert resultado.segundos > 0
    assert resultado.milissegundos_por_guia == 1000 * resultado.segundos / 32
