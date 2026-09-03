"""Wav2Vec2-Large-Anti-Deepfake inference.

This module runs the `nii-yamagishilab/wav2vec-large-anti-deepfake` model
(CC-BY-NC-SA-4.0, https://huggingface.co/nii-yamagishilab/wav2vec-large-anti-deepfake)
directly from its safetensors checkpoint. The original code on the model card
uses `fairseq==0.12.2`, which is no longer installable on modern Python/pip
combinations. To stay compatible with the current stack (torch 2.13) we
re-implement the wav2vec2-large forward pass in pure PyTorch against the
exact weight tensors stored in the checkpoint.

Architecture (mirrors the published reference):

  waveform  (B, T) float32 @ 16 kHz
      -> feature_extractor  : 7 x [Conv1d -> GELU]
      -> post_extract_proj  : Linear(512 -> 1024)
      -> encoder (24 layers):
              self_attn(q,k,v,out)  + residual
              self_attn_layer_norm  (pre-LN)
              fc1 -> GELU -> fc2    + residual
              final_layer_norm      (pre-LN)
              + positional conv embedding (grouped Conv1d) added before layer 0
      -> encoder.layer_norm
      -> AdaptiveAvgPool1d -> Linear(1024, 2)   [fake, real]
"""

import logging
import os
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F
from safetensors.torch import load_file

logger = logging.getLogger(__name__)

MODEL_ID = os.environ.get(
    "WAV2VEC_MODEL_ID", "nii-yamagishilab/wav2vec-large-anti-deepfake"
)
LOCAL_DIR = Path(__file__).with_name("wav2vec_anti_deepfake")
WEIGHTS_PATH = LOCAL_DIR / "model.safetensors"

# Singleton state: (model, device) once loaded, otherwise None.
_state: tuple["_AntiDeepfake", torch.device] | None = None


class ModelUnavailableError(RuntimeError):
    """Raised when the wav2vec model cannot be served."""


# ---------------------------------------------------------------------------
# Forward-pass building blocks (weights come from the safetensors file, so
# each sub-module is built with the right shape and the loaded tensors are
# copied in via copy_).
# ---------------------------------------------------------------------------


class _FeatureExtractor(nn.Module):
    """7 x [Conv1d -> GELU]. The original fairseq checkpoint stores no
    LayerNorm affine parameters for these layers, so we treat the
    per-channel normalization as a no-op (equivalent to
    elementwise_affine=False LayerNorm)."""

    def __init__(self, weights: dict[str, torch.Tensor]):
        super().__init__()
        kernel_sizes = (10, 3, 3, 3, 3, 2, 2)
        strides = (5, 2, 2, 2, 2, 2, 2)
        self.convs = nn.ModuleList()
        for i in range(7):
            self.convs.append(
                nn.Conv1d(
                    in_channels=512 if i > 0 else 1,
                    out_channels=512,
                    kernel_size=kernel_sizes[i],
                    stride=strides[i],
                    bias=True,
                )
            )
            with torch.no_grad():
                self.convs[-1].weight.copy_(
                    weights[f"feature_extractor.conv_layers.{i}.0.weight"]
                )
                self.convs[-1].bias.copy_(
                    weights[f"feature_extractor.conv_layers.{i}.0.bias"]
                )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        for conv in self.convs:
            x = F.gelu(conv(x))
        return x  # (B, 512, T')


class _FeatureProjection(nn.Module):
    """LayerNorm(512) -> Linear(512, 1024)."""

    def __init__(self, weights: dict[str, torch.Tensor]):
        super().__init__()
        self.layer_norm = nn.LayerNorm(512, eps=1e-5)
        self.projection = nn.Linear(512, 1024, bias=True)
        with torch.no_grad():
            self.layer_norm.weight.copy_(weights["layer_norm.weight"])
            self.layer_norm.bias.copy_(weights["layer_norm.bias"])
            self.projection.weight.copy_(weights["post_extract_proj.weight"])
            self.projection.bias.copy_(weights["post_extract_proj.bias"])

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        # x: (B, 512, T). LayerNorm over the channel dim -> transpose.
        x = x.transpose(1, 2)  # (B, T, 512)
        x = self.layer_norm(x)
        x = self.projection(x)
        return x  # (B, T, 1024)


