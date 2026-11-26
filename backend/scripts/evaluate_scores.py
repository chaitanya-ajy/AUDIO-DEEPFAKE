"""Reproducibly calculate metrics from a labeled score CSV.

Expected CSV columns: ``label,score``. Higher scores mean more confidence in
bonafide speech. This script evaluates supplied scores; it does not run a model
or provide a dataset.
"""

import argparse
import csv
import hashlib
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ml.metrics import compute_eer, compute_min_tdcf, compute_roc_det_curves


BONAFIDE_LABELS = {"bonafide", "bona_fide", "real", "genuine"}
SPOOF_LABELS = {"spoof", "fake", "synthetic"}


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scores", type=Path, help="CSV file with label and score columns")
    parser.add_argument("--dataset", required=True, help="Dataset name")
    parser.add_argument("--version", required=True, help="Dataset/version identifier")
    parser.add_argument("--split", required=True, help="Evaluation split name")
    parser.add_argument("--model", required=True, help="Model/checkpoint identifier")
    parser.add_argument("--output", type=Path, help="Output JSON path; stdout if omitted")
    parser.add_argument("--p-spoof", type=float, default=0.05)
    parser.add_argument("--p-tar", type=float, default=0.95)
    return parser.parse_args()


def load_scores(path: Path):
    bonafide_scores = []
    spoof_scores = []
    with path.open("r", newline="", encoding="utf-8") as source:
        reader = csv.DictReader(source)
        if not reader.fieldnames or not {"label", "score"}.issubset(reader.fieldnames):
            raise ValueError("CSV must contain 'label' and 'score' columns.")
        for row_number, row in enumerate(reader, start=2):
            label = (row.get("label") or "").strip().lower()
            try:
                score = float(row["score"])
            except (KeyError, TypeError, ValueError) as exc:
                raise ValueError(f"Invalid score on CSV row {row_number}.") from exc
            if not math.isfinite(score):
                raise ValueError(f"Score on CSV row {row_number} must be finite.")
            if label in BONAFIDE_LABELS:
                bonafide_scores.append(score)
            elif label in SPOOF_LABELS:
                spoof_scores.append(score)
            else:
                raise ValueError(
                    f"Unknown label '{label}' on row {row_number}; use bonafide or spoof."
                )

    if not bonafide_scores or not spoof_scores:
        raise ValueError("CSV must contain at least one bonafide and one spoof score.")
    return bonafide_scores, spoof_scores


def evaluate(args):
    bonafide, spoof = load_scores(args.scores)
    eer, eer_threshold = compute_eer(bonafide, spoof)
    min_tdcf, min_tdcf_threshold = compute_min_tdcf(
        bonafide,
        spoof,
        p_spoof=args.p_spoof,
        p_tar=args.p_tar,
    )
    all_rows = [(score, True) for score in bonafide] + [(score, False) for score in spoof]
    confusion = {
        "bonafide_correct": sum(score >= eer_threshold for score, is_bonafide in all_rows if is_bonafide),
        "bonafide_rejected_as_spoof": sum(score < eer_threshold for score, is_bonafide in all_rows if is_bonafide),
        "spoof_accepted_as_bonafide": sum(score >= eer_threshold for score, is_bonafide in all_rows if not is_bonafide),
        "spoof_correct": sum(score < eer_threshold for score, is_bonafide in all_rows if not is_bonafide),
    }
    output = {
        "provenance": {
            "dataset": args.dataset,
            "version": args.version,
            "split": args.split,
            "model": args.model,
            "score_file_sha256": hashlib.sha256(args.scores.read_bytes()).hexdigest(),
            "score_direction": "higher means more bonafide confidence",
        },
        "sample_counts": {"bonafide": len(bonafide), "spoof": len(spoof)},
        "metrics": {
            "eer_percent": eer,
            "eer_threshold": eer_threshold,
            "min_tdcf": min_tdcf,
            "min_tdcf_threshold": min_tdcf_threshold,
            "min_tdcf_priors": {"p_spoof": args.p_spoof, "p_tar": args.p_tar},
        },
        "confusion_at_eer_threshold": confusion,
        "roc_det_curves": compute_roc_det_curves(bonafide, spoof, n_points=201),
        "metric_implementation": "backend/ml/metrics.py",
    }
    return output


def main():
    args = parse_args()
    result = evaluate(args)
    serialized = json.dumps(result, indent=2, sort_keys=True)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(serialized + "\n", encoding="utf-8")
    else:
        print(serialized)


if __name__ == "__main__":
    main()
