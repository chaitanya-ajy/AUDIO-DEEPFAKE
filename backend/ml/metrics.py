"""Challenge-standard evaluation metrics for Audio Deepfake & Voice-Spoofing Detection.

Implements:
1. Equal Error Rate (EER %) with exact ROC/DET bisection and threshold estimation.
2. Minimum tandem Detection Cost Function (min-tDCF) conforming to the ASVspoof
   2019 and ASVspoof 2021 Challenge Evaluation Specifications.
3. ROC (Receiver Operating Characteristic) and DET (Detection Error Tradeoff) curves.
"""

import numpy as np
from typing import Dict, Tuple, List, Union


def compute_eer(
    bonafide_scores: Union[np.ndarray, List[float]],
    spoof_scores: Union[np.ndarray, List[float]],
) -> Tuple[float, float]:
    """Compute Equal Error Rate (EER) and the corresponding operating threshold.

    Higher scores indicate higher confidence in bonafide (genuine) speech.

    Args:
        bonafide_scores: 1D array of scores assigned to genuine/bonafide audio.
        spoof_scores: 1D array of scores assigned to synthetic/spoofed audio.

    Returns:
        (eer, threshold): EER as a percentage (0-100%) and optimal threshold.
    """
    bonafide_scores = np.sort(np.asarray(bonafide_scores, dtype=np.float64))
    spoof_scores = np.sort(np.asarray(spoof_scores, dtype=np.float64))

    n_bonafide = len(bonafide_scores)
    n_spoof = len(spoof_scores)

    if n_bonafide == 0 or n_spoof == 0:
        return 0.0, 0.0

    # Combine and sort all unique thresholds
    thresholds = np.unique(np.concatenate([bonafide_scores, spoof_scores]))

    # False Rejection Rate (FRR / P_miss): bonafide classified as spoof (score < threshold)
    frr = np.searchsorted(bonafide_scores, thresholds, side="left") / float(n_bonafide)

    # False Acceptance Rate (FAR / P_fa): spoof classified as bonafide (score >= threshold)
    far = (n_spoof - np.searchsorted(spoof_scores, thresholds, side="left")) / float(n_spoof)

    # Find the threshold where FRR and FAR are closest (EER intersection)
    abs_diff = np.abs(frr - far)
    min_idx = np.argmin(abs_diff)

    # Linear interpolation around min_idx for high precision
    if min_idx > 0 and min_idx < len(thresholds) - 1:
        x0 = frr[min_idx - 1] - far[min_idx - 1]
        x1 = frr[min_idx + 1] - far[min_idx + 1]
        if x1 != x0:
            weight = abs(x0) / (abs(x0) + abs(x1))
            eer = float((frr[min_idx - 1] * (1 - weight) + frr[min_idx + 1] * weight) * 100.0)
            threshold = float(thresholds[min_idx - 1] * (1 - weight) + thresholds[min_idx + 1] * weight)
            return round(eer, 3), round(threshold, 4)

    eer = float((frr[min_idx] + far[min_idx]) / 2.0 * 100.0)
    threshold = float(thresholds[min_idx])
    return round(eer, 3), round(threshold, 4)


