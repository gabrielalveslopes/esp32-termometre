"""Utilidades de data/hora. Tudo é gravado em UTC; a conversão para o
horário local (Recife, UTC-3) é feita só na exibição (dashboard/PDF)."""
from datetime import datetime, timezone


def agora_utc() -> datetime:
    return datetime.now(timezone.utc)


def como_utc(valor: datetime) -> datetime:
    """Marca como UTC um datetime que veio "ingênuo" (sem fuso).
    O SQLite devolve datas sem fuso, mesmo gravadas em UTC; sem isto não dá
    para compará-las com agora_utc() nem enviá-las ao navegador corretamente."""
    if valor.tzinfo is None:
        return valor.replace(tzinfo=timezone.utc)
    return valor.astimezone(timezone.utc)
