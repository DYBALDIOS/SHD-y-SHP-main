"""
Configuración del sistema NetAdmin API (Fase 13).
Lee variables de entorno desde .env con valores por defecto seguros.
"""

import os
from pathlib import Path

from dotenv import load_dotenv

# Cargar .env desde la raíz del proyecto
_raiz = Path(__file__).resolve().parent.parent
load_dotenv(_raiz / ".env")

# JWT
SECRET_KEY = os.getenv("SECRET_KEY", "netadmin-clave-secreta-cambiar-en-produccion")
JWT_EXPIRATION = int(os.getenv("JWT_EXPIRATION", "60"))  # minutos
ALGORITHM = "HS256"

# Base de datos
DATABASE_PATH = os.getenv("DATABASE_PATH", str(_raiz / "inventario.db"))

# Escaneo automático
RANGO_ESCANEO = os.getenv("RANGO_ESCANEO", "192.168.1.0/24")

# Telegram (opcional)
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID", "")

# Correo electrónico (opcional)
EMAIL_ENABLED = os.getenv("EMAIL_ENABLED", "false").lower() in ("1", "true", "yes")
SMTP_SERVER = os.getenv("SMTP_SERVER", "smtp.gmail.com")
SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
EMAIL_USER = os.getenv("EMAIL_USER", "")
EMAIL_PASSWORD = os.getenv("EMAIL_PASSWORD", "")
EMAIL_FROM = os.getenv("EMAIL_FROM", "")
EMAIL_TO = os.getenv("EMAIL_TO", "")

# Compatibilidad con nombres antiguos
EMAIL_REMITENTE = os.getenv("EMAIL_REMITENTE", EMAIL_FROM)
EMAIL_DESTINO = os.getenv("EMAIL_DESTINO", EMAIL_TO)

# Modo pruebas (desactiva scheduler)
TESTING = os.getenv("TESTING", "false").lower() in ("1", "true", "yes")

# Carpetas de salida
REPORTES_DIR = str(_raiz / "reportes")
