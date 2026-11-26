"""Audio inference and signal measurements for the detection API."""

from typing import Any, Dict

from ml.features import analyze_forensic_artifacts
from ml.model import predict as wav2vec_predict


class AudioEvaluator:
    """Run the available trained classifier and independent signal analysis."""

    def predict_all(self, waveform, sr: int = 16000) -> Dict[str, Any]:
        # This is the only trained classifier currently integrated. It raises
        # ModelUnavailableError when the checkpoint is not installed.
        prediction = wav2vec_predict(waveform)
        artifacts = analyze_forensic_artifacts(waveform, sr=sr)

        model_result = {
            "name": "Wav2Vec2-Large Anti-Deepfake",
            "prediction": prediction["prediction"],
            "confidence": prediction["confidence"],
            "prob_real": prediction["prob_real"],
            "prob_fake": prediction["prob_fake"],
        }

        return {
            **prediction,
            "authenticity_score": prediction["prob_real"],
            "prediction_mode": "wav2vec2",
            "models": {"wav2vec2": model_result},
            "forensic_artifacts": artifacts,
        }


_evaluator_instance = None


def get_evaluator() -> AudioEvaluator:
    global _evaluator_instance
    if _evaluator_instance is None:
        _evaluator_instance = AudioEvaluator()
    return _evaluator_instance