class _PositionalConvEmbedding(nn.Module):
    """Grouped Conv1d(1024, 1024, k=128, groups=16), weight-normalized.

    The fairseq-style weight_norm stores g (scalar per output channel) and
    v (per output channel, per kernel position); the composed weight is
    `v * g` over a single dimension and is then expanded across the
    `groups` input channels.
    """

    def __init__(self, weights: dict[str, torch.Tensor]):
        super().__init__()
        self.conv = nn.Conv1d(
            in_channels=1024,
            out_channels=1024,
            kernel_size=128,
            stride=1,
            padding=64,
            groups=16,
            bias=True,
        )
        with torch.no_grad():
            g = weights["encoder.pos_conv.0.weight_g"]  # (1, 1, 128)
            v = weights["encoder.pos_conv.0.weight_v"]  # (1024, 64, 128)
            composed = (v * g).contiguous()             # (1024, 64, 128)
            self.conv.weight.copy_(composed)
            self.conv.bias.copy_(weights["encoder.pos_conv.0.bias"])

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return F.gelu(self.conv(x))


class _EncoderLayer(nn.Module):
    """One wav2vec2-large pre-LN transformer block (mirrors
    Wav2Vec2EncoderLayerStableLayerNorm)."""

    def __init__(self, weights: dict[str, torch.Tensor], layer: int):
        super().__init__()
        w = weights
        # Self-attention projections.
        self.q_proj = nn.Linear(1024, 1024, bias=True)
        self.k_proj = nn.Linear(1024, 1024, bias=True)
        self.v_proj = nn.Linear(1024, 1024, bias=True)
        self.out_proj = nn.Linear(1024, 1024, bias=True)
        with torch.no_grad():
            for name, mod in [
                ("q_proj", self.q_proj),
                ("k_proj", self.k_proj),
                ("v_proj", self.v_proj),
                ("out_proj", self.out_proj),
            ]:
                mod.weight.copy_(w[f"encoder.layers.{layer}.self_attn.{name}.weight"])
                mod.bias.copy_(w[f"encoder.layers.{layer}.self_attn.{name}.bias"])
        # Pre-LN for each sub-layer.
        self.self_attn_layer_norm = nn.LayerNorm(1024, eps=1e-5)
        self.final_layer_norm = nn.LayerNorm(1024, eps=1e-5)
        with torch.no_grad():
            self.self_attn_layer_norm.weight.copy_(
                w[f"encoder.layers.{layer}.self_attn_layer_norm.weight"]
            )
            self.self_attn_layer_norm.bias.copy_(
                w[f"encoder.layers.{layer}.self_attn_layer_norm.bias"]
            )
            self.final_layer_norm.weight.copy_(
                w[f"encoder.layers.{layer}.final_layer_norm.weight"]
            )
            self.final_layer_norm.bias.copy_(
                w[f"encoder.layers.{layer}.final_layer_norm.bias"]
            )
        # Feed-forward.
        self.fc1 = nn.Linear(1024, 4096, bias=True)
        self.fc2 = nn.Linear(4096, 1024, bias=True)
        with torch.no_grad():
            self.fc1.weight.copy_(w[f"encoder.layers.{layer}.fc1.weight"])
            self.fc1.bias.copy_(w[f"encoder.layers.{layer}.fc1.bias"])
            self.fc2.weight.copy_(w[f"encoder.layers.{layer}.fc2.weight"])
            self.fc2.bias.copy_(w[f"encoder.layers.{layer}.fc2.bias"])

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        # Pre-LN transformer block.
        B, T, _ = x.shape
        # Self-attention sub-layer.
        residual = x
        x_norm = self.self_attn_layer_norm(x)
        q = self.q_proj(x_norm).view(B, T, 16, 64).transpose(1, 2)
        k = self.k_proj(x_norm).view(B, T, 16, 64).transpose(1, 2)
        v = self.v_proj(x_norm).view(B, T, 16, 64).transpose(1, 2)
        attn = F.scaled_dot_product_attention(q, k, v)  # (B, 16, T, 64)
        attn = attn.transpose(1, 2).contiguous().view(B, T, 1024)
        attn = self.out_proj(attn)
        x = residual + attn
        # Feed-forward sub-layer.
        residual = x
        x_norm = self.final_layer_norm(x)
        ff = self.fc2(F.gelu(self.fc1(x_norm)))
        x = residual + ff
        return x


