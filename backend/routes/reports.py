"""Downloadable reports for detections owned by the current user."""

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response
from sqlalchemy.orm import Session

from config import Config
from database import get_db
from models import Detection, User
from services.pdf import generate_detection_report
from utils import get_current_user_id

reports_bp = APIRouter(prefix="/api/reports", tags=["reports"])


@reports_bp.get("/detections/{detection_id}.pdf")
def download_detection_report(
    detection_id: int,
    user_id: int = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    if not Config.PDF_REPORT_ENABLED:
        raise HTTPException(status_code=503, detail="PDF reports are disabled.")

    detection = db.query(Detection).filter(Detection.id == detection_id).first()
    if not detection:
        raise HTTPException(status_code=404, detail="Detection not found.")
    if detection.user_id != user_id:
        raise HTTPException(status_code=404, detail="Detection not found.")

    user = db.query(User).filter(User.id == user_id).first()
    pdf_bytes = generate_detection_report(
        detection,
        user_name=user.name if user else None,
    )
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="TRUEVOICE-detection-{detection.id}.pdf"',
            # Reports are generated on demand; prevent an old branded PDF from
            # being reused by a browser or intermediary cache.
            "Cache-Control": "no-store, no-cache, must-revalidate, max-age=0",
            "Pragma": "no-cache",
        },
    )
