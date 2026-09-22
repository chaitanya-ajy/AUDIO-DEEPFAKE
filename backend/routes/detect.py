import uuid
import logging
from pathlib import Path
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from sqlalchemy.orm import Session
from sqlalchemy.exc import SQLAlchemyError

from database import get_db
from models import Detection
from ml.feature_extraction import extract_features
from ml.classifiers import get_evaluator
from ml.model import ModelUnavailableError
from utils import get_current_user_id, get_current_user_id_optional
from config import Config

logger = logging.getLogger(__name__)

detect_bp = APIRouter(prefix="/api", tags=["detect"])

ALLOWED_EXTENSIONS = Config.ALLOWED_EXTENSIONS
UPLOAD_FOLDER = Path(Config.UPLOAD_FOLDER).resolve()
MAX_AUDIO_DURATION_SECONDS = Config.MAX_AUDIO_DURATION_SECONDS


def _allowed_file(filename: str) -> bool:
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    return ext in ALLOWED_EXTENSIONS


@detect_bp.post("/detect")
async def detect(
    file: UploadFile = File(...),
    user_id: int | None = Depends(get_current_user_id_optional),
    db: Session = Depends(get_db),
):
    if not file.filename:
        raise HTTPException(status_code=400, detail={"error": "No file selected."})

    if not _allowed_file(file.filename):
        allowed = ", ".join(sorted(ALLOWED_EXTENSIONS))
        raise HTTPException(
            status_code=400,
            detail={"error": f"Unsupported file type. Allowed: {allowed}"},
        )

    original_name = file.filename
    suffix = Path(original_name).suffix.lower()
    original_name = f"{Path(original_name).stem[:200]}{suffix}"

    UPLOAD_FOLDER.mkdir(parents=True, exist_ok=True)
    save_path = (UPLOAD_FOLDER / f"{uuid.uuid4().hex}_{original_name}").resolve()

    try:
        content = await file.read()
        with open(save_path, "wb") as f:
            f.write(content)
    except OSError:
        logger.exception("Unable to save upload")
        raise HTTPException(
            status_code=500, detail={"error": "Could not save the uploaded file."}
        )

    try:
        waveform, meta = extract_features(save_path)
        if meta["duration_seconds"] > MAX_AUDIO_DURATION_SECONDS:
            raise ValueError(
                f"Audio duration ({meta['duration_seconds']}s) exceeds the limit of {MAX_AUDIO_DURATION_SECONDS}s."
            )

        evaluator = get_evaluator()
        eval_result = evaluator.predict_all(waveform, sr=meta["sample_rate"])
    except ModelUnavailableError as exc:
        save_path.unlink(missing_ok=True)
        raise HTTPException(status_code=503, detail={"error": str(exc)})
    except Exception as exc:
        logger.exception("Audio analysis failed for %s", save_path)
        save_path.unlink(missing_ok=True)
        raise HTTPException(
            status_code=422, detail={"error": f"Could not analyze this audio file: {str(exc)}"}
        )

    detection = Detection(
        user_id=user_id,
        file_name=original_name,
        upload_path=str(save_path.relative_to(UPLOAD_FOLDER)),
        duration_seconds=meta["duration_seconds"],
        prediction=eval_result["prediction"],
        confidence=eval_result["confidence"],
        prob_real=eval_result["prob_real"],
        prob_fake=eval_result["prob_fake"],
    )
    try:
        db.add(detection)
        db.commit()
        db.refresh(detection)
    except SQLAlchemyError:
        db.rollback()
        save_path.unlink(missing_ok=True)
        logger.exception("Unable to save detection result")
        raise HTTPException(
            status_code=500,
            detail={"error": "Could not save the analysis result to database."},
        )

    response = detection.to_dict()
    response.update(
        {
            "sample_rate": meta["sample_rate"],
            "models": eval_result["models"],
            "consensus_rate": eval_result["consensus_rate"],
            "forensic_artifacts": eval_result["forensic_artifacts"],
            "spoof_types": eval_result["spoof_types"],
            "temporal_chunks": eval_result["temporal_chunks"],
            "authenticity_score": eval_result["authenticity_score"],
        }
    )
    return response


@detect_bp.get("/history")
def history(
    user_id: int = Depends(get_current_user_id), db: Session = Depends(get_db)
):
    detections = (
        db.query(Detection)
        .filter(Detection.user_id == user_id)
        .order_by(Detection.created_at.desc())
        .limit(50)
        .all()
    )
    return [d.to_dict() for d in detections]