class _Encoder(nn.Module):
    def __init__(self, weights: dict[str, torch.Tensor]):
        super().__init__()
        self.pos_conv_embed = _PositionalConvEmbedding(weights)
        self.layers = nn.ModuleList(
            [_EncoderLayer(weights, i) for i in range(24)]
        )
        self.layer_norm = nn.LayerNorm(1024, eps=1e-5)
        with torch.no_grad():
            self.layer_norm.weight.copy_(weights["encoder.layer_norm.weight"])
            self.layer_norm.bias.copy_(weights["encoder.layer_norm.bias"])

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        # x: (B, T, 1024)
        pos = self.pos_conv_embed(x.transpose(1, 2)).transpose(1, 2)
        # Positional conv with k=128, p=64, s=1 yields T+1; trim/pad to match.
        T_x, T_p = x.shape[1], pos.shape[1]
        if T_p > T_x:
            pos = pos[:, :T_x, :]
        elif T_p < T_x:
            pos = torch.cat([pos, x[:, : T_x - T_p, :]], dim=1)
        x = x + pos
        for layer in self.layers:
            x = layer(x)
        x = self.layer_norm(x)
        return x  # (B, T, 1024)


class _AntiDeepfake(nn.Module):
    """Wav2Vec2-Large backbone + adaptive pool + linear head."""

    def __init__(self, weights: dict[str, torch.Tensor]):
        super().__init__()
        self.feature_extractor = _FeatureExtractor(weights)
        self.feature_projection = _FeatureProjection(weights)
        self.encoder = _Encoder(weights)
        self.pool = nn.AdaptiveAvgPool1d(1)
        self.fc = nn.Linear(1024, 2)
        with torch.no_grad():
            self.fc.weight.copy_(weights["proj_fc.weight"])
            self.fc.bias.copy_(weights["proj_fc.bias"])

    def forward(self, wav: torch.Tensor) -> torch.Tensor:
        # wav: (B, T) float32 @ 16 kHz
        x = self.feature_extractor(wav.unsqueeze(1))         # (B, 512, T')
        x = self.feature_projection(x)                       # (B, T', 1024)
        x = self.encoder(x)                                  # (B, T', 1024)
        x = self.pool(x.transpose(1, 2)).squeeze(-1)         # (B, 1024)
        return self.fc(x)                                    # (B, 2)


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------


def _load_model() -> tuple[_AntiDeepfake, torch.device]:
    global _state
    if _state is not None:
        return _state
    if not WEIGHTS_PATH.exists():
        raise ModelUnavailableError(
            f"Wav2Vec2-anti-deepfake weights missing at {WEIGHTS_PATH}. "
            "Run: huggingface-cli download "
            "nii-yamagishilab/wav2vec-large-anti-deepfake "
            f"--local-dir {LOCAL_DIR}"
        )
    try:
        raw = load_file(str(WEIGHTS_PATH))
        weights = {
            k.removeprefix("m_ssl.model."): v
            for k, v in raw.items()
            if k.startswith("m_ssl.model.")
        }
        # The detection head lives outside the m_ssl.* prefix.
        weights["proj_fc.weight"] = raw["proj_fc.weight"]
        weights["proj_fc.bias"] = raw["proj_fc.bias"]
        model = _AntiDeepfake(weights)
        device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        model.to(device).eval()
        _state = (model, device)
        logger.info(
            "Wav2Vec2-anti-deepfake loaded from %s onto %s", WEIGHTS_PATH, device
        )
        return _state
    except Exception as exc:  # noqa: BLE001
        raise ModelUnavailableError(
            f"Failed to load wav2vec-anti-deepfake: {exc}"
        ) from exc


def predict(waveform: np.ndarray) -> dict:
    """Run deepfake detection on a 16 kHz mono float32 waveform.

    Args:
        waveform: 1-D numpy array of mono PCM samples at 16 kHz, any length.

    Returns:
        dict with ``prediction`` ('real' | 'fake'), ``confidence`` (0-100),
        ``prob_real`` (0-100), ``prob_fake`` (0-100).
    """
    model, device = _load_model()
    if waveform.ndim == 1:
        wav = torch.from_numpy(waveform).float().unsqueeze(0)
    else:
        wav = torch.from_numpy(waveform).float()
    # HF reference preprocessing: layer-norm the waveform over time.
    wav = F.layer_norm(wav, wav.shape[-1:])
    wav = wav.to(device)
    with torch.no_grad():
        logits = model(wav)                            # (1, 2) -> [fake, real]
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
    }
