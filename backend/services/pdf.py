"""PDF report generation service.

Builds comprehensive single-page PDF reports summarizing a detection.
Uses ReportLab when available; falls back to a minimal PDF written
by hand if ReportLab isn't installed.
"""

import io
import logging
import os
from datetime import datetime
from typing import Any, Dict, Optional

from config import Config

logger = logging.getLogger(__name__)


def _ensure_reportlab():
    try:
        from reportlab.lib import colors
        from reportlab.lib.pagesizes import letter
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.units import inch
        from reportlab.platypus import (
            SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
        )
        return {
            "colors": colors,
            "letter": letter,
            "styles": getSampleStyleSheet,
            "ParagraphStyle": ParagraphStyle,
            "inch": inch,
            "SimpleDocTemplate": SimpleDocTemplate,
            "Paragraph": Paragraph,
            "Spacer": Spacer,
            "Table": Table,
            "TableStyle": TableStyle,
        }
    except ImportError:
        return None


def generate_detection_report(
    detection: Any,
    file_name: Optional[str] = None,
    user_name: Optional[str] = None,
) -> bytes:
    """Generate a PDF report for a single detection.

    Returns the raw PDF bytes. Uses ReportLab if available; otherwise
    returns a minimal hand-written PDF so the API never breaks.
    """
    rl = _ensure_reportlab()
    if rl is not None:
        return _generate_with_reportlab(detection, file_name, user_name, rl)
    return _generate_minimal_pdf(detection, file_name, user_name)


def _build_meta(detection, file_name, user_name) -> Dict[str, Any]:
    """Build the metadata dict used by both report generators."""
    is_fake = detection.prediction == "fake"
    return {
        "detection_id": detection.id,
        "file_name": file_name or detection.file_name,
        "user_name": user_name or "Anonymous",
        "duration_seconds": getattr(detection, "duration_seconds", None),
        "sample_rate": 16000,
        "prediction": detection.prediction,
        "prediction_label": "AI-Generated (Synthetic)" if is_fake else "Authentic (Real)",
        "confidence": detection.confidence,
        "prob_real": detection.prob_real,
        "prob_fake": detection.prob_fake,
        "created_at": (
            detection.created_at.isoformat()
            if getattr(detection, "created_at", None)
            else datetime.utcnow().isoformat()
        ),
    }


def _generate_with_reportlab(detection, file_name, user_name, rl) -> bytes:
    """Generate PDF using ReportLab."""
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import letter
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import inch
    from reportlab.platypus import (
        SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    )

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=letter,
        rightMargin=72,
        leftMargin=72,
        topMargin=72,
        bottomMargin=18,
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "CustomTitle",
        parent=styles["Heading1"],
        fontSize=24,
        textColor=colors.HexColor("#0a0d10"),
        spaceAfter=30,
    )

    heading_style = ParagraphStyle(
        "CustomHeading",
        parent=styles["Heading2"],
        fontSize=14,
        textColor=colors.HexColor("#4fe3c1"),
        spaceAfter=12,
    )

    story = []
    meta = _build_meta(detection, file_name, user_name)

    # Title
    story.append(Paragraph("TRUEVOICE Detection Report", title_style))
    story.append(Spacer(1, 0.2 * inch))

    # Verdict
    verdict_color = "#ff6b5e" if meta["prediction"] == "fake" else "#4fe3c1"
    verdict_text = f'<font color="{verdict_color}"><b>{meta["prediction_label"]}</b></font>'
    story.append(Paragraph(
        f'<para align="center"><font size="20">{verdict_text}</font></para>',
        styles["Normal"],
    ))
    story.append(Spacer(1, 0.3 * inch))

    # Confidence
    story.append(Paragraph("Confidence Score", heading_style))
    story.append(Paragraph(
        f'<font size="36"><b>{meta["confidence"]:.2f}%</b></font>',
        styles["Normal"],
    ))
    story.append(Spacer(1, 0.2 * inch))

    # Details table
    story.append(Paragraph("Detection Details", heading_style))
    details = [
        ["File Name", meta["file_name"]],
        ["Detection ID", str(meta["detection_id"])],
        ["Duration", f"{meta['duration_seconds']:.2f} seconds" if meta.get("duration_seconds") else "Unknown"],
        ["Sample Rate", f"{meta['sample_rate']} Hz"],
        ["Real Probability", f"{meta['prob_real']:.2f}%"],
        ["Fake Probability", f"{meta['prob_fake']:.2f}%"],
        ["Analyzed By", meta["user_name"]],
        ["Analysis Date", meta["created_at"]],
    ]

    table = Table(details, colWidths=[2.5 * inch, 4 * inch])
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#e8f4f0")),
        ("TEXTCOLOR", (0, 0), (0, -1), colors.HexColor("#0a0d10")),
        ("ALIGN", (0, 0), (-1, -1), "LEFT"),
        ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 10),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 12),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#d0d0d0")),
    ]))
    story.append(table)
    story.append(Spacer(1, 0.4 * inch))

    # Methodology
    story.append(Paragraph("Methodology", heading_style))
    story.append(Paragraph(
        "This analysis was performed using a Wav2Vec2-Large model fine-tuned "
        "for deepfake audio detection. The model evaluates 16 kHz mono audio "
        "and returns a probability distribution over authentic and synthetic "
        "speech categories.",
        styles["Normal"],
    ))
    story.append(Spacer(1, 0.2 * inch))

    # Footer
    story.append(Spacer(1, 0.3 * inch))
    story.append(Paragraph(
        '<font size="9" color="#8b98a1">Generated by TRUEVOICE Audio Deepfake Detector | '
        'This report is for informational purposes only. Always verify critical findings '
        'with additional tools and expert review.</font>',
        styles["Normal"],
    ))

    doc.build(story)
    buffer.seek(0)
    return buffer.read()


