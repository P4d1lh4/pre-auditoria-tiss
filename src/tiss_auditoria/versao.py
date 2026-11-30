"""Ponto único da versão do padrão TISS e da competência TUSS usadas pelo projeto."""
from pathlib import Path

VERSAO_TISS = "4.03.00"
COMPETENCIA_TUSS = "202609"

RAIZ_PROJETO = Path(__file__).resolve().parents[2]
XSD_RAIZ = (
    RAIZ_PROJETO / "fontes-ans" / f"xsd-{VERSAO_TISS}"
    / f"tissV{VERSAO_TISS.replace('.', '_')}.xsd"
)
