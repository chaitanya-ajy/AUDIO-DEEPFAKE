"""Wav2Vec2-Large-Anti-Deepfake inference.

To enable real deepfake detection, install PyTorch and download the model:

    pip install torch safetensors
    huggingface-cli download nii-yamagishilab/wav2vec-large-anti-deepfake \
        --local-dir ml/wav2vec_anti_deepfake

Detection fails with ``ModelUnavailableError`` until the trained weights are
installed. It never substitutes a random prediction for model inference.
"""

import logging
from pathlib import Path

import numpy as np

logger = logging.getLogger(__name__)

LOCAL_DIR = Path(__file__).with_name("wav2vec_anti_deepfake")
WEIGHTS_PATH = LOCAL_DIR / "model.safetensors"


class ModelUnavailableError(RuntimeError):
    """Raised when the wav2vec model cannot be served."""


def _load_model():
    """Load the real wav2vec model. Raises ModelUnavailableError if weights are missing."""
    if not WEIGHTS_PATH.exists():
        raise ModelUnavailableError(
            f"Wav2Vec2 weights missing at {WEIGHTS_PATH}. "
            "Run: huggingface-cli download nii-yamagishilab/wav2vec-large-anti-deepfake "
            f"--local-dir {LOCAL_DIR}"
        )
    # Lazy torch import so the module can be imported on machines without torch.
    torch, nn, F, load_file = _lazy_torch()
    raw = load_file(str(WEIGHTS_PATH))
    weights = {
        k.removeprefix("m_ssl.model."): v
        for k, v in raw.items()
        if k.startswith("m_ssl.model.")
    }
    weights["proj_fc.weight"] = raw["proj_fc.weight"]
    weights["proj_fc.bias"] = raw["proj_fc.bias"]
    model = _AntiDeepfake(weights, torch, nn, F)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model.to(device).eval()
    logger.info(
        "Wav2Vec2-anti-deepfake loaded from %s onto %s", WEIGHTS_PATH, device
    )
    return model, device, torch, F


# ---------------------------------------------------------------------------
# Real model classes (loaded only when torch + weights are available)
# ---------------------------------------------------------------------------

def _lazy_torch():
    """Import torch lazily so the module can be imported without it."""
    try:
        import torch
        import torch.nn as nn
        import torch.nn.functional as F
        from safetensors.torch import load_file
        return torch, nn, F, load_file
    except ImportError as exc:
        raise ModelUnavailableError(
            "PyTorch is not installed. Install with: pip install torch safetensors"
        ) from exc


class _FeatureExtractor:
    """7 x [Conv1d -> GELU]."""

    def __init__(self, weights, torch, nn, F):
        super().__init__()
        self.torch = torch
        self.nn = nn
        self.F = F
        kernel_sizes = (10, 3, 3, 3, 3, 2, 2)
        strides = (5, 2, 2, 2, 2, 2, 2)
        self.convs = nn.ModuleList()
        self.layer_norms = nn.ModuleList()
        for i in range(7):
            conv = nn.Conv1d(
                in_channels=512 if i > 0 else 1,
                out_channels=512,
                kernel_size=kernel_sizes[i],
                stride=strides[i],
                bias=True,
            )
            with torch.no_grad():
                conv.weight.copy_(weights[f"feature_extractor.conv_layers.{i}.0.weight"])
                conv.bias.copy_(weights[f"feature_extractor.conv_layers.{i}.0.bias"])
            self.convs.append(conv)
            layer_norm = nn.LayerNorm(512, eps=1e-5)
            with torch.no_grad():
                layer_norm.weight.copy_(weights[f"feature_extractor.conv_layers.{i}.2.1.weight"])
                layer_norm.bias.copy_(weights[f"feature_extractor.conv_layers.{i}.2.1.bias"])
            self.layer_norms.append(layer_norm)

    def __call__(self, x):
        for conv, layer_norm in zip(self.convs, self.layer_norms):
            x = conv(x).transpose(1, 2)
            x = layer_norm(x).transpose(1, 2)
            x = self.F.gelu(x)
        return x


class _FeatureProjection:
    """LayerNorm(512) -> Linear(512, 1024)."""

    def __init__(self, weights, torch, nn, F):
        super().__init__()
        self.layer_norm = nn.LayerNorm(512, eps=1e-5)
        self.projection = nn.Linear(512, 1024, bias=True)
        with torch.no_grad():
            self.layer_norm.weight.copy_(weights["layer_norm.weight"])
            self.layer_norm.bias.copy_(weights["layer_norm.bias"])
            self.projection.weight.copy_(weights["post_extract_proj.weight"])
            self.projection.bias.copy_(weights["post_extract_proj.bias"])

    def __call__(self, x):
        x = x.transpose(1, 2)
        x = self.layer_norm(x)
        x = self.projection(x)
        return x


