"""
Módulo de alertas para NetAdmin API (Fase 13).
Envía notificaciones por Telegram Bot API y correo SMTP (Gmail).
Funciona sin credenciales configuradas (muestra mensaje informativo).
"""

import logging
import smtplib
from datetime import datetime
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

import requests

from app.config import (
    EMAIL_DESTINO,
    EMAIL_ENABLED,
    EMAIL_FROM,
    EMAIL_PASSWORD,
    EMAIL_REMITENTE,
    EMAIL_TO,
    EMAIL_USER,
    SMTP_PORT,
    SMTP_SERVER,
    TELEGRAM_BOT_TOKEN,
    TELEGRAM_CHAT_ID,
)

logger = logging.getLogger("netadmin.alertas")

_telegram_aviso_mostrado = False
_email_aviso_mostrado = False


def _timestamp() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def _telegram_disponible() -> bool:
    global _telegram_aviso_mostrado
    if TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID:
        return True
    if not _telegram_aviso_mostrado:
        logger.info(
            "Telegram no configurado (TELEGRAM_BOT_TOKEN / TELEGRAM_CHAT_ID). "
            "Las alertas por Telegram estarán desactivadas."
        )
        _telegram_aviso_mostrado = True
    return False


def _email_disponible() -> bool:
    global _email_aviso_mostrado
    if not EMAIL_ENABLED:
        if not _email_aviso_mostrado:
            logger.info(
                "Correo deshabilitado (EMAIL_ENABLED no es true). Las alertas por correo estarán desactivadas."
            )
            _email_aviso_mostrado = True
        return False
    if EMAIL_USER and EMAIL_PASSWORD and (EMAIL_FROM or EMAIL_REMITENTE) and (EMAIL_TO or EMAIL_DESTINO):
        return True
    if not _email_aviso_mostrado:
        logger.info(
            "Correo no configurado (EMAIL_USER / EMAIL_PASSWORD / EMAIL_FROM / EMAIL_TO). "
            "Las alertas por correo estarán desactivadas."
        )
        _email_aviso_mostrado = True
    return False


def enviar_telegram_detallado(
    tipo_evento: str,
    descripcion: str,
    hostname: str = "",
    ip: str = "",
) -> dict:
    """Envía una alerta a Telegram y devuelve detalles del resultado."""
    if not _telegram_disponible():
        return {
            "ok": False,
            "status_code": None,
            "response_text": None,
            "error": "Telegram no configurado. Verifica TELEGRAM_BOT_TOKEN y TELEGRAM_CHAT_ID.",
        }

    mensaje = (
        f"🔔 NetAdmin Alert\n"
        f"📅 {_timestamp()}\n"
        f"🏷 Tipo: {tipo_evento}\n"
        f"🖥 Hostname: {hostname or 'N/A'}\n"
        f"🌐 IP: {ip or 'N/A'}\n"
        f"📝 {descripcion}"
    )

    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
    try:
        respuesta = requests.post(
            url,
            json={"chat_id": TELEGRAM_CHAT_ID, "text": mensaje, "parse_mode": "HTML"},
            timeout=10,
        )
        logger.info(
            "Telegram request %s returned %s: %s",
            url,
            respuesta.status_code,
            respuesta.text,
        )
        return {
            "ok": respuesta.status_code == 200 and respuesta.json().get("ok", False),
            "status_code": respuesta.status_code,
            "response_text": respuesta.text,
            "error": None if respuesta.status_code == 200 and respuesta.json().get("ok", False) else respuesta.text,
        }
    except Exception as error:
        logger.warning("Error al enviar alerta Telegram: %s", error)
        return {
            "ok": False,
            "status_code": None,
            "response_text": None,
            "error": str(error),
        }


def enviar_telegram(
    tipo_evento: str,
    descripcion: str,
    hostname: str = "",
    ip: str = "",
) -> bool:
    """Envía una alerta al chat de Telegram configurado."""
    resultado = enviar_telegram_detallado(tipo_evento, descripcion, hostname, ip)
    return resultado["ok"]


def enviar_email_detallado(
    tipo_evento: str,
    descripcion: str,
    hostname: str = "",
    ip: str = "",
    estado_dispositivo: str = "",
) -> dict:
    """Envía un correo y devuelve el estado detallado del envío."""
    if not _email_disponible():
        return {
            "ok": False,
            "error": "Correo no configurado o deshabilitado. Verifica EMAIL_ENABLED y variables de entorno.",
        }

    asunto = f"[NetAdmin] {tipo_evento} - {hostname or ip or 'Sistema'}"
    cuerpo = (
        f"NetAdmin API - Alerta del sistema\n"
        f"{'=' * 40}\n"
        f"Fecha y hora: {_timestamp()}\n"
        f"Hostname: {hostname or 'N/A'}\n"
        f"Dirección IP: {ip or 'N/A'}\n"
        f"Estado del dispositivo: {estado_dispositivo or 'N/A'}\n"
        f"Tipo de evento: {tipo_evento}\n"
        f"Descripción: {descripcion}\n"
    )

    try:
        remitente = EMAIL_FROM or EMAIL_REMITENTE or EMAIL_USER
        destino = EMAIL_TO or EMAIL_DESTINO
        msg = MIMEMultipart()
        msg["From"] = remitente
        msg["To"] = destino
        msg["Subject"] = asunto
        msg.attach(MIMEText(cuerpo, "plain", "utf-8"))

        with smtplib.SMTP(SMTP_SERVER, SMTP_PORT) as servidor:
            servidor.starttls()
            servidor.login(EMAIL_USER, EMAIL_PASSWORD)
            servidor.sendmail(remitente, destino, msg.as_string())
        return {"ok": True, "error": ""}
    except Exception as error:
        logger.warning("Error al enviar alerta por correo: %s", error)
        return {"ok": False, "error": str(error)}


def enviar_email(
    tipo_evento: str,
    descripcion: str,
    hostname: str = "",
    ip: str = "",
    estado_dispositivo: str = "",
) -> bool:
    """Envía una alerta por correo electrónico vía SMTP Gmail."""
    resultado = enviar_email_detallado(
        tipo_evento, descripcion, hostname, ip, estado_dispositivo
    )
    return resultado["ok"]


def enviar_alerta(
    tipo_evento: str,
    descripcion: str,
    hostname: str = "",
    ip: str = "",
    estado_dispositivo: str = "",
) -> dict:
    """Envía alerta por Telegram y correo (si están configurados)."""
    return {
        "telegram": enviar_telegram(tipo_evento, descripcion, hostname, ip),
        "email": enviar_email(
            tipo_evento, descripcion, hostname, ip, estado_dispositivo
        ),
    }
