"""
Escaneo automático programado con APScheduler (Fase 13).
Ejecuta un escaneo de red cada 5 minutos usando el rango configurado en .env.
"""

import logging

from apscheduler.schedulers.background import BackgroundScheduler

from app.alertas import enviar_alerta
from app.config import RANGO_ESCANEO
from app.escaner import escanear_red
from app.historial import registrar_evento
from app.inventario import agregar_dispositivo, listar_dispositivos, marcar_inactivos

logger = logging.getLogger("netadmin.scheduler")
scheduler = BackgroundScheduler()


def ejecutar_escaneo_automatico():
    """Escanea la red, detecta nuevos dispositivos y actualiza estados."""
    try:
        # Primero realizar el escaneo (operación de red larga) sin mantener
        # la conexión a la base de datos abierta.
        resultado = escanear_red(RANGO_ESCANEO)
        ips_detectadas = {d["ip"] for d in resultado}
        nuevos = 0
        actualizados = 0

        from app.database import obtener_conexion

        # Aplicar cambios usando una única conexión para todo el batch.
        with obtener_conexion() as conn:
            ips_conocidas = {d["ip"] for d in listar_dispositivos(conn=conn)}

            for dispositivo in resultado:
                if dispositivo["ip"] not in ips_conocidas:
                    agregar_dispositivo(dispositivo, usuario="sistema", origen="escaneo_auto", conn=conn)
                    nuevos += 1
                    enviar_alerta(
                        "nuevo_dispositivo",
                        f"Nuevo dispositivo detectado en escaneo automático: {dispositivo['ip']}",
                        hostname=dispositivo.get("hostname", ""),
                        ip=dispositivo["ip"],
                        estado_dispositivo=dispositivo.get("estado", "activo"),
                    )
                else:
                    anterior = next(d for d in listar_dispositivos(conn=conn) if d["ip"] == dispositivo["ip"])
                    agregar_dispositivo(dispositivo, usuario="sistema", origen="escaneo_auto", conn=conn)
                    if anterior.get("estado") != dispositivo.get("estado"):
                        enviar_alerta(
                            "cambio_estado",
                            f"Estado cambiado de {anterior.get('estado')} a {dispositivo.get('estado')}",
                            hostname=dispositivo.get("hostname", ""),
                            ip=dispositivo["ip"],
                            estado_dispositivo=dispositivo.get("estado", ""),
                        )
                    actualizados += 1

            inactivos = marcar_inactivos(ips_detectadas, usuario="sistema", conn=conn)

            descripcion = (
                f"Escaneo automático de {RANGO_ESCANEO}: "
                f"{len(resultado)} activos, {nuevos} nuevos, "
                f"{actualizados} actualizados, {inactivos} marcados inactivos"
            )
            registrar_evento(
                accion="escaneo_automatico",
                descripcion=descripcion,
                usuario="sistema",
                conn=conn,
            )
            logger.info(descripcion)

        enviar_alerta(
            "escaneo_automatico",
            descripcion,
        )

    except Exception as error:
        logger.error("Error en escaneo automático: %s", error)
        registrar_evento(
            accion="escaneo_automatico",
            descripcion=f"Error en escaneo automático: {error}",
            usuario="sistema",
        )


def iniciar_scheduler():
    """Inicia el scheduler con escaneo cada 5 minutos."""
    if not scheduler.running:
        scheduler.add_job(
            ejecutar_escaneo_automatico,
            "interval",
            minutes=5,
            id="escaneo_automatico",
            replace_existing=True,
        )
        scheduler.start()
        logger.info("Scheduler iniciado: escaneo cada 5 min en %s", RANGO_ESCANEO)


def detener_scheduler():
    """Detiene el scheduler (útil para pruebas)."""
    if scheduler.running:
        scheduler.shutdown(wait=False)
