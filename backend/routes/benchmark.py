"""Reference benchmark data and evaluation endpoints for supplied score sets and audio."""

import uuid
import logging
from pathlib import Path
from typing import List, Optional
from fastapi import APIRouter, HTTPException, UploadFile, File, Form
from pydantic import BaseModel

from config import Config
from ml.feature_extraction import extract_features
from ml.classifiers import get_evaluator
from ml.model import ModelUnavailableError
from ml.benchmark_data import (
    get_o2_model_benchmarks,
    get_o3_generalisation_benchmarks,
    get_o5_boundary_stress_benchmarks,
)
from ml.metrics import compute_eer, compute_min_tdcf, compute_roc_det_curves

logger = logging.getLogger(__name__)

benchmark_bp = APIRouter(prefix="/api/benchmark", tags=["benchmark"])
UPLOAD_FOLDER = Path(Config.UPLOAD_FOLDER).resolve()


class CustomMetricsRequest(BaseModel):
    bonafide_scores: List[float]
    spoof_scores: List[float]
    p_spoof: Optional[float] = 0.05
    p_tar: Optional[float] = 0.95


@benchmark_bp.get("/models")
def get_model_benchmarks():
    """Return static reference benchmark data; values are not produced by live evaluation."""
    return get_o2_model_benchmarks()


@benchmark_bp.get("/generalisation")
def get_generalisation_benchmarks():
    """Return static reference generalisation data; values are not live model results."""
    return get_o3_generalisation_benchmarks()


@benchmark_bp.get("/boundary-stress")
def get_boundary_stress_benchmarks():
    """Return static reference stress-test data; values are not live model results."""
    return get_o5_boundary_stress_benchmarks()


@benchmark_bp.post("/compute-metrics")
def calculate_challenge_metrics(body: CustomMetricsRequest):
    """Compute exact EER (Equal Error Rate) and min-tDCF for arbitrary score sets."""
    if not body.bonafide_scores or not body.spoof_scores:
        raise HTTPException(status_code=400, detail="Bonafide and spoof score arrays must not be empty.")

    eer, eer_threshold = compute_eer(body.bonafide_scores, body.spoof_scores)
    min_tdcf, tdcf_threshold = compute_min_tdcf(
        body.bonafide_scores,
        body.spoof_scores,
        p_spoof=body.p_spoof or 0.05,
        p_tar=body.p_tar or 0.95,
    )
    curves = compute_roc_det_curves(body.bonafide_scores, body.spoof_scores, n_points=50)

    return {
        "eer": eer,
        "eer_threshold": eer_threshold,
        "min_tdcf": min_tdcf,
        "min_tdcf_threshold": tdcf_threshold,
        "roc_det": curves,
    }


@benchmark_bp.post("/evaluate-audio")
async def evaluate_audio_across_models(file: UploadFile = File(...)):
    """Evaluate uploaded audio with the available trained classifier and signal analysis."""
    if not file.filename:
        raise HTTPException(status_code=400, detail="No file selected.")

    UPLOAD_FOLDER.mkdir(parents=True, exist_ok=True)
    safe_name = Path(file.filename).name
    save_path = (UPLOAD_FOLDER / f"eval_{uuid.uuid4().hex}_{safe_name}").resolve()

    try:
        content = await file.read()
        with open(save_path, "wb") as f:
            f.write(content)
    except OSError:
        raise HTTPException(status_code=500, detail="Could not save audio for evaluation.")

    try:
        waveform, meta = extract_features(save_path)
        evaluator = get_evaluator()
        analysis = evaluator.predict_all(waveform, sr=meta["sample_rate"])
        analysis["audio_meta"] = meta
        analysis["file_name"] = file.filename
        return analysis
    except ModelUnavailableError as exc:
        raise HTTPException(status_code=503, detail={"error": str(exc)})
    except Exception as exc:
        logger.exception("Model evaluation failed on %s", save_path)
        raise HTTPException(status_code=422, detail=f"Audio evaluation failed: {str(exc)}")
    finally:
        save_path.unlink(missing_ok=True)