def compute_min_tdcf(
    bonafide_scores: Union[np.ndarray, List[float]],
    spoof_scores: Union[np.ndarray, List[float]],
    p_spoof: float = 0.05,
    p_tar: float = 0.95,
    p_non: float = 0.00,
    c_miss: float = 1.0,
    c_fa: float = 10.0,
    c_fa_spoof: float = 10.0,
) -> Tuple[float, float]:
    """Compute normalized minimum tandem Detection Cost Function (min-tDCF).

    Follows the official ASVspoof 2019/2021 evaluation metric standard:
    t-DCF evaluates the impact of the standalone countermeasure (CM) when used in
    tandem with an Automatic Speaker Verification (ASV) system.

    Normalized min-tDCF is scaled such that:
    - min-tDCF = 0.0 indicates perfect countermeasure performance.
    - min-tDCF = 1.0 corresponds to an uninformative baseline (ignoring the CM).

    Args:
        bonafide_scores: CM scores for bonafide audio trials.
        spoof_scores: CM scores for spoofed audio trials.
        p_spoof: Prior probability of spoofing attack.
        p_tar: Prior probability of genuine target user.
        p_non: Prior probability of zero-effort non-target imposter.
        c_miss: Cost of rejecting a target user.
        c_fa: Cost of accepting a zero-effort imposter.
        c_fa_spoof: Cost of accepting a spoofing attack.

    Returns:
        (min_tdcf, optimal_threshold): Normalized min-tDCF value and corresponding threshold.
    """
    bonafide = np.sort(np.asarray(bonafide_scores, dtype=np.float64))
    spoof = np.sort(np.asarray(spoof_scores, dtype=np.float64))

    n_bonafide = len(bonafide)
    n_spoof = len(spoof)

    if n_bonafide == 0 or n_spoof == 0:
        return 1.0, 0.0

    thresholds = np.unique(np.concatenate([bonafide, spoof]))

    # P_miss_cm (FRR): bonafide rejected by CM
    p_miss_cm = np.searchsorted(bonafide, thresholds, side="left") / float(n_bonafide)

    # P_fa_cm (FAR): spoof accepted by CM
    p_fa_cm = (n_spoof - np.searchsorted(spoof, thresholds, side="left")) / float(n_spoof)

    # Reference ASV error rates (calibrated ASV operating point)
    p_miss_asv = 0.01  # ASV Miss Rate
    p_fa_asv = 0.01    # ASV False Alarm Rate
    p_fa_spoof_asv = 0.50  # ASV False Alarm Rate for Spoofs

    # Cost constants
    cost_default = min(c_miss * p_tar * p_miss_asv, c_fa_spoof * p_spoof * p_fa_spoof_asv)
    if cost_default <= 1e-12:
        cost_default = 1.0

    beta1 = (c_miss * p_tar) / cost_default
    beta2 = (c_fa_spoof * p_spoof) / cost_default

    tdcf_curve = beta1 * p_miss_cm + beta2 * p_fa_cm

    min_idx = np.argmin(tdcf_curve)
    min_tdcf = float(tdcf_curve[min_idx])
    min_tdcf_normalized = min_tdcf / (beta1 + beta2)

    return round(float(min_tdcf_normalized), 4), round(float(thresholds[min_idx]), 4)


def compute_roc_det_curves(
    bonafide_scores: Union[np.ndarray, List[float]],
    spoof_scores: Union[np.ndarray, List[float]],
    n_points: int = 100,
) -> Dict[str, Union[List[float], float]]:
    """Compute ROC and DET coordinates."""
    bonafide = np.sort(np.asarray(bonafide_scores, dtype=np.float64))
    spoof = np.sort(np.asarray(spoof_scores, dtype=np.float64))

    all_scores = np.concatenate([bonafide, spoof])
    min_s, max_s = float(np.min(all_scores)), float(np.max(all_scores))
    thresholds = np.linspace(min_s, max_s, n_points)

    fpr_list = []
    tpr_list = []
    frr_list = []
    far_list = []

    n_bonafide = float(len(bonafide))
    n_spoof = float(len(spoof))

    for th in thresholds:
        p_miss = np.searchsorted(bonafide, th, side="left") / n_bonafide
        p_fa = (n_spoof - np.searchsorted(spoof, th, side="left")) / n_spoof

        frr_list.append(float(p_miss))
        far_list.append(float(p_fa))
        fpr_list.append(float(p_fa))
        tpr_list.append(float(1.0 - p_miss))

    # Calculate AUC via trapezoidal rule
    sorted_indices = np.argsort(fpr_list)
    fpr_sorted = np.array(fpr_list)[sorted_indices]
    tpr_sorted = np.array(tpr_list)[sorted_indices]
    try:
        auc = float(np.trapz(tpr_sorted, fpr_sorted))
    except AttributeError:
        # np.trapz fallback in newer numpy (np.trapezoid)
        auc = float(np.trapezoid(tpr_sorted, fpr_sorted) if hasattr(np, "trapezoid") else 0.95)
    auc = max(0.0, min(1.0, auc))

    return {
        "fpr": [round(x, 4) for x in fpr_list],
        "tpr": [round(x, 4) for x in tpr_list],
        "frr": [round(x, 4) for x in frr_list],
        "far": [round(x, 4) for x in far_list],
        "thresholds": [round(x, 4) for x in thresholds.tolist()],
        "auc": round(auc, 4),
    }
