"""
Módulo de base de datos SQLite para NetAdmin API (Fase 13).
Gestiona la conexión y creación de tablas en inventario.db.
"""

import sqlite3
from contextlib import contextmanager

from app.config import DATABASE_PATH


def _conectar() -> sqlite3.Connection:
    """
    Crea una conexión SQLite optimizada para acceso concurrente.
    """
    conn = sqlite3.connect(
        DATABASE_PATH,
        timeout=30,
        check_same_thread=False,
    )

    conn.row_factory = sqlite3.Row

    # Configuración recomendada
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA journal_mode = WAL")
    conn.execute("PRAGMA synchronous = NORMAL")
    conn.execute("PRAGMA busy_timeout = 30000")

    return conn


@contextmanager
def obtener_conexion():
    """
    Context manager para conexiones SQLite con commit/rollback automático.
    """
    conn = _conectar()
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db():
    """
    Crea las tablas necesarias si no existen.
    """
    with obtener_conexion() as conn:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS dispositivos (
                ip TEXT PRIMARY KEY,
                hostname TEXT DEFAULT 'desconocido',
                mac TEXT DEFAULT 'desconocida',
                tipo TEXT DEFAULT 'desconocido',
                sistema TEXT DEFAULT 'desconocido',
                estado TEXT DEFAULT 'activo',
                creado_en TEXT DEFAULT (datetime('now', 'localtime')),
                actualizado_en TEXT DEFAULT (datetime('now', 'localtime'))
            );

            CREATE TABLE IF NOT EXISTS usuarios (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                rol TEXT DEFAULT 'admin',
                creado_en TEXT DEFAULT (datetime('now', 'localtime'))
            );

            CREATE TABLE IF NOT EXISTS historial (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                fecha TEXT NOT NULL,
                hora TEXT NOT NULL,
                usuario TEXT DEFAULT 'sistema',
                ip TEXT DEFAULT '',
                hostname TEXT DEFAULT '',
                accion TEXT NOT NULL,
                descripcion TEXT DEFAULT ''
            );

            CREATE TABLE IF NOT EXISTS configuraciones (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                hostname TEXT NOT NULL,
                ip TEXT NOT NULL,
                contenido TEXT NOT NULL,
                guardado_en TEXT DEFAULT (datetime('now', 'localtime'))
            );

            CREATE INDEX IF NOT EXISTS idx_historial_fecha
                ON historial(fecha DESC, hora DESC);

            CREATE INDEX IF NOT EXISTS idx_config_hostname
                ON configuraciones(hostname, guardado_en DESC);
        """)


def limpiar_tablas_test():
    """
    Elimina todos los registros (solo para pruebas).
    """
    with obtener_conexion() as conn:
        conn.execute("DELETE FROM dispositivos")
        conn.execute("DELETE FROM historial")
        conn.execute("DELETE FROM configuraciones")
        conn.execute("DELETE FROM usuarios WHERE username != 'admin'")