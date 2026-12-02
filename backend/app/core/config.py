"""Configurações do backend, lidas de variáveis de ambiente / arquivo .env.

Nenhum valor sensível fica no código: tudo vem do .env (que não é versionado).
"""
from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # extra="ignore": variáveis desconhecidas no .env não geram erro.
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    server_ip: str = "192.168.3.9"
    app_host: str = "0.0.0.0"
    app_port: int = 8000
    database_url: str = "sqlite:///./thermo_iot.db"
    device_id: str = "thermo-01"
    device_token: str = ""  # vazio = autenticação do dispositivo desativada

    # Expiração de sessões "esquecidas" (segundos). Valores iniciais sugeridos:
    # ajuste no .env se necessário.
    aguardando_timeout_s: int = 600   # ESP32 não iniciou a sessão a tempo -> cancelada
    margem_expiracao_s: int = 60      # folga além da duração planejada, em andamento


@lru_cache
def get_settings() -> Settings:
    """Cria as configurações uma única vez e reutiliza."""
    return Settings()
