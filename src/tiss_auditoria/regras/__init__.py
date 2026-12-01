"""Regras de coerência sobre o modelo interno. Motor em `motor.py`; regras em `catalogo/`."""
from tiss_auditoria.regras.motor import (
    Achado,
    ConsultorVigencia,
    Ocorrencia,
    Registro,
    Regra,
    Severidade,
    descobrir,
)


def registro_padrao() -> Registro:
    """Todas as regras do pacote `catalogo`."""
    from tiss_auditoria.regras import catalogo

    return descobrir(catalogo)


__all__ = [
    "Achado",
    "ConsultorVigencia",
    "Ocorrencia",
    "Registro",
    "Regra",
    "Severidade",
    "descobrir",
    "registro_padrao",
]
