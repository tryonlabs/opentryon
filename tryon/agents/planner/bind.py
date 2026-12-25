"""Filter the live registry to the models the planner may call this turn.

Classify first, then bind a capability slice. A model the user names (for
example ``wan-3.0``) pins that registry id from the **full** catalog — not
only the slice. If they do not name one, use the capability default.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

from tryon.cli.registry import SERVICES, ModelSpec, get_service
from tryon.agents.planner.plan import current_utterance

# Intent -> registry services (planner never dumps all ~66 tools into one step).
INTENT_SERVICES: Dict[str, Tuple[str, ...]] = {
    "vton": ("vton",),
    "model_swap": ("edit", "generate"),
    "fashion": ("generate", "edit", "video-generate"),
    "generate": ("generate",),
    "edit": ("edit",),
    "video": ("video-generate",),
    "understand": ("understand",),
    "bg_remove": ("bg-remove",),
    "tts": ("tts",),
    "multi_step": (
        "bg-remove",
        "vton",
        "generate",
        "edit",
        "video-generate",
        "understand",
        "tts",
    ),
}

# Cloud defaults when the user does not name a model. Local extras are never
# the implicit default except bg-remove (ben2 is the only registered model).
DEFAULT_MODEL: Dict[str, Tuple[str, str]] = {
    "vton": ("vton", "kling-ai"),
    "model_swap": ("edit", "nano-banana-pro"),
    "fashion": ("generate", "nano-banana-pro"),
    "generate": ("generate", "nano-banana-pro"),
    "edit": ("edit", "nano-banana-pro"),
    "video": ("video-generate", "veo"),
    "understand": ("understand", "kimi-k2.6"),
    "bg_remove": ("bg-remove", "ben2"),
    "tts": ("tts", "eleven-v4"),
    "multi_step": ("generate", "nano-banana-pro"),
}

# Short names that are unique enough. Longer needles win.
_ALIASES: Tuple[Tuple[str, str, Optional[str]], ...] = (
    # needle, model_id, optional service constraint
    ("kling ai", "kling-ai", "vton"),
    ("kolors", "kling-ai", "vton"),
    ("virtual-try-on-001", "google-vton", "vton"),
    ("imagen virtual try-on", "google-vton", "vton"),
    ("vertex try-on", "google-vton", "vton"),
    ("vertex vton", "google-vton", "vton"),
    ("google vton", "google-vton", "vton"),
    ("google-vton", "google-vton", "vton"),
    ("photoroom virtual model", "photoroom-virtual-model", "vton"),
    ("photoroom-virtual-model", "photoroom-virtual-model", "vton"),
    ("pixelcut virtual try-on", "pixelcut-vton", "vton"),
    ("pixelcut try-on", "pixelcut-vton", "vton"),
    ("pixelcut-vton", "pixelcut-vton", "vton"),
    ("pixelcut vton", "pixelcut-vton", "vton"),
    ("photoroom virtual try-on", "photoroom-vton", "vton"),
    ("photoroom-vton", "photoroom-vton", "vton"),
    ("photoroom try-on", "photoroom-vton", "vton"),
    ("photoroom vton", "photoroom-vton", "vton"),
    ("photoroom", "photoroom-vton", "vton"),
    ("fashn vton 1.5", "fashn-vton-1.5", "vton"),
    ("fashn-vton-1.5", "fashn-vton-1.5", "vton"),
    ("fashn vton local", "fashn-vton-1.5", "vton"),
    ("outfitanyone-plus", "outfitanyone-plus", "vton"),
    ("outfit anyone plus", "outfitanyone-plus", "vton"),
    ("aitryon-plus", "outfitanyone-plus", "vton"),
    ("aitryon plus", "outfitanyone-plus", "vton"),
    ("outfitanyone", "outfitanyone-plus", "vton"),
    ("alibaba try-on", "outfitanyone-plus", "vton"),
    ("alibaba vton", "outfitanyone-plus", "vton"),
    ("catvton", "catvton", "vton"),
    ("cat vton", "catvton", "vton"),
    ("leffa", "leffa", "vton"),
    ("fashn product to model", "fashn-product-to-model", "edit"),
    ("product to model", "fashn-product-to-model", "edit"),
    ("fashn model swap", "fashn-model-swap", "edit"),
    ("fashn model create", "fashn-model-create", "generate"),
    ("fashn face to model", "fashn-face-to-model", "edit"),
    ("face to model", "fashn-face-to-model", "edit"),
    ("fashn reframe", "fashn-reframe", "edit"),
    ("fashn edit", "fashn-edit", "edit"),
    ("fashn image to video", "fashn-image-to-video", "video-generate"),
    ("fashn video", "fashn-image-to-video", "video-generate"),
    ("fashn background remove", "fashn-bg-remove", "bg-remove"),
    ("marqo fashionsiglip", "marqo-fashionsiglip", "embed"),
    ("marqo fashion siglip", "marqo-fashionsiglip", "embed"),
    ("fashionsiglip", "marqo-fashionsiglip", "embed"),
    ("moda fashion", "moda-fashion-distilled", "embed"),
    ("moda pro lite", "moda-pro-lite", "embed"),
    ("zooclaw", "zooclaw-fashionsiglip2", "embed"),
    ("fashn", "fashn-tryon-max", "vton"),
    ("flux vto", "flux-vto", "vton"),
    ("nova canvas", "nova-canvas", "vton"),
    ("segmind", "segmind", "vton"),
    ("nano banana pro", "nano-banana-pro", None),
    ("nano banana 3", "nano-banana-3", None),
    ("nano-banana-3", "nano-banana-3", None),
    ("gemini nano banana 3", "nano-banana-3", None),
    ("nano banana 2.1", "nano-banana-2.1", None),
    ("nano-banana-2.1", "nano-banana-2.1", None),
    ("nano banana 2 lite", "nano-banana-2-lite", None),
    ("nano banana 2", "nano-banana-2", None),
    ("nano banana", "nano-banana", None),
    ("gemini 3 pro", "nano-banana-pro", None),
    ("gemini-3-pro", "nano-banana-pro", None),
    ("flux 3.1 image", "flux3-1-image", None),
    ("flux3.1 image", "flux3-1-image", None),
    ("flux3-1-image", "flux3-1-image", None),
    ("flux 3 image klein local", "flux3-image-klein-local", None),
    ("flux3 image klein local", "flux3-image-klein-local", None),
    ("flux3-image-klein-local", "flux3-image-klein-local", None),
    ("flux 3 image klein", "flux3-image-klein", None),
    ("flux3 image klein", "flux3-image-klein", None),
    ("flux3-image-klein", "flux3-image-klein", None),
    ("flux 3 image", "flux3-image", None),
    ("flux3 image", "flux3-image", None),
    ("flux3-image", "flux3-image", None),
    ("microsoft trellis", "trellis", "generate-3d"),
    ("trellis 3d", "trellis", "generate-3d"),
    ("trellis", "trellis", "generate-3d"),
    ("nvidia lipsync", "nvidia-lipsync", "audio-to-video"),
    ("nvidia lip sync", "nvidia-lipsync", "audio-to-video"),
    ("lipsync nim", "nvidia-lipsync", "audio-to-video"),
    ("sana sprint", "sana-sprint", "generate"),
    ("sana-sprint", "sana-sprint", "generate"),
    ("flux 3 max", "flux3-max", None),
    ("flux3 max", "flux3-max", None),
    ("flux3-max", "flux3-max", None),
    ("flux 3 video", "flux3-video", None),
    ("flux3 video", "flux3-video", None),
    ("flux3-video", "flux3-video", None),
    ("flux2 pro", "flux2-pro", None),
    ("flux 2 pro", "flux2-pro", None),
    ("flux2 flex", "flux2-flex", None),
    ("flux2 turbo", "flux2-turbo", None),
    ("flux 2 turbo", "flux2-turbo", None),
    ("gpt-image-2.6-sunburst", "gpt-image-2.6-sunburst", None),
    ("gpt image 2.6 sunburst", "gpt-image-2.6-sunburst", None),
    ("chatgpt images 2.6 sunburst", "gpt-image-2.6-sunburst", None),
    ("images 2.6 sunburst", "gpt-image-2.6-sunburst", None),
    ("gpt-image-2.6-flare", "gpt-image-2.6", None),
    ("gpt image 2.6 flare", "gpt-image-2.6", None),
    ("chatgpt images 2.6", "gpt-image-2.6", None),
    ("chatgpt image 2.6", "gpt-image-2.6", None),
    ("gpt-image-2.6", "gpt-image-2.6", None),
    ("gpt image 2.6", "gpt-image-2.6", None),
    ("images 2.6", "gpt-image-2.6", None),
    ("gpt-image-2.5-sunburst", "gpt-image-2.5-sunburst", None),
    ("gpt image 2.5 sunburst", "gpt-image-2.5-sunburst", None),
    ("chatgpt images 2.5 sunburst", "gpt-image-2.5-sunburst", None),
    ("images 2.5 sunburst", "gpt-image-2.5-sunburst", None),
    ("gpt-image-2.5-flare", "gpt-image-2.5", None),
    ("gpt image 2.5 flare", "gpt-image-2.5", None),
    ("chatgpt images 2.5", "gpt-image-2.5", None),
    ("chatgpt image 2.5", "gpt-image-2.5", None),
    ("gpt-image-2.5", "gpt-image-2.5", None),
    ("gpt image 2.5", "gpt-image-2.5", None),
    ("images 2.5", "gpt-image-2.5", None),
    ("gpt-image", "gpt-image", None),
    ("gpt image", "gpt-image", None),
    ("gpt-image-1", "gpt-image", None),
    ("seedream", "seedream", None),
    ("p-image-ideogram", "p-image-ideogram", "generate"),
    ("p image ideogram", "p-image-ideogram", "generate"),
    ("p-image ideogram", "p-image-ideogram", "generate"),
    ("pruna ideogram", "p-image-ideogram", "generate"),
    ("ideogram", "ideogram", None),
    ("recraft-v3", "recraft-v3", None),
    ("recraft v3", "recraft-v3", None),
    ("recraft v3 raw", "recraft-v3", None),
    ("recraft", "recraft-v3", None),
    ("p-video-2-pro", "p-video-2-pro", "video-generate"),
    ("p video 2 pro", "p-video-2-pro", "video-generate"),
    ("p-video 2 pro", "p-video-2-pro", "video-generate"),
    ("pruna video 2 pro", "p-video-2-pro", "video-generate"),
    ("pruna p-video-2-pro", "p-video-2-pro", "video-generate"),
    ("muse-image", "muse-image", None),
    ("muse image", "muse-image", None),
    ("meta muse", "muse-image", None),
    ("minimax-h3-image-highspeed", "minimax-h3-image", None),
    ("minimax h3 image highspeed", "minimax-h3-image", None),
    ("minimax-h3-image-local", "minimax-h3-image-local", None),
    ("minimax h3 image local", "minimax-h3-image-local", None),
    ("minimax-h3-image", "minimax-h3-image", None),
    ("minimax h3 image", "minimax-h3-image", None),
    ("h3 image", "minimax-h3-image", None),
    ("h3-image", "minimax-h3-image", None),
    ("minimax-h3-local", "minimax-h3-local", "video-generate"),
    ("minimax h3 local", "minimax-h3-local", "video-generate"),
    ("fal-recast-pro", "fal-recast-pro", "video-generate"),
    ("fal recast pro", "fal-recast-pro", "video-generate"),
    ("recast pro", "fal-recast-pro", "video-generate"),
    ("fal recast", "fal-recast-pro", "video-generate"),
    ("fal-h3-max", "fal-h3-max", "video-generate"),
    ("fal h3 max", "fal-h3-max", "video-generate"),
    ("fal h3-max", "fal-h3-max", "video-generate"),
    ("h3-max fal", "fal-h3-max", "video-generate"),
    ("h3 max fal", "fal-h3-max", "video-generate"),
    ("fal-h3-max-lipsync", "fal-h3-max-lipsync", "video-generate"),
    ("fal h3 max lip sync", "fal-h3-max-lipsync", "video-generate"),
    ("h3-max lip-sync", "fal-h3-max-lipsync", "video-generate"),
    ("h3-max lip sync", "fal-h3-max-lipsync", "video-generate"),
    ("h3 max lip sync", "fal-h3-max-lipsync", "video-generate"),
    ("h3 max lipsync", "fal-h3-max-lipsync", "video-generate"),
    ("lip sync h3 max", "fal-h3-max-lipsync", "video-generate"),
    ("minimax lip sync", "fal-h3-max-lipsync", "video-generate"),
    ("minimax-h3-max", "minimax-h3-max", "video-generate"),
    ("minimax h3 max", "minimax-h3-max", "video-generate"),
    ("h3-max", "minimax-h3-max", "video-generate"),
    ("h3 max", "minimax-h3-max", "video-generate"),
    ("hailuo-h3-max", "minimax-h3-max", "video-generate"),
    ("hailuo h3 max", "minimax-h3-max", "video-generate"),
    ("minimax-h3", "minimax-h3", "video-generate"),
    ("minimax h3", "minimax-h3", "video-generate"),
    ("hailuo-h3", "minimax-h3", "video-generate"),
    ("hailuo h3", "minimax-h3", "video-generate"),
    ("hailuo 3", "minimax-h3", "video-generate"),
    ("hailuo", "hailuo-2.3", "video-generate"),
    ("happywan-prime-us", "happywan", "video-generate"),
    ("happywan prime us", "happywan", "video-generate"),
    ("happywan-prime", "happywan", "video-generate"),
    ("happywan prime", "happywan", "video-generate"),
    ("happywan", "happywan", "video-generate"),
    ("happy wan", "happywan", "video-generate"),
    ("wan 3.0", "wan-3.0", "video-generate"),
    ("wan-3.0", "wan-3.0", "video-generate"),
    ("wan 3", "wan-3.0", "video-generate"),
    ("runway gen", "runway-gen4.5", "video-generate"),
    ("runway-gen", "runway-gen4.5", "video-generate"),
    ("gen-4.5", "runway-gen4.5", "video-generate"),
    ("gen 4.5", "runway-gen4.5", "video-generate"),
    ("kling 4", "kling-v4", "video-generate"),
    ("kling 4.0", "kling-v4", "video-generate"),
    ("kling-v4", "kling-v4", "video-generate"),
    ("kling 3", "kling-v3", "video-generate"),
    ("kling omni", "kling-v3-omni", "video-generate"),
    ("nemotron embed", "nemotron-3.5-embed-1b", "embed"),
    ("nemotron 3.5 embed", "nemotron-3.5-embed-1b", "embed"),
    ("magi-2-preview", "magi-2-preview", "video-generate"),
    ("magi 2 preview", "magi-2-preview", "video-generate"),
    ("magi-2", "magi-2-preview", "video-generate"),
    ("sand magi", "magi-2-preview", "video-generate"),
    ("granite-docling-v2-vllm", "granite-docling-v2-vllm", "parse"),
    ("granite-docling-v2-local", "granite-docling-v2-local", "parse"),
    ("granite docling v2", "granite-docling-v2-local", "parse"),
    ("granite docling", "granite-docling-v2-local", "parse"),
    ("docling v2", "granite-docling-v2-local", "parse"),
    ("lightonocr-3-vllm", "lightonocr-3-vllm", "parse"),
    ("lightonocr-3-local", "lightonocr-3-local", "parse"),
    ("lightonocr-3", "lightonocr-3-local", "parse"),
    ("lightonocr 3", "lightonocr-3-local", "parse"),
    ("lightonocr", "lightonocr-3-local", "parse"),
    ("lighton ocr", "lightonocr-3-local", "parse"),
    ("nemotron parse", "nemotron-parse", "parse"),
    ("nemotron-parse", "nemotron-parse", "parse"),
    ("ripple-65b-openrouter", "ripple-65b-openrouter", "understand"),
    ("ripple 65b openrouter", "ripple-65b-openrouter", "understand"),
    ("ripple-65b-local", "ripple-65b-local", "understand"),
    ("ripple-65b", "ripple-65b-openrouter", "understand"),
    ("ripple 65b", "ripple-65b-openrouter", "understand"),
    ("flint", "flint-local", "understand"),
    ("recursive flint", "flint-local", "understand"),
    ("sage a1.5", "sage-a1.5-local", "understand"),
    ("sage-a1.5", "sage-a1.5-local", "understand"),
    ("inkling 2 mini local", "inkling-2-mini-local", "understand"),
    ("inkling-2-mini-local", "inkling-2-mini-local", "understand"),
    ("inkling 2 mini", "inkling-2-mini", "understand"),
    ("inkling-2-mini", "inkling-2-mini", "understand"),
    ("seedance 2.5", "seedance", "video-generate"),
    ("seedance-2-5", "seedance", "video-generate"),
    ("seedance", "seedance", "video-generate"),
    ("luma ray", "luma-ray-3.2", "video-generate"),
    ("gemini omni", "gemini-omni", "video-generate"),
    ("sora", "sora", "video-generate"),
    ("veo", "veo", "video-generate"),
    ("qwen-image", "qwen-image", None),
    ("qwen image 2.1 pro", "qwen-image-2.1-pro", None),
    ("qwen-image-2.1-pro", "qwen-image-2.1-pro", None),
    ("qwen image 2.1 turbo", "qwen-image-2.1-turbo", None),
    ("qwen-image-2.1-turbo", "qwen-image-2.1-turbo", None),
    ("qwen image 2.1 turbo local", "qwen-image-2.1-turbo-local", None),
    ("qwen image 2.1 local", "qwen-image-2.1-local", None),
    ("cosmos3-nano-droid", "cosmos3-nano-droid", "robot-act"),
    ("cosmos3 nano droid", "cosmos3-nano-droid", "robot-act"),
    ("cosmos3-nano-t2i", "cosmos3-nano-t2i", "generate"),
    ("cosmos3 nano t2i", "cosmos3-nano-t2i", "generate"),
    ("cosmos3-nano-v2v", "cosmos3-nano-v2v", "video-generate"),
    ("cosmos3 nano v2v", "cosmos3-nano-v2v", "video-generate"),
    ("moondream-3.1-local", "moondream-3.1-local", None),
    ("moondream 3.1 local", "moondream-3.1-local", None),
    ("moondream-3-preview", "moondream-3-preview", None),
    ("moondream 3 preview", "moondream-3-preview", None),
    ("moondream detect", "moondream-3.1", "detect"),
    ("moondream point", "moondream-3.1", "detect"),
    ("moondream segment", "moondream-3.1", "detect"),
    ("moondream caption", "moondream-3.1", "understand"),
    ("moondream-3.1", "moondream-3.1", None),
    ("moondream 3.1", "moondream-3.1", None),
    ("moondream", "moondream-3.1", "understand"),
    ("cosmos 3 reasoner", "cosmos3-reasoner", "understand"),
    ("cosmos3-reasoner", "cosmos3-reasoner", "understand"),
    ("cosmos3-nano-reasoner", "cosmos3-reasoner", "understand"),
    ("cosmos3-local", "cosmos3-local", "video-generate"),
    ("cosmos 3 local", "cosmos3-local", "video-generate"),
    ("cosmos3 local", "cosmos3-local", "video-generate"),
    ("cosmos3-nano-local", "cosmos3-local", "video-generate"),
    ("cosmos 3 generator", "cosmos3", "video-generate"),
    ("cosmos3-nano", "cosmos3", "video-generate"),
    ("cosmos3", "cosmos3", "video-generate"),
    ("nemotron 3.5 super vl", "nemotron-3.5-super-vl", "understand"),
    ("nemotron 3 5 super vl", "nemotron-3.5-super-vl", "understand"),
    ("nemotron-3.5-super-vl", "nemotron-3.5-super-vl", "understand"),
    ("nemotron super vl", "nemotron-3.5-super-vl", "understand"),
    ("nemotron 3 nano omni", "nemotron-omni", "understand"),
    ("nemotron-omni", "nemotron-omni", "understand"),
    ("nemotron omni", "nemotron-omni", "understand"),
    ("inception mercury 3", "mercury-3", "understand"),
    ("inception mercury", "mercury-3", "understand"),
    ("inception labs mercury", "mercury-3", "understand"),
    ("mercury-3", "mercury-3", "understand"),
    ("mercury 3", "mercury-3", "understand"),
    ("mercury diffusion", "mercury-3", "understand"),
    ("inception labs", "mercury-3", "understand"),
    ("hy4-preview-local", "hy4-preview-local", "understand"),
    ("hy4 preview local", "hy4-preview-local", "understand"),
    ("hy4 local", "hy4-preview-local", "understand"),
    ("hy4-preview", "hy4-preview", "understand"),
    ("hy4 preview", "hy4-preview", "understand"),
    ("hunyuan 4", "hy4-preview", "understand"),
    ("tencent hy4", "hy4-preview", "understand"),
    ("hy4", "hy4-preview", "understand"),
    ("qwen3.8-max", "qwen3.8-max", "understand"),
    ("qwen 3.8 max", "qwen3.8-max", "understand"),
    ("qwen3.8-omni-flash", "qwen3.8-omni-flash", "understand"),
    ("qwen 3.8 omni flash", "qwen3.8-omni-flash", "understand"),
    ("qwen omni flash", "qwen3.8-omni-flash", "understand"),
    ("qwen omni", "qwen3.8-omni-flash", "understand"),
    ("qwen3.8", "qwen3.8", "understand"),
    ("glm-5.4", "glm-5.4", "understand"),
    ("glm 5.4", "glm-5.4", "understand"),
    ("glm-5.3-flashx", "glm-5.3-flashx", "understand"),
    ("glm 5.3 flashx", "glm-5.3-flashx", "understand"),
    ("glm flashx", "glm-5.3-flashx", "understand"),
    ("glm 5.3 flash x", "glm-5.3-flashx", "understand"),
    ("zhipu glm", "glm-5.3-flashx", "understand"),
    ("z.ai glm", "glm-5.3-flashx", "understand"),
    ("deepseek-flash", "deepseek-flash", "understand"),
    ("deepseek flash", "deepseek-flash", "understand"),
    ("deepseek v4.1 flash", "deepseek-flash", "understand"),
    ("deepseek v4 flash", "deepseek-flash", "understand"),
    ("deepseek-vl2", "deepseek-vl2", "understand"),
    ("deepseek vl2", "deepseek-vl2", "understand"),
    ("deepseek vl 2", "deepseek-vl2", "understand"),
    ("deepseek-ocr", "deepseek-ocr", "understand"),
    ("deepseek ocr", "deepseek-ocr", "understand"),
    ("deepseek", "deepseek-flash", "understand"),
    ("ternary-bonsai-2-27b", "ternary-bonsai-2-27b", "understand"),
    ("ternary bonsai 2 27b", "ternary-bonsai-2-27b", "understand"),
    ("ternary bonsai", "ternary-bonsai-2-27b", "understand"),
    ("bonsai 2 27b", "ternary-bonsai-2-27b", "understand"),
    ("prismml bonsai", "ternary-bonsai-2-27b", "understand"),
    ("bonsai", "ternary-bonsai-2-27b", "understand"),
    ("beam-1.0-501b-a23b", "beam", "understand"),
    ("beam 1.0", "beam", "understand"),
    ("reflection beam", "beam", "understand"),
    ("laguna-xs.2.1", "laguna-xs.2.1", "understand"),
    ("laguna xs 2.1", "laguna-xs.2.1", "understand"),
    ("laguna xs.2.1", "laguna-xs.2.1", "understand"),
    ("laguna-xs.2", "laguna-xs.2", "understand"),
    ("laguna xs.2", "laguna-xs.2", "understand"),
    ("laguna xs 2", "laguna-xs.2", "understand"),
    ("laguna-m.1", "laguna-m.1", "understand"),
    ("laguna m.1", "laguna-m.1", "understand"),
    ("laguna m1", "laguna-m.1", "understand"),
    ("poolside laguna", "laguna-m.1", "understand"),
    ("laguna", "laguna-m.1", "understand"),
    ("trinity-large-thinking", "trinity-large-thinking", "understand"),
    ("trinity large thinking", "trinity-large-thinking", "understand"),
    ("trinity-large-preview", "trinity-large", "understand"),
    ("trinity large preview", "trinity-large", "understand"),
    ("trinity-large", "trinity-large", "understand"),
    ("trinity large", "trinity-large", "understand"),
    ("trinity 400b", "trinity-large", "understand"),
    ("trinity-mini", "trinity-mini", "understand"),
    ("trinity mini", "trinity-mini", "understand"),
    ("trinity-nano", "trinity-nano", "understand"),
    ("trinity nano", "trinity-nano", "understand"),
    ("arcee trinity", "trinity-large", "understand"),
    ("trinity", "trinity-large", "understand"),
    ("limite-1b-violetto", "limite-1b-violetto", "understand"),
    ("limite 1b violetto", "limite-1b-violetto", "understand"),
    ("limite violetto", "limite-1b-violetto", "understand"),
    ("limite", "limite-1b-violetto", "understand"),
    ("klein 4b tryon", "klein-4b-tryon", "vton"),
    ("klein-4b-tryon", "klein-4b-tryon", "vton"),
    ("klein 4b try-on", "klein-4b-tryon", "vton"),
    ("klein tryon", "klein-4b-tryon", "vton"),
    ("clad body questionnaire", "clad-body-questionnaire", "measure"),
    ("clad body photo", "clad-body-photo", "measure"),
    ("clad body local", "clad-body-local", "measure"),
    ("clad body", "clad-body-photo", "measure"),
    ("tryon safety classifier", "tryon-safety-classifier", "classify"),
    ("try-on safety classifier", "tryon-safety-classifier", "classify"),
    ("tryon safety", "tryon-safety-classifier", "classify"),
    ("genlook safety", "tryon-safety-classifier", "classify"),
    ("fashion florence", "fashion-florence", "understand"),
    ("fashion-florence", "fashion-florence", "understand"),
    ("qie 2511 extract outfit", "qie-2511-extract-outfit", "edit"),
    ("qie-2511-extract-outfit", "qie-2511-extract-outfit", "edit"),
    ("extract outfit", "qie-2511-extract-outfit", "edit"),
    ("extract the outfit", "qie-2511-extract-outfit", "edit"),
    ("claude opus 5.6", "claude-opus-5-6", "understand"),
    ("claude-opus-5-6", "claude-opus-5-6", "understand"),
    ("opus 5.6", "claude-opus-5-6", "understand"),
    ("claude opus", "claude-opus-5-6", "understand"),
    ("gpt 6.3 astra", "gpt-6.3-astra", "understand"),
    ("gpt-6.3-astra", "gpt-6.3-astra", "understand"),
    ("gpt astra", "gpt-6.3-astra", "understand"),
    ("openai astra", "gpt-6.3-astra", "understand"),
    ("claude haiku 5.5", "claude-haiku-5-5", "understand"),
    ("claude-haiku-5.5", "claude-haiku-5-5", "understand"),
    ("haiku 5.5", "claude-haiku-5-5", "understand"),
    ("claude haiku", "claude-haiku-5-5", "understand"),
    ("fal-h3-max-relight", "fal-h3-max-relight", "video-generate"),
    ("fal h3 max relight", "fal-h3-max-relight", "video-generate"),
    ("h3 max relight", "fal-h3-max-relight", "video-generate"),
    ("h3-max-relight", "fal-h3-max-relight", "video-generate"),
    ("relight video", "fal-h3-max-relight", "video-generate"),
    ("pplx-decider-local", "pplx-decider-local", "decide"),
    ("pplx-decider", "pplx-decider", "decide"),
    ("perplexity decider", "pplx-decider", "decide"),
    ("pplx decider", "pplx-decider", "decide"),
    ("cloudflare clef", "clef", "decide"),
    ("clef-flash", "clef", "decide"),
    ("clef-local", "clef-local", "decide"),
    ("clef", "clef", "decide"),
    ("kev-openrouter", "kev-openrouter", "decide"),
    ("kev-local", "kev-local", "decide"),
    ("jared palmer kev", "kev-openrouter", "decide"),
    ("kev-4b", "kev-openrouter", "decide"),
    ("kev 4b", "kev-openrouter", "decide"),
    ("autotrust-jev-local", "autotrust-jev-local", "decide"),
    ("autotrust jev", "autotrust-jev-local", "decide"),
    ("autotrust", "autotrust-jev-local", "decide"),
    ("liquid d1-omni-600m", "d1-omni-600m", "decide"),
    ("d1-omni-600m", "d1-omni-600m", "decide"),
    ("d1 omni 600m", "d1-omni-600m", "decide"),
    ("d1-omni", "d1-omni-600m", "decide"),
    ("dream 1 flash", "dream-1-flash", "robot-act"),
    ("dream-1-flash", "dream-1-flash", "robot-act"),
    ("dream 1", "dream-1", "robot-act"),
    ("dream-1", "dream-1", "robot-act"),
    ("dream labs dream 1", "dream-1", "robot-act"),
    ("d3 turbo local", "d3-turbo-local", "decide"),
    ("d3-turbo-local", "d3-turbo-local", "decide"),
    ("d3 turbo", "d3-turbo", "decide"),
    ("d3-turbo", "d3-turbo", "decide"),
    ("d3 flash local", "d3-flash-local", "decide"),
    ("d3-flash-local", "d3-flash-local", "decide"),
    ("d3 flash", "d3-flash", "decide"),
    ("d3-flash", "d3-flash", "decide"),
    ("d3 mini local", "d3-mini-local", "decide"),
    ("d3-mini-local", "d3-mini-local", "decide"),
    ("d3 mini", "d3-mini", "decide"),
    ("d3-mini", "d3-mini", "decide"),
    ("d3 nano", "d3-nano", "decide"),
    ("d3-nano", "d3-nano", "decide"),
    ("d3 lite", "d3-lite", "decide"),
    ("d3-lite", "d3-lite", "decide"),
    ("d3 edge", "d3-edge", "decide"),
    ("d3-edge", "d3-edge", "decide"),
    ("vllm sr d3", "d3-turbo", "decide"),
    ("decision 3", "d3-turbo", "decide"),
    ("liquid d1-3b", "d1-3b", "decide"),
    ("d1-3b", "d1-3b", "decide"),
    ("d1 3b", "d1-3b", "decide"),
    ("videojev-35b-a3b", "videojev-35b-a3b", "decide"),
    ("videojev 35b", "videojev-35b-a3b", "decide"),
    ("videojev-4b", "videojev-4b", "decide"),
    ("videojev 4b", "videojev-4b", "decide"),
    ("videojev", "videojev-4b", "decide"),
    ("video jev", "videojev-4b", "decide"),
    ("inception mercury decide", "mercury-decide", "decide"),
    ("mercury decide", "mercury-decide", "decide"),
    ("mercury-decide", "mercury-decide", "decide"),
    ("inception decide", "mercury-decide", "decide"),
    ("typesafe jev", "jev", "decide"),
    ("typesafe ai jev", "jev", "decide"),
    ("thx-01", "thx-01", "decide"),
    ("thx 01", "thx-01", "decide"),
    ("thx01", "thx-01", "decide"),
    ("thx-01-local", "thx-01-local", "decide"),
    ("gemini-embedding-2", "gemini-embedding-2", "embed"),
    ("gemini embedding 2", "gemini-embedding-2", "embed"),
    ("gemini-embedding", "gemini-embedding-2", "embed"),
    ("gemini embedding", "gemini-embedding-2", "embed"),
    ("embeddinggemma-2", "embeddinggemma-2", "embed"),
    ("embeddinggemma 2", "embeddinggemma-2", "embed"),
    ("embedding gemma 2", "embeddinggemma-2", "embed"),
    ("pplx-embed-v2-late-9b", "pplx-embed-v2-late-9b", "embed"),
    ("pplx embed v2 late 9b", "pplx-embed-v2-late-9b", "embed"),
    ("pplx-embed-v2-late-0.6b", "pplx-embed-v2-late-0.6b", "embed"),
    ("pplx-embed-v2-late", "pplx-embed-v2-late-0.6b", "embed"),
    ("pplx embed v2 late", "pplx-embed-v2-late-0.6b", "embed"),
    ("pplx-embed-v2", "pplx-embed-v2-late-0.6b", "embed"),
    ("pplx embed v2", "pplx-embed-v2-late-0.6b", "embed"),
    ("llava", "llava-next", "understand"),
    ("kimi k2.6", "kimi-k2.6", "understand"),
    ("kimi-k2.6", "kimi-k2.6", "understand"),
    ("kimi-k3.1-pro", "kimi-k3.1-pro", "understand"),
    ("kimi k3.1 pro", "kimi-k3.1-pro", "understand"),
    ("kimi-k3.1", "kimi-k3.1-pro", "understand"),
    ("kimi k3.1", "kimi-k3.1-pro", "understand"),
    ("kimi k3", "kimi-k3", "understand"),
    ("ben2", "ben2", "bg-remove"),
    ("kimi", "kimi-k2.6", "understand"),
    ("gemini 3.8 flash lite tts", "gemini-3.8-flash-lite-tts", "tts"),
    ("gemini 3.8 flash-lite tts", "gemini-3.8-flash-lite-tts", "tts"),
    ("gemini lite tts", "gemini-3.8-flash-lite-tts", "tts"),
    ("gemini 3.8 flash tts", "gemini-3.8-flash-tts", "tts"),
    ("gemini 3.8 tts", "gemini-3.8-flash-tts", "tts"),
    ("gemini tts", "gemini-3.8-flash-tts", "tts"),
    ("gemini speech", "gemini-3.8-flash-tts", "tts"),
    ("gemini 4 argon cyber", "gemini-4-argon-cyber-permissive", "understand"),
    ("gemini 4 argon", "gemini-4-argon", "understand"),
    ("gemini-4-argon", "gemini-4-argon", "understand"),
    ("gemini 4 image", "nano-banana-2.1", "generate"),
    ("gemini 4 video", "gemini-omni", "video-generate"),
    ("gemini 4", "gemini-4-argon", "understand"),
    ("google gemini 4 argon", "gemini-4-argon", "understand"),
    ("gemini 3.8 flash", "gemini-3.8-flash", "understand"),
    ("eleven-v4-turbo", "eleven-v4-turbo", "tts"),
    ("eleven v4 turbo", "eleven-v4-turbo", "tts"),
    ("elevenlabs v4 turbo", "eleven-v4-turbo", "tts"),
    ("eleven-v4", "eleven-v4", "tts"),
    ("eleven v4", "eleven-v4", "tts"),
    ("elevenlabs v4", "eleven-v4", "tts"),
    ("elevenlabs", "eleven-v4", "tts"),
    ("eleven labs", "eleven-v4", "tts"),
)


class NamedModelUnknown(ValueError):
    """The user named a model that is not in the live registry."""

    def __init__(self, name: str, intent: str, available: Sequence[str]):
        self.name = name
        self.intent = intent
        self.available = list(available)
        super().__init__(f"Unknown model {name!r} for intent {intent!r}")


@dataclass(frozen=True)
class BoundModel:
    service: str
    model: str
    spec: ModelSpec


def slice_for_intent(intent: str) -> List[BoundModel]:
    """Registry models the planner may call for this classified intent."""
    services = INTENT_SERVICES.get(intent) or INTENT_SERVICES["fashion"]
    bound: List[BoundModel] = []
    for service in services:
        try:
            models = get_service(service)
        except KeyError:
            continue
        for model_id, spec in models.items():
            bound.append(BoundModel(service=service, model=model_id, spec=spec))
    return bound


def all_bound_models() -> List[BoundModel]:
    """Every registry model — used when the user names an id outside the slice."""
    bound: List[BoundModel] = []
    for service, models in SERVICES.items():
        for model_id, spec in models.items():
            bound.append(BoundModel(service=service, model=model_id, spec=spec))
    return bound


def _universe(slice_: Sequence[BoundModel]) -> List[BoundModel]:
    """Slice first, then the rest of the catalog (named models can cross capability)."""
    items = list(slice_)
    seen = {(item.service, item.model) for item in items}
    for item in all_bound_models():
        key = (item.service, item.model)
        if key not in seen:
            items.append(item)
            seen.add(key)
    return items


def _norm(text: str) -> str:
    return re.sub(r"[\s_]+", "-", (text or "").strip().lower())


def _needles_for(item: BoundModel) -> List[str]:
    # Ids and spaced variants only. Marketing labels are too long and collide
    # with chat history ("Completed via generate/nano-banana-pro").
    needles = {
        item.model.lower(),
        item.model.lower().replace(".", "-"),
        item.model.lower().replace("-", " "),
    }
    return [n for n in needles if len(n) >= 3]


_PIN = re.compile(
    r"\b(?:using|use|via)\s+(?:the\s+)?(?:model\s+)?"
    r"([a-z0-9](?:[a-z0-9.\-]*[a-z0-9])?)",
    re.I,
)


def _contains(haystack: str, needle: str) -> bool:
    if not needle:
        return False
    pattern = r"(?<![a-z0-9])" + re.escape(needle) + r"(?![a-z0-9])"
    return re.search(pattern, haystack, flags=re.IGNORECASE) is not None


def _lookup_id(
    model_id: str,
    service: Optional[str],
    slice_: Sequence[BoundModel],
    universe: Sequence[BoundModel],
) -> Optional[BoundModel]:
    if service:
        for item in slice_:
            if item.model == model_id and item.service == service:
                return item
        for item in universe:
            if item.model == model_id and item.service == service:
                return item
    for item in slice_:
        if item.model == model_id:
            return item
    for item in universe:
        if item.model == model_id:
            return item
    return None


def match_named_model(
    prompt: str,
    slice_: Sequence[BoundModel],
    *,
    hinted: Optional[str] = None,
) -> Optional[BoundModel]:
    """Pin a model id mentioned in ``prompt`` or ``hinted`` (plan.model).

    Searches the capability slice first, then the full registry so a named
    model (e.g. ``wan-3.0`` during a generate/fashion turn) still binds.
    """
    slice_list = list(slice_)
    universe = _universe(slice_list)
    slice_keys = {(item.service, item.model) for item in slice_list}

    if hinted:
        key = _norm(hinted)
        hit = _lookup_id(hinted.strip(), None, slice_list, universe)
        if hit is None:
            for item in universe:
                if _norm(item.model) == key or _norm(item.spec.id) == key:
                    hit = item
                    break
        if hit is None:
            for needle, model_id, service in _ALIASES:
                if _norm(needle) == key or _norm(model_id) == key:
                    hit = _lookup_id(model_id, service, slice_list, universe)
                    if hit:
                        break
        if hit:
            return hit

    text = prompt or ""
    candidates: List[Tuple[int, int, BoundModel]] = []
    for item in universe:
        for needle in _needles_for(item):
            if _contains(text, needle):
                bonus = 1 if (item.service, item.model) in slice_keys else 0
                candidates.append((len(needle), bonus, item))
                break
    lowered = text.lower()
    for needle, model_id, service in _ALIASES:
        if not _contains(lowered, needle):
            continue
        item = _lookup_id(model_id, service, slice_list, universe)
        if item is None:
            continue
        bonus = 1 if (item.service, item.model) in slice_keys else 0
        candidates.append((len(needle), bonus, item))
    if not candidates:
        return None
    candidates.sort(key=lambda row: (row[0], row[1]), reverse=True)
    return candidates[0][2]


def _hint_mentioned(hinted: str, prompt: str) -> bool:
    """True when the classifier's model id (or an alias) actually appears in the user text."""
    if not hinted or not prompt:
        return False
    raw = hinted.strip()
    if _contains(prompt, raw) or _contains(prompt, raw.replace("-", " ")):
        return True
    key = _norm(raw)
    for needle, model_id, _service in _ALIASES:
        if _norm(model_id) == key and _contains(prompt, needle):
            return True
        if _norm(needle) == key and _contains(prompt, needle):
            return True
    return False