class _PositionalConvEmbedding:
    """Grouped Conv1d(1024, 1024, k=128, groups=16)."""

    def __init__(self, weights, torch, nn, F):
        super().__init__()
        self.conv = nn.Conv1d(1024, 1024, kernel_size=128, stride=1, padding=64, groups=16, bias=True)
        with torch.no_grad():
            g = weights["encoder.pos_conv.0.weight_g"]
            v = weights["encoder.pos_conv.0.weight_v"]
            # Fairseq applies weight_norm with dim=2, so normalize v over the
            # output/input-channel dimensions separately for every kernel slot.
            norm = torch.linalg.vector_norm(v, dim=(0, 1), keepdim=True).clamp_min(1e-12)
            composed = (v * (g / norm)).contiguous()
            self.conv.weight.copy_(composed)
            self.conv.bias.copy_(weights["encoder.pos_conv.0.bias"])
        self.F = F

    def __call__(self, x):
        return self.F.gelu(self.conv(x))


class _EncoderLayer:
    """One wav2vec2-large pre-LN transformer block."""

    def __init__(self, weights, layer, torch, nn, F):
        super().__init__()
        self.F = F
        self.q_proj = nn.Linear(1024, 1024, bias=True)
        self.k_proj = nn.Linear(1024, 1024, bias=True)
        self.v_proj = nn.Linear(1024, 1024, bias=True)
        self.out_proj = nn.Linear(1024, 1024, bias=True)
        self.self_attn_layer_norm = nn.LayerNorm(1024, eps=1e-5)
        self.final_layer_norm = nn.LayerNorm(1024, eps=1e-5)
        self.fc1 = nn.Linear(1024, 4096, bias=True)
        self.fc2 = nn.Linear(4096, 1024, bias=True)
        with torch.no_grad():
            for name, mod in [("q_proj", self.q_proj), ("k_proj", self.k_proj),
                               ("v_proj", self.v_proj), ("out_proj", self.out_proj)]:
                mod.weight.copy_(weights[f"encoder.layers.{layer}.self_attn.{name}.weight"])
                mod.bias.copy_(weights[f"encoder.layers.{layer}.self_attn.{name}.bias"])
            self.self_attn_layer_norm.weight.copy_(weights[f"encoder.layers.{layer}.self_attn_layer_norm.weight"])
            self.self_attn_layer_norm.bias.copy_(weights[f"encoder.layers.{layer}.self_attn_layer_norm.bias"])
            self.final_layer_norm.weight.copy_(weights[f"encoder.layers.{layer}.final_layer_norm.weight"])
            self.final_layer_norm.bias.copy_(weights[f"encoder.layers.{layer}.final_layer_norm.bias"])
            self.fc1.weight.copy_(weights[f"encoder.layers.{layer}.fc1.weight"])
            self.fc1.bias.copy_(weights[f"encoder.layers.{layer}.fc1.bias"])
            self.fc2.weight.copy_(weights[f"encoder.layers.{layer}.fc2.weight"])
            self.fc2.bias.copy_(weights[f"encoder.layers.{layer}.fc2.bias"])

    def __call__(self, x):
        B, T, _ = x.shape
        residual = x
        x_norm = self.self_attn_layer_norm(x)
        q = self.q_proj(x_norm).view(B, T, 16, 64).transpose(1, 2)
        k = self.k_proj(x_norm).view(B, T, 16, 64).transpose(1, 2)
        v = self.v_proj(x_norm).view(B, T, 16, 64).transpose(1, 2)
        attn = self.F.scaled_dot_product_attention(q, k, v).transpose(1, 2).contiguous().view(B, T, 1024)
        attn = self.out_proj(attn)
        x = residual + attn
        residual = x
        x_norm = self.final_layer_norm(x)
        ff = self.fc2(self.F.gelu(self.fc1(x_norm)))
        return residual + ff


class _Encoder:
    def __init__(self, weights, torch, nn, F):
        super().__init__()
        self.torch = torch
        self.F = F
        self.pos_conv_embed = _PositionalConvEmbedding(weights, torch, nn, F)
        self.layers = [_EncoderLayer(weights, i, torch, nn, F) for i in range(24)]
        self.layer_norm = nn.LayerNorm(1024, eps=1e-5)
        with torch.no_grad():
            self.layer_norm.weight.copy_(weights["encoder.layer_norm.weight"])
            self.layer_norm.bias.copy_(weights["encoder.layer_norm.bias"])

    def __call__(self, x):
        pos = self.pos_conv_embed(x.transpose(1, 2)).transpose(1, 2)
        T_x, T_p = x.shape[1], pos.shape[1]
        if T_p > T_x:
            pos = pos[:, :T_x, :]
        elif T_p < T_x:
            pos = self.torch.cat([pos, x[:, : T_x - T_p, :]], dim=1)
        x = x + pos
        for layer in self.layers:
            x = layer(x)
        return self.layer_norm(x)


