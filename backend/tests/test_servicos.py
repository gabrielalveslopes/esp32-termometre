"""Testes das regras puras (média e classificação)."""
import math

import pytest

from app.services.media_service import calcular_estatisticas
from app.services.sessao_service import nome_para_display
from app.services.temperatura_service import Limites, classificar

LIM = Limites(baixa=36.0, sem_elevacao=37.3, febricula=37.8, elevada=39.0)


def test_estatisticas_basicas():
    e = calcular_estatisticas([36.0, 36.2, 36.4, 36.6, 36.8])
    assert e.media == pytest.approx(36.4)
    assert (e.minima, e.maxima, e.quantidade) == (36.0, 36.8, 5)
    assert e.desvio_padrao == pytest.approx(math.sqrt(0.1))  # amostral (n-1)


def test_estatisticas_vazia_e_unica():
    assert calcular_estatisticas([]) is None
    e = calcular_estatisticas([36.5])
    assert e.media == 36.5 and e.desvio_padrao is None


@pytest.mark.parametrize("t,esperado", [
    (35.99, "baixa"), (36.0, "sem_elevacao"), (37.3, "sem_elevacao"),
    (37.31, "febricula"), (37.8, "febricula"), (37.81, "elevada"),
    (39.0, "elevada"), (39.01, "muito_elevada"),
])
def test_classificacao_nas_bordas(t, esperado):
    assert classificar(t, LIM) == esperado


def test_nome_para_display_ascii():
    assert nome_para_display("  João   Álvaro da Conceição ") == "JOAO ALVARO DA CONCEICA"
