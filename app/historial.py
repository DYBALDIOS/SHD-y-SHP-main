"""
Módulo de historial de cambios para NetAdmin API (Fase 13).
Registra y consulta eventos del sistema: altas, bajas, escaneos, etc.
"""

from datetime import datetime
from typing import Optional
import sqlite3

from app.database import obtener_conexion


def _ahora() -> tuple[str, str]:
    ahora = datetime.now()
    return ahora.strftime("%Y-%m-%d"), ahora.strftime("%H:%M:%S")


def registrar_evento(
    accion: str,
    descripcion: str = "",
    usuario: str = "sistema",
    ip: str = "",
    hostname: str = "",
    conn: sqlite3.Connection | None = None,
) -> dict:
    """Inserta un registro en el historial de cambios.

    Si se provee `conn`, se reutiliza esa conexión (evita abrir
    conexiones anidadas y reduce riesgo de locks). Si no, se abre
    una conexión nueva.
    """
    fecha, hora = _ahora()
    if conn is None:
        with obtener_conexion() as _conn:
            cursor = _conn.execute(
                """INSERT INTO historial (fecha, hora, usuario, ip, hostname, accion, descripcion)
                   VALUES (?, ?, ?, ?, ?, ?, ?)""",
                (fecha, hora, usuario, ip, hostname, accion, descripcion),
            )
            registro_id = cursor.lastrowid
    else:
        cursor = conn.execute(
            """INSERT INTO historial (fecha, hora, usuario, ip, hostname, accion, descripcion)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (fecha, hora, usuario, ip, hostname, accion, descripcion),
        )
        registro_id = cursor.lastrowid

    return {
        "id": registro_id,
        "fecha": fecha,
        "hora": hora,
        "usuario": usuario,
        "ip": ip,
        "hostname": hostname,
        "accion": accion,
        "descripcion": descripcion,
    }


def listar_historial(limite: int = 100, accion: Optional[str] = None) -> list:
    """Consulta el historial ordenado del más reciente al más antiguo."""
    with obtener_conexion() as conn:
        if accion:
            filas = conn.execute(
                """SELECT id, fecha, hora, usuario, ip, hostname, accion, descripcion
                   FROM historial WHERE accion = ?
                   ORDER BY fecha DESC, hora DESC LIMIT ?""",
                (accion, limite),
            ).fetchall()
        else:
            filas = conn.execute(
                """SELECT id, fecha, hora, usuario, ip, hostname, accion, descripcion
                   FROM historial ORDER BY fecha DESC, hora DESC LIMIT ?""",
                (limite,),
            ).fetchall()

    return [dict(fila) for fila in filas]


def obtener_recientes(limite: int = 10) -> list:
    """Retorna los últimos N eventos del historial."""
    return listar_historial(limite=limite)
