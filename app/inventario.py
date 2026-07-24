"""
Módulo de inventario: CRUD de dispositivos con SQLite (Fase 13).
Sustituye el almacenamiento en memoria por persistencia en inventario.db.
"""

from typing import Optional
import sqlite3

from app.alertas import enviar_alerta
from app.database import obtener_conexion
from app.historial import registrar_evento


def _fila_a_dict(fila) -> dict:
    return {
        "ip": fila["ip"],
        "hostname": fila["hostname"],
        "mac": fila["mac"],
        "tipo": fila["tipo"],
        "sistema": fila["sistema"],
        "estado": fila["estado"],
    }


def agregar_dispositivo(
    dispositivo: dict,
    usuario: str = "sistema",
    origen: str = "manual",
    conn: sqlite3.Connection | None = None,
) -> dict:
    """Agrega un dispositivo nuevo o actualiza si la IP ya existe.

    Si se provee `conn`, se reutiliza esa conexión (evita abrir
    conexiones anidadas). Si no, se abre una conexión temporal.
    """
    def _do(conn_local: sqlite3.Connection):
        fila_existente = conn_local.execute(
            "SELECT ip, hostname, mac, tipo, sistema, estado FROM dispositivos WHERE ip = ?",
            (dispositivo["ip"],),
        ).fetchone()
        existente = dict(fila_existente) if fila_existente else None

        if existente:
            campos = []
            valores = []
            for clave in ("hostname", "mac", "tipo", "sistema", "estado"):
                if clave in dispositivo and dispositivo[clave] is not None:
                    campos.append(f"{clave} = ?")
                    valores.append(dispositivo[clave])
            if campos:
                campos.append("actualizado_en = datetime('now', 'localtime')")
                valores.append(dispositivo["ip"])
                conn_local.execute(
                    f"UPDATE dispositivos SET {', '.join(campos)} WHERE ip = ?",
                    valores,
                )

            resultado_row = conn_local.execute(
                "SELECT ip, hostname, mac, tipo, sistema, estado FROM dispositivos WHERE ip = ?",
                (dispositivo["ip"],),
            ).fetchone()
            resultado = _fila_a_dict(resultado_row) if resultado_row else None

            if origen == "escaneo_auto":
                return resultado

            registrar_evento(
                accion="modificacion",
                descripcion=f"Dispositivo {dispositivo['ip']} actualizado",
                usuario=usuario,
                ip=dispositivo["ip"],
                hostname=resultado.get("hostname", ""),
                conn=conn_local,
            )
            if existente.get("estado") != resultado.get("estado"):
                enviar_alerta(
                    "cambio_estado",
                    f"Estado cambiado a {resultado.get('estado')}",
                    hostname=resultado.get("hostname", ""),
                    ip=dispositivo["ip"],
                    estado_dispositivo=resultado.get("estado", ""),
                )
            else:
                enviar_alerta(
                    "modificacion_dispositivo",
                    f"Dispositivo {dispositivo['ip']} modificado",
                    hostname=resultado.get("hostname", ""),
                    ip=dispositivo["ip"],
                    estado_dispositivo=resultado.get("estado", ""),
                )
            return resultado

        conn_local.execute(
            """INSERT INTO dispositivos (ip, hostname, mac, tipo, sistema, estado)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (
                dispositivo["ip"],
                dispositivo.get("hostname", "desconocido"),
                dispositivo.get("mac", "desconocida"),
                dispositivo.get("tipo", "desconocido"),
                dispositivo.get("sistema", "desconocido"),
                dispositivo.get("estado", "activo"),
            ),
        )

        return _fila_a_dict(conn_local.execute(
            "SELECT ip, hostname, mac, tipo, sistema, estado FROM dispositivos WHERE ip = ?",
            (dispositivo["ip"],),
        ).fetchone())

    if conn is None:
        with obtener_conexion() as _conn:
            resultado = _do(_conn)
        accion = "alta_escaneo" if origen == "escaneo_auto" else "alta"
        registrar_evento(
            accion=accion,
            descripcion=f"Dispositivo {dispositivo['ip']} agregado al inventario",
            usuario=usuario,
            ip=dispositivo["ip"],
            hostname=dispositivo.get("hostname", ""),
        )
        enviar_alerta(
            "alta_dispositivo" if origen != "escaneo_auto" else "nuevo_dispositivo",
            f"Dispositivo {dispositivo['ip']} agregado",
            hostname=dispositivo.get("hostname", ""),
            ip=dispositivo["ip"],
            estado_dispositivo=dispositivo.get("estado", "activo"),
        )
        return resultado
    else:
        resultado = _do(conn)
        # registrar_evento debe ser llamado por el llamador cuando se use conn
        return resultado


def listar_dispositivos(conn: sqlite3.Connection | None = None) -> list:
    if conn is None:
        with obtener_conexion() as _conn:
            filas = _conn.execute(
                "SELECT ip, hostname, mac, tipo, sistema, estado FROM dispositivos ORDER BY ip"
            ).fetchall()
    else:
        filas = conn.execute(
            "SELECT ip, hostname, mac, tipo, sistema, estado FROM dispositivos ORDER BY ip"
        ).fetchall()
    return [_fila_a_dict(f) for f in filas]


def buscar_dispositivo(ip: str, conn: sqlite3.Connection | None = None) -> dict | None:
    if conn is None:
        with obtener_conexion() as _conn:
            fila = _conn.execute(
                "SELECT ip, hostname, mac, tipo, sistema, estado FROM dispositivos WHERE ip = ?",
                (ip,),
            ).fetchone()
    else:
        fila = conn.execute(
            "SELECT ip, hostname, mac, tipo, sistema, estado FROM dispositivos WHERE ip = ?",
            (ip,),
        ).fetchone()
    return _fila_a_dict(fila) if fila else None


def actualizar_dispositivo(
    ip: str,
    datos: dict,
    usuario: str = "sistema",
    conn: sqlite3.Connection | None = None,
) -> dict | None:
    """Actualiza campos de un dispositivo existente."""
    if buscar_dispositivo(ip, conn=conn) is None:
        return None

    campos = []
    valores = []
    for clave, valor in datos.items():
        if valor is not None:
            campos.append(f"{clave} = ?")
            valores.append(valor)

    if not campos:
        return buscar_dispositivo(ip, conn=conn)

    campos.append("actualizado_en = datetime('now', 'localtime')")
    valores.append(ip)

    if conn is None:
        with obtener_conexion() as _conn:
            _conn.execute(
                f"UPDATE dispositivos SET {', '.join(campos)} WHERE ip = ?",
                valores,
            )
            resultado = buscar_dispositivo(ip, conn=_conn)
            registrar_evento(
                accion="modificacion",
                descripcion=f"Dispositivo {ip} modificado",
                usuario=usuario,
                ip=ip,
                hostname=resultado.get("hostname", ""),
                conn=_conn,
            )
    else:
        conn.execute(f"UPDATE dispositivos SET {', '.join(campos)} WHERE ip = ?", valores)
        resultado = buscar_dispositivo(ip, conn=conn)
        registrar_evento(
            accion="modificacion",
            descripcion=f"Dispositivo {ip} modificado",
            usuario=usuario,
            ip=ip,
            hostname=resultado.get("hostname", ""),
            conn=conn,
        )

    enviar_alerta(
        "modificacion_dispositivo",
        f"Dispositivo {ip} modificado",
        hostname=resultado.get("hostname", ""),
        ip=ip,
        estado_dispositivo=resultado.get("estado", ""),
    )
    return resultado


def eliminar_dispositivo(ip: str, usuario: str = "sistema", conn: sqlite3.Connection | None = None) -> bool:
    dispositivo = buscar_dispositivo(ip, conn=conn)
    if dispositivo is None:
        return False

    if conn is None:
        with obtener_conexion() as _conn:
            _conn.execute("DELETE FROM dispositivos WHERE ip = ?", (ip,))
            registrar_evento(
                accion="eliminacion",
                descripcion=f"Dispositivo {ip} eliminado del inventario",
                usuario=usuario,
                ip=ip,
                hostname=dispositivo.get("hostname", ""),
                conn=_conn,
            )
    else:
        conn.execute("DELETE FROM dispositivos WHERE ip = ?", (ip,))
        registrar_evento(
            accion="eliminacion",
            descripcion=f"Dispositivo {ip} eliminado del inventario",
            usuario=usuario,
            ip=ip,
            hostname=dispositivo.get("hostname", ""),
            conn=conn,
        )

    enviar_alerta(
        "eliminacion_dispositivo",
        f"Dispositivo {ip} eliminado",
        hostname=dispositivo.get("hostname", ""),
        ip=ip,
        estado_dispositivo=dispositivo.get("estado", ""),
    )
    return True


def buscar_por_tipo_o_estado(
    tipo: Optional[str] = None,
    estado: Optional[str] = None,
    conn: sqlite3.Connection | None = None,
) -> list:
    consulta = "SELECT ip, hostname, mac, tipo, sistema, estado FROM dispositivos WHERE 1=1"
    params = []
    if tipo:
        consulta += " AND tipo = ?"
        params.append(tipo)
    if estado:
        consulta += " AND estado = ?"
        params.append(estado)
    consulta += " ORDER BY ip"

    if conn is None:
        with obtener_conexion() as _conn:
            filas = _conn.execute(consulta, params).fetchall()
    else:
        filas = conn.execute(consulta, params).fetchall()
    return [_fila_a_dict(f) for f in filas]


def marcar_inactivos(ips_activas: set, usuario: str = "sistema", conn: sqlite3.Connection | None = None) -> int:
    """Marca como inactivos los dispositivos que no respondieron al escaneo."""
    contador = 0
    if conn is None:
        with obtener_conexion() as _conn:
            dispositivos = listar_dispositivos(conn=_conn)
            for dispositivo in dispositivos:
                if dispositivo["ip"] not in ips_activas and dispositivo["estado"] == "activo":
                    actualizar_dispositivo(dispositivo["ip"], {"estado": "inactivo"}, usuario=usuario, conn=_conn)
                    contador += 1
    else:
        dispositivos = listar_dispositivos(conn=conn)
        for dispositivo in dispositivos:
            if dispositivo["ip"] not in ips_activas and dispositivo["estado"] == "activo":
                actualizar_dispositivo(dispositivo["ip"], {"estado": "inactivo"}, usuario=usuario, conn=conn)
                contador += 1
    return contador


def obtener_estadisticas() -> dict:
    """Estadísticas del inventario para dashboard y reportes."""
    dispositivos = listar_dispositivos()
    total = len(dispositivos)
    activos = sum(1 for d in dispositivos if d.get("estado") == "activo")
    inactivos = total - activos
    tipos = len(set(d.get("tipo") for d in dispositivos))

    if total == 0:
        estado_red = "sin dispositivos"
    elif inactivos == 0:
        estado_red = "operativa"
    elif activos == 0:
        estado_red = "crítica"
    elif inactivos / total > 0.3:
        estado_red = "degradada"
    else:
        estado_red = "operativa con alertas"

    return {
        "total": total,
        "activos": activos,
        "inactivos": inactivos,
        "tipos_distintos": tipos,
        "estado_red": estado_red,
    }