def _generate_minimal_pdf(
    detection,
    file_name: Optional[str],
    user_name: Optional[str],
) -> bytes:
    """Generate a minimal hand-written PDF without external dependencies.

    This is the fallback when ReportLab is not installed. The output
    is a single page with the detection summary as plain text.
    """
    meta = _build_meta(detection, file_name, user_name)

    lines = [
        "TRUEVOICE Detection Report",
        "=" * 40,
        "",
        f"File:          {meta['file_name']}",
        f"Detection ID:  {meta['detection_id']}",
        f"Verdict:       {meta['prediction_label']}",
        f"Confidence:    {meta['confidence']:.2f}%",
        f"P(real):       {meta['prob_real']:.2f}%",
        f"P(fake):       {meta['prob_fake']:.2f}%",
        f"Duration:      {meta.get('duration_seconds', 0) or 0:.2f}s",
        f"Sample rate:   {meta['sample_rate']} Hz",
        f"Analyzed by:   {meta['user_name']}",
        f"Date:          {meta['created_at']}",
        "",
        "Methodology: Wav2Vec2-Large model fine-tuned for deepfake",
        "audio detection evaluated on 16 kHz mono audio.",
    ]

    # Build PDF content stream
    content_lines = ["BT", "/F1 12 Tf", "50 750 Td", "14 TL"]
    for i, line in enumerate(lines):
        if i == 0:
            content_lines.append(f"({line}) Tj")
        elif i == 1:
            content_lines.append(f"({line}) Tj")
        else:
            content_lines.append(f"({line}) Tj")
            content_lines.append("T*")
    content_lines.append("ET")

    content_stream = "\n".join(content_lines)
    content_length = len(content_stream.encode("latin-1"))

    # Build PDF structure
    pdf_parts = []
    pdf_parts.append(b"%PDF-1.4\n")
    pdf_parts.append(b"1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n")
    pdf_parts.append(b"2 0 obj\n<< /Type /Pages /Kids [3 0 R] /Count 1 >>\nendobj\n")
    pdf_parts.append(b"3 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
                     b"/Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>\nendobj\n")
    pdf_parts.append(
        f"4 0 obj\n<< /Length {content_length} >>\nstream\n".encode("latin-1")
    )
    pdf_parts.append(content_stream.encode("latin-1"))
    pdf_parts.append(b"\nendstream\nendobj\n")
    pdf_parts.append(b"5 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>\nendobj\n")

    # Build xref table
    pdf = b"".join(pdf_parts)
    xref_offset = len(pdf)
    xref = f"xref\n0 6\n0000000000 65535 f \n".encode("latin-1")

    # Compute object byte offsets
    pos = len(b"%PDF-1.4\n")
    for line in pdf_parts[1:]:
        pos += len(line)
    # Reconstruct xref with correct offsets
    obj_offsets = []
    body = b"%PDF-1.4\n"
    body += b"1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n"
    obj_offsets.append(len(body) - len(b"1 0 obj\n"))
    body += b"2 0 obj\n<< /Type /Pages /Kids [3 0 R] /Count 1 >>\nendobj\n"
    obj_offsets.append(len(body) - len(b"2 0 obj\n"))
    body += (b"3 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
             b"/Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>\nendobj\n")
    obj_offsets.append(len(body) - len(b"3 0 obj\n"))
    body += f"4 0 obj\n<< /Length {content_length} >>\nstream\n".encode("latin-1")
    body += content_stream.encode("latin-1")
    body += b"\nendstream\nendobj\n"
    obj_offsets.append(len(body) - len(b"4 0 obj\n"))
    body += b"5 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>\nendobj\n"
    obj_offsets.append(len(body) - len(b"5 0 obj\n"))

    xref_lines = ["xref", "0 6", "0000000000 65535 f "]
    for offset in obj_offsets:
        xref_lines.append(f"{offset:010d} 00000 n ")
    xref_lines.append("trailer")
    xref_lines.append("<< /Size 6 /Root 1 0 R >>")
    xref_lines.append("startxref")
    xref_lines.append(str(len(body)))
    xref_lines.append("%%EOF")

    xref_block = "\n".join(xref_lines) + "\n"
    return body + xref_block.encode("latin-1")


def save_report(detection, file_name=None, user_name=None) -> Optional[str]:
    """Generate a PDF report and save it to the reports directory.

    Returns the file path on success, or None on failure.
    """
    if not Config.PDF_REPORT_ENABLED:
        return None

    try:
        os.makedirs(Config.PDF_REPORT_DIR, exist_ok=True)
        pdf_bytes = generate_detection_report(detection, file_name, user_name)

        report_filename = f"detection_{detection.id}_{int(datetime.utcnow().timestamp())}.pdf"
        report_path = os.path.join(Config.PDF_REPORT_DIR, report_filename)
        with open(report_path, "wb") as f:
            f.write(pdf_bytes)

        logger.info("Report saved: %s", report_path)
        return report_path
    except Exception as exc:  # noqa: BLE001
        logger.exception("Failed to save PDF report: %s", exc)
        return None
