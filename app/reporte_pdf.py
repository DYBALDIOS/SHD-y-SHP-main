"""
Generación de reportes PDF con ReportLab (Fase 13).
Crea reportes profesionales del inventario, historial y estadísticas.
"""

import os
from datetime import datetime

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from app.config import REPORTES_DIR
from app.configuraciones import comparar_configuraciones
from app.database import obtener_conexion
from app.historial import listar_historial
from app.inventario import listar_dispositivos, obtener_estadisticas


def _estilos():
    base = getSampleStyleSheet()
    titulo = ParagraphStyle(
        "TituloPortada",
        parent=base["Title"],
        fontSize=28,
        spaceAfter=30,
        textColor=colors.HexColor("#1a365d"),
    )
    subtitulo = ParagraphStyle(
        "Subtitulo",
        parent=base["Normal"],
        fontSize=14,
        textColor=colors.HexColor("#4a5568"),
        spaceAfter=12,
    )
    seccion = ParagraphStyle(
        "Seccion",
        parent=base["Heading1"],
        fontSize=16,
        spaceBefore=20,
        spaceAfter=10,
        textColor=colors.HexColor("#2b6cb0"),
    )
    return base, titulo, subtitulo, seccion


def generar_reporte_pdf(usuario: str = "admin") -> str:
    """
    Genera un reporte PDF completo y lo guarda en reportes/.
    Retorna la ruta del archivo generado.
    """
    os.makedirs(REPORTES_DIR, exist_ok=True)
    ahora = datetime.now()
    nombre_archivo = f"reporte_{ahora.strftime('%Y%m%d_%H%M%S')}.pdf"
    ruta = os.path.join(REPORTES_DIR, nombre_archivo)

    doc = SimpleDocTemplate(ruta, pagesize=letter)
    base, titulo_estilo, subtitulo_estilo, seccion_estilo = _estilos()
    elementos = []

    # --- Portada ---
    elementos.append(Spacer(1, 2 * inch))
    elementos.append(Paragraph("NetAdmin API", titulo_estilo))
    elementos.append(Paragraph("Reporte de Inventario y Administración de Red", subtitulo_estilo))
    elementos.append(Spacer(1, 0.5 * inch))
    elementos.append(Paragraph(
        f"Generado: {ahora.strftime('%d/%m/%Y %H:%M:%S')}",
        subtitulo_estilo,
    ))
    elementos.append(Paragraph(f"Usuario: {usuario}", subtitulo_estilo))
    elementos.append(PageBreak())

    # --- Estadísticas generales ---
    stats = obtener_estadisticas()
    elementos.append(Paragraph("Estadísticas Generales", seccion_estilo))
    datos_stats = [
        ["Métrica", "Valor"],
        ["Total de dispositivos", str(stats["total"])],
        ["Equipos activos", str(stats["activos"])],
        ["Equipos inactivos", str(stats["inactivos"])],
        ["Tipos distintos", str(stats["tipos_distintos"])],
        ["Estado general de la red", stats["estado_red"]],
    ]
    tabla_stats = Table(datos_stats, colWidths=[3 * inch, 2 * inch])
    tabla_stats.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2b6cb0")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.whitesmoke),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f7fafc")]),
    ]))
    elementos.append(tabla_stats)
    elementos.append(Spacer(1, 0.3 * inch))

    # --- Inventario completo ---
    dispositivos = listar_dispositivos()
    elementos.append(Paragraph("Inventario Completo", seccion_estilo))
    if dispositivos:
        datos_inv = [["IP", "Hostname", "MAC", "Tipo", "Sistema", "Estado"]]
        for d in dispositivos:
            datos_inv.append([
                d["ip"], d.get("hostname", ""), d.get("mac", ""),
                d.get("tipo", ""), d.get("sistema", ""), d.get("estado", ""),
            ])
        tabla_inv = Table(datos_inv, colWidths=[1.1 * inch] * 6)
        tabla_inv.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2b6cb0")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.whitesmoke),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 8),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f7fafc")]),
        ]))
        elementos.append(tabla_inv)
    else:
        elementos.append(Paragraph("No hay dispositivos registrados.", base["Normal"]))
    elementos.append(PageBreak())

    # --- Historial de cambios ---
    historial = listar_historial(limite=50)
    elementos.append(Paragraph("Historial de Cambios (últimos 50)", seccion_estilo))
    if historial:
        datos_hist = [["Fecha", "Hora", "Usuario", "IP", "Acción", "Descripción"]]
        for h in historial:
            datos_hist.append([
                h["fecha"], h["hora"], h["usuario"],
                h.get("ip", ""), h["accion"],
                h.get("descripcion", "")[:60],
            ])
        tabla_hist = Table(datos_hist, colWidths=[0.8 * inch, 0.7 * inch, 0.8 * inch, 1 * inch, 1.2 * inch, 2 * inch])
        tabla_hist.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2b6cb0")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.whitesmoke),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 7),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ]))
        elementos.append(tabla_hist)
    else:
        elementos.append(Paragraph("Sin eventos registrados.", base["Normal"]))
    elementos.append(Spacer(1, 0.3 * inch))

    # --- Configuraciones modificadas ---
    elementos.append(Paragraph("Configuraciones con Cambios Detectados", seccion_estilo))
    with obtener_conexion() as conn:
        hostnames = conn.execute(
            "SELECT DISTINCT hostname FROM configuraciones"
        ).fetchall()

    configs_con_cambios = []
    for fila in hostnames:
        comp = comparar_configuraciones(fila["hostname"], usuario=usuario)
        if comp.get("total_cambios", 0) > 0:
            configs_con_cambios.append(comp)

    if configs_con_cambios:
        for comp in configs_con_cambios:
            elementos.append(Paragraph(
                f"<b>{comp['hostname']}</b>: {comp['total_cambios']} cambio(s) "
                f"(+{len(comp['agregadas'])} -{len(comp['eliminadas'])} "
                f"~{len(comp['modificadas'])})",
                base["Normal"],
            ))
    else:
        elementos.append(Paragraph("No se detectaron cambios en configuraciones.", base["Normal"]))

    # --- Resumen final ---
    elementos.append(Spacer(1, 0.5 * inch))
    elementos.append(Paragraph("Resumen Final", seccion_estilo))
    resumen = (
        f"El inventario contiene {stats['total']} dispositivo(s), "
        f"de los cuales {stats['activos']} están activos y {stats['inactivos']} inactivos. "
        f"El estado general de la red es: {stats['estado_red']}. "
        f"Se registraron {len(historial)} evento(s) recientes en el historial."
    )
    elementos.append(Paragraph(resumen, base["Normal"]))

    doc.build(elementos)
    return ruta
