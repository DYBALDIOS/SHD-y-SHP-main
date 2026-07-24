"""
Módulo de configuraciones SSH para NetAdmin API (Fase 13).
Guarda configuraciones obtenidas vía SSH y las compara con difflib.
"""

import difflib
from typing import Optional

from app.database import obtener_conexion
from app.historial import registrar_evento


def guardar_configuracion(hostname: str, ip: str, contenido: str, usuario: str = "sistema") -> dict:
    """Almacena una nueva configuración SSH en la base de datos."""
    with obtener_conexion() as conn:
        cursor = conn.execute(
            """INSERT INTO configuraciones (hostname, ip, contenido)
               VALUES (?, ?, ?)""",
            (hostname, ip, contenido),
        )
        config_id = cursor.lastrowid
        guardado_en = conn.execute(
            "SELECT guardado_en FROM configuraciones WHERE id = ?", (config_id,)
        ).fetchone()["guardado_en"]

    return {
        "id": config_id,
        "hostname": hostname,
        "ip": ip,
        "guardado_en": guardado_en,
    }


def obtener_ultima_configuracion(hostname: str) -> Optional[dict]:
    """Obtiene la configuración más reciente de un hostname."""
    with obtener_conexion() as conn:
        fila = conn.execute(
            """SELECT id, hostname, ip, contenido, guardado_en
               FROM configuraciones WHERE hostname = ?
               ORDER BY guardado_en DESC LIMIT 1""",
            (hostname,),
        ).fetchone()
    return dict(fila) if fila else None


def obtener_penultima_configuracion(hostname: str) -> Optional[dict]:
    """Obtiene la segunda configuración más reciente para comparación."""
    with obtener_conexion() as conn:
        filas = conn.execute(
            """SELECT id, hostname, ip, contenido, guardado_en
               FROM configuraciones WHERE hostname = ?
               ORDER BY guardado_en DESC LIMIT 2""",
            (hostname,),
        ).fetchall()
    return dict(filas[1]) if len(filas) >= 2 else None


def comparar_configuraciones(hostname: str, usuario: str = "sistema") -> dict:
    """
    Compara la configuración actual con la anterior usando difflib.
    Retorna líneas agregadas, eliminadas y modificadas.
    """
    actual = obtener_ultima_configuracion(hostname)
    if actual is None:
        return {
            "hostname": hostname,
            "mensaje": "No hay configuraciones guardadas para este hostname",
            "agregadas": [],
            "eliminadas": [],
            "modificadas": [],
        }

    anterior = obtener_penultima_configuracion(hostname)
    if anterior is None:
        return {
            "hostname": hostname,
            "mensaje": "Solo existe una configuración; no hay anterior para comparar",
            "configuracion_actual_id": actual["id"],
            "guardado_en": actual["guardado_en"],
            "agregadas": actual["contenido"].splitlines(),
            "eliminadas": [],
            "modificadas": [],
        }

    lineas_anterior = anterior["contenido"].splitlines(keepends=True)
    lineas_actual = actual["contenido"].splitlines(keepends=True)

    diff = list(difflib.unified_diff(lineas_anterior, lineas_actual, lineterm=""))

    agregadas = []
    eliminadas = []
    modificadas = []

    for linea in diff:
        if linea.startswith("+") and not linea.startswith("+++"):
            agregadas.append(linea[1:].rstrip("\n"))
        elif linea.startswith("-") and not linea.startswith("---"):
            eliminadas.append(linea[1:].rstrip("\n"))

    # Detectar líneas modificadas (eliminada + agregada consecutiva en diff)
    matcher = difflib.SequenceMatcher(None, lineas_anterior, lineas_actual)
    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag == "replace":
            for k in range(min(i2 - i1, j2 - j1)):
                modificadas.append({
                    "anterior": lineas_anterior[i1 + k].rstrip("\n"),
                    "actual": lineas_actual[j1 + k].rstrip("\n"),
                })

    if agregadas or eliminadas or modificadas:
        registrar_evento(
            accion="cambio_configuracion",
            descripcion=f"Cambios detectados en {hostname}: "
                        f"+{len(agregadas)} -{len(eliminadas)} ~{len(modificadas)}",
            usuario=usuario,
            ip=actual["ip"],
            hostname=hostname,
        )

    return {
        "hostname": hostname,
        "configuracion_anterior_id": anterior["id"],
        "configuracion_actual_id": actual["id"],
        "guardado_anterior": anterior["guardado_en"],
        "guardado_actual": actual["guardado_en"],
        "agregadas": agregadas,
        "eliminadas": eliminadas,
        "modificadas": modificadas,
        "total_cambios": len(agregadas) + len(eliminadas) + len(modificadas),
    }
