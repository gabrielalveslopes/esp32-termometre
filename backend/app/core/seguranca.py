"""Autenticação simples do ESP32 por token (opcional)."""
import secrets

from fastapi import Header, HTTPException

from app.core.config import get_settings


def exigir_dispositivo(x_device_token: str | None = Header(default=None)) -> None:
    """Se DEVICE_TOKEN estiver definido no .env, o ESP32 precisa enviar o mesmo
    valor no cabeçalho X-Device-Token (é o que o firmware já faz).
    Se estiver vazio, a verificação fica desativada."""
    esperado = get_settings().device_token
    if not esperado:
        return
    if not x_device_token or not secrets.compare_digest(x_device_token, esperado):
        raise HTTPException(status_code=401, detail="Token do dispositivo ausente ou inválido.")
