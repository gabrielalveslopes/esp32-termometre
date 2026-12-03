"""Regras do ciclo de vida da sessão: finalização, cancelamento, expiração e alertas."""
import logging
import math
import unicodedata
from datetime import timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.tempo import agora_utc, como_utc
from app.models import Medicao, Resultado, Sessao, StatusSessao
from app.services.media_service import calcular_estatisticas
from app.services.temperatura_service import (
    carregar_limites,
    carregar_minimo_validas_pct,
    classificar,
)

log = logging.getLogger("thermo")

ABERTAS = (StatusSessao.AGUARDANDO.value, StatusSessao.EM_ANDAMENTO.value)
FINAIS = (StatusSessao.CONCLUIDA.value, StatusSessao.INCONCLUSIVA.value, StatusSessao.CANCELADA.value)


def leituras_esperadas(sessao: Sessao) -> int:
    """Mesma conta do firmware: duração / intervalo (mínimo 1)."""
    return max(1, (sessao.duracao_planejada * 1000) // sessao.intervalo_leitura)


def nome_para_display(nome: str) -> str:
    """Converte o nome para ASCII maiúsculo e limita a 23 caracteres."""
    ascii_ = unicodedata.normalize("NFKD", nome).encode("ascii", "ignore").decode("ascii")
    texto = " ".join(ascii_.upper().split())
    return texto[:23]


def finalizar_sessao(db: Session, sessao: Sessao) -> Sessao:
    """Calcula o resultado a partir das medições GRAVADAS (nunca de valores digitados)
    e fecha a sessão. Leituras inválidas ficam fora da média."""
    medicoes = db.scalars(
        select(Medicao).where(Medicao.sessao_id == sessao.id).order_by(Medicao.numero_leitura)
    ).all()
    validas = [m.temperatura_objeto for m in medicoes if m.valida and m.temperatura_objeto is not None]
    est = calcular_estatisticas(validas)

    minimo = max(1, math.ceil(round(leituras_esperadas(sessao) * carregar_minimo_validas_pct(db) / 100, 6)))
    conclusiva = est is not None and len(validas) >= minimo
    classificacao = classificar(est.media, carregar_limites(db)) if conclusiva else None

    # Duração efetiva: do relógio do ESP32 (ms_desde_inicio); sem ele, pelas datas.
    ms = [m.ms_desde_inicio for m in medicoes if m.ms_desde_inicio is not None]
    if len(ms) >= 2:
        duracao = (max(ms) - min(ms)) / 1000
    elif len(medicoes) >= 2:
        duracao = (como_utc(medicoes[-1].data_hora) - como_utc(medicoes[0].data_hora)).total_seconds()
    else:
        duracao = 0.0 if medicoes else None

    resultado = sessao.resultado or Resultado(sessao_id=sessao.id)
    resultado.media = est.media if est else None
    resultado.minima = est.minima if est else None
    resultado.maxima = est.maxima if est else None
    resultado.desvio_padrao = est.desvio_padrao if est else None
    resultado.quantidade_validas = len(validas)
    resultado.quantidade_invalidas = len(medicoes) - len(validas)
    resultado.duracao_efetiva_s = duracao
    resultado.classificacao = classificacao
    resultado.data_processamento = agora_utc()
    sessao.resultado = resultado

    sessao.quantidade_leituras = len(medicoes)
    sessao.data_fim = agora_utc()
    sessao.status = StatusSessao.CONCLUIDA.value if conclusiva else StatusSessao.INCONCLUSIVA.value
    db.commit()
    return sessao


def cancelar_sessao(db: Session, sessao: Sessao) -> Sessao:
    sessao.status = StatusSessao.CANCELADA.value
    sessao.data_fim = agora_utc()
    db.commit()
    return sessao


def expirar_sessoes_antigas(db: Session) -> None:
    """Resolve sessões 'esquecidas' para não bloquear o aparelho:
    - aguardando há muito tempo (ESP32 nunca pegou) -> cancelada;
    - em andamento além da duração + margem (ESP32 desligou/caiu) -> finalizada com o
      que foi recebido (normalmente inconclusiva)."""
    cfg = get_settings()
    agora = agora_utc()
    for s in db.scalars(select(Sessao).where(Sessao.status.in_(ABERTAS))).all():
        if s.status == StatusSessao.AGUARDANDO.value:
            if agora - como_utc(s.criada_em) > timedelta(seconds=cfg.aguardando_timeout_s):
                log.warning("Sessão %s cancelada: ninguém a iniciou a tempo.", s.id)
                cancelar_sessao(db, s)
        else:
            inicio = como_utc(s.data_inicio or s.criada_em)
            if agora - inicio > timedelta(seconds=s.duracao_planejada + cfg.margem_expiracao_s):
                log.warning("Sessão %s expirou em andamento; finalizando com o recebido.", s.id)
                finalizar_sessao(db, s)


def gerar_alertas(sessao: Sessao) -> list[str]:
    """Alertas derivados dos dados gravados (não há alerta inventado)."""
    alertas: list[str] = []
    if sessao.status == StatusSessao.CANCELADA.value:
        alertas.append("Sessão interrompida antes do término.")
    elif sessao.status in FINAIS:
        esperado = leituras_esperadas(sessao)
        if sessao.quantidade_leituras < esperado:
            alertas.append(f"Faltaram leituras: {sessao.quantidade_leituras} de {esperado} esperadas "
                           "(possível perda de comunicação).")
        r = sessao.resultado
        if r and r.quantidade_invalidas > 0:
            alertas.append(f"{r.quantidade_invalidas} leitura(s) inválida(s) "
                           "(sensor desconectado ou fora da faixa).")
        if sessao.status == StatusSessao.INCONCLUSIVA.value:
            alertas.append("Leituras válidas insuficientes: resultado inconclusivo.")
    return alertas
