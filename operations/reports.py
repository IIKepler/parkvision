from io import BytesIO
from xml.sax.saxutils import escape

from django.utils import timezone
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import LongTable, Paragraph, SimpleDocTemplate, Spacer, TableStyle


def timecode(milliseconds):
    seconds = milliseconds // 1000
    return f"{seconds // 3600:02}:{seconds // 60 % 60:02}:{seconds % 60:02}.{milliseconds % 1000:03}"


def build_report(installation, analysis, evaluations, alerts, visits=()):
    output = BytesIO()
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(name="SmallReport", fontSize=8, leading=11, spaceAfter=5))
    body = styles["SmallReport"]

    def paragraph(value, style=body):
        return Paragraph(escape(str(value)), style)

    def table(rows, widths):
        result = LongTable(
            [[paragraph(value) for value in row] for row in rows], colWidths=widths, repeatRows=1
        )
        result.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e2f2ee")),
                    ("LINEBELOW", (0, 0), (-1, 0), 0.6, colors.HexColor("#087d68")),
                    ("LINEBELOW", (0, 1), (-1, -1), 0.3, colors.HexColor("#dddddd")),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("TOPPADDING", (0, 0), (-1, -1), 7),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
                ]
            )
        )
        return result

    generated = timezone.localtime().strftime("%d-%m-%Y %H:%M:%S %Z")
    story = [
        paragraph("ParkVision IA", styles["Title"]),
        paragraph("Informe de pruebas sobre MP4", styles["Heading2"]),
        paragraph(installation.name),
        paragraph(f"Emitido: {generated}"),
        paragraph(
            "Sin sitio piloto. Estos resultados corresponden a un video grabado o simulado; no son observaciones en vivo ni una validación de precisión."
        ),
        Spacer(1, 4 * mm),
        paragraph("Origen y análisis", styles["Heading2"]),
        paragraph(
            f"Video: {analysis.source.name} | Análisis #{analysis.pk} | Estado: {analysis.get_status_display()}"
        ),
        paragraph(
            f"Duración: {timecode(analysis.duration_ms)} | Muestras: {analysis.samples} | Muestreo: {analysis.sample_fps}/s"
        ),
        paragraph(
            f"Modelo: {analysis.model_name} | Motor: {analysis.engine_version} | Confianza: {analysis.confidence} | Entrada: {analysis.image_size}"
        ),
        paragraph(f"SHA-256: {analysis.model_sha256 or 'No registrado'}"),
        paragraph("Zonas evaluadas", styles["Heading2"]),
    ]
    rows = [["Zona / revisión", "Estado", "Muestras con presencia", "Mayor intervalo"]]
    for item in evaluations:
        rows.append(
            [
                f"{item.zone_name} / r{item.revision}\n"
                + (f"Polígono ({len(item.vertices)} puntos)" if item.vertices is not None else "Rectángulo"),
                item.get_status_display(),
                f"{item.positive_samples} / {item.samples}",
                timecode(item.longest_ms),
            ]
        )
    story.append(
        table(rows, [53 * mm, 32 * mm, 45 * mm, 40 * mm])
        if evaluations
        else paragraph("Sin evaluaciones de zonas para este análisis.")
    )
    story.extend([Spacer(1, 4 * mm), paragraph("Alertas de presencia prolongada", styles["Heading2"])])
    if not alerts:
        story.append(
            paragraph("No hay alertas registradas. Esto no acredita ausencia de vehículos ni disponibilidad.")
        )
    for alert in alerts:
        item = alert.evaluation
        story.extend(
            [
                paragraph(f"Alerta #{alert.pk} - {item.zone_name} (r{item.revision})", styles["Heading3"]),
                paragraph(alert.reason),
                paragraph(
                    f"Registrada: {timezone.localtime(alert.created_at).strftime('%d-%m-%Y %H:%M:%S %Z')}"
                ),
                paragraph(
                    f"Tiempo del video: {timecode(alert.start_ms)} a {timecode(alert.end_ms)} | Duración observada: {alert.duration_seconds} s | Umbral: {item.threshold_seconds} s"
                ),
                paragraph(
                    f"Revisión: {alert.get_state_display()} | Responsable: {alert.reviewed_by.username if alert.reviewed_by else 'Sin revisar'}"
                ),
                paragraph(f"Nota: {alert.note or 'Sin nota'}"),
            ]
        )
    if visits:
        story.extend([Spacer(1, 4 * mm), paragraph("Visitas registradas por el guardia", styles["Heading2"])])
        for visit in visits:
            story.extend(
                [
                    paragraph(
                        f"Visita #{visit.pk} · Sesión #{visit.session_id} · {visit.entry.evaluation.zone_name}",
                        styles["Heading3"],
                    ),
                    paragraph(
                        f"Seguimiento local #{visit.entry.track_id} · Ingreso confirmado MP4: {timecode(visit.entry.timestamp_ms)} · Límite: {timecode(visit.due_ms)}"
                    ),
                    paragraph(
                        f"Registrada por: {visit.registered_by.username} · {timezone.localtime(visit.created_at).strftime('%d-%m-%Y %H:%M:%S %Z')}"
                    ),
                    paragraph(
                        f"Salida MP4: {visit.closed_timecode} · Responsable: {visit.closed_by.username if visit.closed_by else 'Sin salida registrada'}"
                    ),
                ]
            )
            alert = getattr(visit, "expiry_alert", None)
            if alert:
                story.append(
                    paragraph(
                        f"Aviso de vencimiento observado en {timecode(alert.observed_ms)} MP4 · {'Revisado' if alert.acknowledged_at else 'Pendiente'}. {alert.reason}"
                    )
                )
        story.append(
            paragraph(
                "Visita y salida confirmadas manualmente. Los IDs de seguimiento son locales al análisis, no identifican personas o vehículos entre cámaras. Un plazo excedido no demuestra presencia actual ni infracción."
            )
        )
    story.extend(
        [
            Spacer(1, 4 * mm),
            paragraph("Criterio y límites", styles["Heading2"]),
            paragraph(
                "Presencia: centro de una caja de la clase configurada dentro del contorno de la zona (rectángulo o polígono, incluido su borde), según la revisión evaluada. Una muestra vacía o una interrupción de muestreo corta el intervalo. No se identifica a la misma persona o vehículo entre fotogramas. Una alerta puede combinar objetos sucesivos y requiere revisión humana."
            ),
            paragraph(
                "Los tiempos son posiciones dentro del MP4, no horas reales del recinto. No se calcula ocupación certificada, espacios libres ni reservas. La falta de detección nunca equivale a libre. Las revisiones de zonas quedan conservadas; un cambio de configuración requiere una nueva evaluación."
            ),
        ]
    )

    def footer(canvas, document):
        canvas.saveState()
        canvas.setFont("Helvetica", 8)
        canvas.setFillColor(colors.HexColor("#526879"))
        canvas.drawString(
            20 * mm, 12 * mm, "ParkVision IA | Pruebas locales - sin validación en sitio piloto"
        )
        canvas.drawRightString(190 * mm, 12 * mm, f"Página {document.page}")
        canvas.restoreState()

    SimpleDocTemplate(
        output,
        pagesize=A4,
        rightMargin=20 * mm,
        leftMargin=20 * mm,
        topMargin=18 * mm,
        bottomMargin=22 * mm,
        title="ParkVision IA - Informe MP4",
    ).build(
        story,
        onFirstPage=footer,
        onLaterPages=footer,
    )
    return output.getvalue()
