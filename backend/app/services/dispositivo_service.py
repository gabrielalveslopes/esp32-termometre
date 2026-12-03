"""Último contato de cada ESP32 (guardado em memória: zera quando o servidor reinicia)."""
from datetime import datetime

from app.core.tempo import agora_utc

_contatos: dict[str, datetime] = {}
LIMITE_ONLINE_S = 15  # o firmware consulta a cada 2 s quando ocioso


def registrar_contato(device_id: str) -> None:
    _contatos[device_id] = agora_utc()


def dispositivos_conhecidos() -> list[str]:
    return list(_contatos)


def situacao(device_id: str) -> dict:
    t = _contatos.get(device_id)
    online = t is not None and (agora_utc() - t).total_seconds() <= LIMITE_ONLINE_S
    return {"id": device_id, "ultimo_contato": t.isoformat() if t else None, "online": online}
