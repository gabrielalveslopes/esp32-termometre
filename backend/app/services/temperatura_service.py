"""Validação de faixa e classificação INDICATIVA de temperatura superficial.

Os limites vêm da tabela `configuracoes` (parâmetros experimentais, não
validados clinicamente). O resultado NÃO é um diagnóstico médico."""
from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Configuracao

# Faixas físicas do MLX90614 (datasheet), as mesmas usadas no firmware.
FAIXA_OBJETO = (-70.0, 380.0)
FAIXA_AMBIENTE = (-40.0, 125.0)

ROTULOS = {
    "baixa": "Temperatura baixa",
    "sem_elevacao": "Sem elevação detectada",
    "febricula": "Febrícula",
    "elevada": "Temperatura elevada",
    "muito_elevada": "Temperatura muito elevada",
}

AVISO = ("Classificação indicativa de temperatura superficial por infravermelho; "
         "não é diagnóstico médico nem equivale à temperatura corporal interna.")


class ConfiguracaoInvalida(Exception):
    """Limites ausentes, não numéricos ou fora de ordem na tabela de configurações."""


@dataclass(frozen=True)
class Limites:
    baixa: float
    sem_elevacao: float
    febricula: float
    elevada: float


def _valores(db: Session) -> dict[str, str]:
    return {c.chave: c.valor for c in db.scalars(select(Configuracao))}


def carregar_limites(db: Session) -> Limites:
    valores = _valores(db)
    try:
        lim = Limites(
            baixa=float(valores["limite_baixa"]),
            sem_elevacao=float(valores["limite_sem_elevacao"]),
            febricula=float(valores["limite_febricula"]),
            elevada=float(valores["limite_elevada"]),
        )
    except (KeyError, ValueError) as erro:
        raise ConfiguracaoInvalida(f"Limites de classificação ausentes ou inválidos: {erro!r}") from erro
    if not (lim.baixa < lim.sem_elevacao < lim.febricula < lim.elevada):
        raise ConfiguracaoInvalida("Os limites de classificação precisam estar em ordem crescente.")
    return lim


def carregar_minimo_validas_pct(db: Session) -> float:
    try:
        pct = float(_valores(db)["minimo_validas_percentual"])
    except (KeyError, ValueError) as erro:
        raise ConfiguracaoInvalida("minimo_validas_percentual ausente ou inválido.") from erro
    if not (0 < pct <= 100):
        raise ConfiguracaoInvalida("minimo_validas_percentual deve estar entre 0 e 100.")
    return pct


def classificar(media: float, lim: Limites) -> str:
    """Mesma lógica de comparação do firmware (abaixo / até / até / até / acima)."""
    if media < lim.baixa:
        return "baixa"
    if media <= lim.sem_elevacao:
        return "sem_elevacao"
    if media <= lim.febricula:
        return "febricula"
    if media <= lim.elevada:
        return "elevada"
    return "muito_elevada"