class _AntiDeepfake:
    """Wav2Vec2-Large backbone + adaptive pool + linear head."""

    def __init__(self, weights, torch, nn, F):
        super().__init__()
        self.torch = torch
        self.nn = nn
        self.F = F
        self.feature_extractor = _FeatureExtractor(weights, torch, nn, F)
        self.feature_projection = _FeatureProjection(weights, torch, nn, F)
        self.encoder = _Encoder(weights, torch, nn, F)
        self.pool = nn.AdaptiveAvgPool1d(1)
        self.fc = nn.Linear(1024, 2)
        with torch.no_grad():
            self.fc.weight.copy_(weights["proj_fc.weight"])
            self.fc.bias.copy_(weights["proj_fc.bias"])

        # Keep the lightweight wrappers lazy-importable while registering all
        # torch layers under a real Module for device transfer and eval mode.
        self.runtime = nn.Module()
        self.runtime.feature_convs = self.feature_extractor.convs
        self.runtime.feature_layer_norms = self.feature_extractor.layer_norms
        self.runtime.feature_layer_norm = self.feature_projection.layer_norm
        self.runtime.feature_projection = self.feature_projection.projection
        self.runtime.positional_conv = self.encoder.pos_conv_embed.conv
        registered_layers = nn.ModuleList()
        for layer in self.encoder.layers:
            registered_layer = nn.Module()
            for name in (
                "q_proj", "k_proj", "v_proj", "out_proj",
                "self_attn_layer_norm", "final_layer_norm", "fc1", "fc2",
            ):
                setattr(registered_layer, name, getattr(layer, name))
            registered_layers.append(registered_layer)
        self.runtime.encoder_layers = registered_layers
        self.runtime.encoder_layer_norm = self.encoder.layer_norm
        self.runtime.pool = self.pool
        self.runtime.classifier = self.fc

    def to(self, device):
        self.runtime.to(device)
        return self

    def eval(self):
        self.runtime.eval()
        return self

    def __call__(self, wav):
        x = self.feature_extractor(wav.unsqueeze(1))
        x = self.feature_projection(x)
        x = self.encoder(x)
        x = self.pool(x.transpose(1, 2)).squeeze(-1)
        return self.fc(x)


# ---------------------------------------------------------------------------
# Module-level singleton — holds the loaded real model state
# ---------------------------------------------------------------------------

_state = None


def _get_predictor():
    """Return the loaded model state or raise when weights/dependencies are missing."""
    global _state
    if _state is not None:
        return _state
    _state = _load_model()
    logger.info("Real Wav2Vec2 model loaded and ready")
    return _state


def predict(waveform: np.ndarray) -> dict:
    """Run deepfake detection on a 16 kHz mono float32 waveform.

    Runs real inference. Raises ``ModelUnavailableError`` if the weights or
    required inference dependencies are not installed.

    Returns:
        dict with ``prediction`` ('real' | 'fake'), ``confidence`` (0-100),
        ``prob_real`` (0-100), ``prob_fake`` (0-100).
    """
    predictor = _get_predictor()
    # Real inference path
    model, device, torch, F = predictor
    if waveform.ndim == 1:
        wav = torch.from_numpy(waveform).float().unsqueeze(0)
    else:
        wav = torch.from_numpy(waveform).float()
    wav = F.layer_norm(wav, wav.shape[-1:])
    wav = wav.to(device)
    with torch.no_grad():
        logits = model(wav)
        probs = torch.softmax(logits, dim=1)[0].cpu().numpy()
    prob_fake, prob_real = float(probs[0] * 100), float(probs[1] * 100)
    prediction = "real" if prob_real >= prob_fake else "fake"
    confidence = round(max(prob_real, prob_fake), 2)
    logger.info(
        "wav2vec-anti-deepfake: fake=%.2f real=%.2f -> %s (%.1f%%)",
        prob_fake, prob_real, prediction, confidence,
    )
    return {
        "prediction": prediction,
        "confidence": confidence,
        "prob_real": round(prob_real, 2),
        "prob_fake": round(prob_fake, 2),
        "prediction_mode": "wav2vec2",
    }
