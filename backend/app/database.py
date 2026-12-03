"""Conexão com o banco (SQLAlchemy), criação das tabelas e dados iniciais."""
from collections.abc import Iterator

from sqlalchemy import create_engine, event, select
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import get_settings


class Base(DeclarativeBase):
    """Classe base de todos os modelos (tabelas)."""


def criar_engine(url: str) -> Engine:
    """Cria a conexão. Para SQLite, ativa as chaves estrangeiras, que vêm
    DESLIGADAS por padrão nesse banco (sem isso a integridade não é garantida)."""
    eh_sqlite = url.startswith("sqlite")
    kwargs = {"connect_args": {"check_same_thread": False}} if eh_sqlite else {}
    eng = create_engine(url, **kwargs)
    if eh_sqlite:
        @event.listens_for(eng, "connect")
        def _ativar_chaves_estrangeiras(dbapi_conn, _registro):
            cursor = dbapi_conn.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.close()
    return eng


engine = criar_engine(get_settings().database_url)
SessionLocal = sessionmaker(bind=engine, autoflush=False)


def get_db() -> Iterator[Session]:
    """Dependência do FastAPI: abre uma sessão de banco por requisição e a fecha no fim."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# Limites iniciais da classificação. Foram COPIADOS do firmware original
# (tela ociosa) e são PARÂMETROS EXPERIMENTAIS: o MLX90614 mede temperatura
# superficial e estes valores não são critérios clínicos validados.
CONFIGURACOES_PADRAO = [
    ("limite_baixa", "36.0", "Abaixo deste valor (°C): temperatura baixa"),
    ("limite_sem_elevacao", "37.3", "Até este valor (°C): sem elevação detectada"),
    ("limite_febricula", "37.8", "Até este valor (°C): febrícula"),
    ("limite_elevada", "39.0", "Até este valor (°C): temperatura elevada; acima: muito elevada"),
    ("minimo_validas_percentual", "50", "Percentual mínimo de leituras válidas para a sessão ser conclusiva"),
]


def semear_configuracoes(db: Session) -> None:
    """Insere os limites iniciais SEM sobrescrever valores já alterados pelo usuário."""
    from app.models import Configuracao

    for chave, valor, descricao in CONFIGURACOES_PADRAO:
        if db.get(Configuracao, chave) is None:
            db.add(Configuracao(chave=chave, valor=valor, descricao=descricao, experimental=True))
    db.commit()


def criar_tabelas(eng: Engine | None = None) -> None:
    """Cria as tabelas que ainda não existem e carrega os limites iniciais."""
    import app.models  # noqa: F401  (registra os modelos no Base.metadata)

    eng = eng or engine
    Base.metadata.create_all(bind=eng)
    with Session(eng) as db:
        semear_configuracoes(db)
