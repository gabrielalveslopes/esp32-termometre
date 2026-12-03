"""Estatísticas das leituras. Recebe SÓ temperaturas válidas."""
import math
from collections.abc import Sequence
from dataclasses import dataclass


@dataclass(frozen=True)
class Estatisticas:
    media: float
    minima: float
    maxima: float
    desvio_padrao: float | None  # None com menos de 2 leituras
    quantidade: int


def calcular_estatisticas(temperaturas: Sequence[float]) -> Estatisticas | None:
    """Média = soma das temperaturas / quantidade (como definido na especificação).
    Desvio padrão AMOSTRAL (divisor n-1). Retorna None se não houver leituras."""
    n = len(temperaturas)
    if n == 0:
        return None
    media = sum(temperaturas) / n
    desvio = None
    if n >= 2:
        desvio = math.sqrt(sum((t - media) ** 2 for t in temperaturas) / (n - 1))
    return Estatisticas(media, min(temperaturas), max(temperaturas), desvio, n)