def _bound_default(intent: str) -> Optional[BoundModel]:
    default = DEFAULT_MODEL.get(intent)
    if not default:
        return None
    service, model = default
    spec = SERVICES.get(service, {}).get(model)
    if spec is None:
        return None
    return BoundModel(service=service, model=model, spec=spec)


def _first_cloud(slice_: Iterable[BoundModel]) -> Optional[BoundModel]:
    items = list(slice_)
    for item in items:
        if item.spec.extra != "local":
            return item
    return items[0] if items else None


def _explicit_named(
    prompt: str,
    slice_: Sequence[BoundModel],
) -> Optional[BoundModel]:
    """Last 'using/use/via <id>' in the current utterance that resolves to a model."""
    hits: List[BoundModel] = []
    for match in _PIN.finditer(prompt or ""):
        token = match.group(1)
        item = match_named_model(token, slice_, hinted=token)
        if item is not None:
            hits.append(item)
    return hits[-1] if hits else None


def pick_model(
    intent: str,
    prompt: str,
    *,
    hinted: Optional[str] = None,
    has_image: bool = False,
    slice_: Optional[Sequence[BoundModel]] = None,
) -> Optional[BoundModel]:
    """User-named model wins exclusively; otherwise the capability default.

    Only the current user utterance is scanned (Studio history wrappers are
    stripped). ``using gpt-image`` pins that id even if an earlier turn named
    another model. A classifier ``hinted`` id is used only when that name also
    appears in the current utterance.
    """
    prompt = current_utterance(prompt)
    slice_list = list(slice_ if slice_ is not None else slice_for_intent(intent))

    pinned = _explicit_named(prompt, slice_list)
    if pinned:
        return pinned

    named = match_named_model(prompt, slice_list, hinted=None)
    if named:
        return named

    hinted_id = (hinted or "").strip()
    if hinted_id:
        mentioned = _hint_mentioned(hinted_id, prompt)
        hinted_hit = match_named_model(prompt, slice_list, hinted=hinted_id)
        if hinted_hit and mentioned:
            return hinted_hit
        if mentioned and hinted_hit is None:
            raise NamedModelUnknown(
                hinted_id,
                intent,
                [f"{item.service}/{item.model}" for item in slice_list],
            )

    if intent == "fashion" and has_image:
        edit_default = _bound_default("edit")
        if edit_default:
            return edit_default

    default = _bound_default(intent)
    if default:
        return default
    return _first_cloud(slice_list)


def unknown_model_message(name: str, intent: str, available: Sequence[str]) -> str:
    """Human reply when the user named a model that is not in the registry."""
    ids = [item.split("/", 1)[-1] for item in available[:18]]
    shown = ", ".join(ids) if ids else "the models listed on Connect"
    extra = " (+more)" if len(available) > 18 else ""
    default = _bound_default(intent)
    default_s = f"{default.service}/{default.model}" if default else "the capability default"
    return (
        f"I don't have a model called '{name}'. "
        f"For this task I can use: {shown}{extra}. "
        "You can also name any other registry model (for example wan-3.0, "
        "flux2-pro, kimi-k2.6). "
        f"If you don't pick one, I use {default_s}."
    )
