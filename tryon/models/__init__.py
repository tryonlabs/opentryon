"""
Local Models Module

This module provides adapters for local inference models that run on user's hardware.
Unlike the API adapters in tryon.api which call cloud services, these models require
local GPU resources for inference.

Available Models:
    - Flux2TurboAdapter: FLUX.2-dev Turbo for fast image generation (8 steps)
      Supports both text-to-image and image-to-image generation
    - Flux3ImageKleinLocalAdapter: FLUX 3 Image Klein (ModularPipeline T2I + multi-ref edit)
    - KimiVLAdapter: Kimi-VL open-weight multimodal model (image/video
      understanding), the local counterpart to the Kimi K2.6/K2.7 Code APIs
    - Qwen38Adapter: Qwen3.8-27B open-weight multimodal understanding,
      the local counterpart to the hosted qwen3.8-max DashScope API
    - DeepSeekVL2Adapter: DeepSeek-VL2 open-weight multimodal understanding
      (image/video). No first-party hosted API exists for this model.
    - LightOnOCRLocalAdapter: LightOnOCR-3 (0.8B / 4B) open-weight OCR -> markdown + grounded blocks
      (Apache-2.0; `parse` service). No first-party hosted API exists.
    - GraniteDoclingV2LocalAdapter: IBM Granite Docling V2 (500M / 2B) DocLang -> markdown/HTML/JSON
      (Apache-2.0; `parse` service). No first-party hosted API exists.
    - DeepSeekOCRAdapter: DeepSeek-OCR open-weight document/image OCR
      ("Contexts Optical Compression"). No first-party hosted API exists.
    - QwenImageLocalAdapter: Qwen-Image-2512 T2I + Qwen-Image-Edit-2511
      I2I/VTON, the local counterpart to the hosted qwen-image DashScope API
    - LeffaAdapter: CVPR 2025 dedicated local VTON (VITON-HD / DressCode)
    - CatVTONAdapter: ICLR 2025 concatenation VTON (<8GB @ 1024x768; CC BY-NC-SA)
    - FashionOpenCLIPAdapter / ZooClawFashionSigLIP2Adapter: fashion-specific retrieval
      embeddings (Marqo-FashionSigLIP, MODA, ZooClaw-FashionSigLIP2) for the `embed` service
    - FashionFlorenceAdapter: Fashion Florence (Florence-2 LoRA) structured garment tagging
    - ExtractOutfitAdapter: Qwen-Image-Edit-2511 + Extract-Outfit LoRA (worn photo -> flat mockup)
    - Klein4BTryOnAdapter: FLUX.2-klein-4B + try-on LoRA (person + top + bottom; Apache-2.0 stack)
    - TryOnSafetyAdapter: Genlook try-on safety classifier (gate garments before try-on; Apache-2.0)
    - FashnVTONLocalAdapter: FASHN VTON v1.5, maskless pixel-space VTON (972M; Apache-2.0 code + weights)
    - LTX25Adapter: LTX-2.5 open-weight text/image-to-video with synced audio
    - Cosmos3LocalAdapter: NVIDIA Cosmos 3 Nano (16B) open-weight text/image-to-video
      (Diffusers, BF16/CUDA), the local counterpart to the hosted NIM `cosmos3`
    - MiniMaxH3LocalAdapter: MiniMax H3 open-weight text/image-to-video with stereo audio
    - MiniMaxH3ImageLocalAdapter: MiniMax H3-Image open-weight T2I + multi-ref edit (Diffusers)
    - Wan22Adapter: Wan 2.2 open-weight text/image-to-video (Diffusers)
    - TernaryBonsaiAdapter: Ternary Bonsai 2 27B (PrismML) ternary-quantized
      multimodal understanding, a thin OpenAI-compatible client for a
      locally-served llama.cpp/MLX server (no torch/diffusers needed)
    - LimiteAdapter: Limite 1B - Violetto (Paradigma Inc), a 1B math-reasoning
      LLM (text only, ~2.1GB). No fashion/media fit -- added as a reference
      point for a possible future generic model gateway, not roadmapped work.
      No first-party hosted API exists.

Examples:
    Text-to-image generation:
    >>> from tryon.models import Flux2TurboAdapter
    >>> 
    >>> adapter = Flux2TurboAdapter()
    >>> images = adapter.generate_text_to_image(
    ...     prompt="A fashion model wearing a dress",
    ...     width=1024,
    ...     height=1024
    ... )
    >>> images[0].save("output.png")
    
    Image-to-image generation:
    >>> from PIL import Image
    >>> 
    >>> input_image = Image.open("input.jpg")
    >>> edited_images = adapter.generate_image_to_image(
    ...     image=input_image,
    ...     prompt="A fashion model in an elegant blue dress"
    ... )
    >>> edited_images[0].save("edited_output.png")

Requirements:
    - CUDA-capable GPU (recommended: 12GB+ VRAM)
    - PyTorch 2.1+
    - diffusers >= 0.29.0
"""

from .catvton import CatVTONAdapter
from .clad_body import CladBodyLocalAdapter
from .deepseek_ocr import DeepSeekOCRAdapter
from .deepseek_vl2 import DeepSeekVL2Adapter
from .flux2_turbo import Flux2TurboAdapter
from .flux3_image_klein import Flux3ImageKleinLocalAdapter
from .kimi_vl import KimiVLAdapter
from .leffa import LeffaAdapter
from .limite import LimiteAdapter
from .lightonocr import LightOnOCRLocalAdapter
from .ltx25 import LTX25Adapter
from .fashn_vton import FashnVTONLocalAdapter
from .klein_tryon import Klein4BTryOnAdapter
from .tryon_safety import TryOnSafetyAdapter
from .fashion_embed import FashionOpenCLIPAdapter, ZooClawFashionSigLIP2Adapter
from .granite_docling import GraniteDoclingV2LocalAdapter
from .fashion_florence import FashionFlorenceAdapter
from .extract_outfit import ExtractOutfitAdapter
from .cosmos3 import Cosmos3LocalAdapter
from .moondream import MoondreamLocalAdapter
from .d3 import D3LocalAdapter
from .minimax_h3 import MiniMaxH3LocalAdapter
from .minimax_h3_image import MiniMaxH3ImageLocalAdapter
from .qwen38 import Qwen38Adapter
from .qwen_image import QwenImageLocalAdapter
from .qwen_image_21 import QwenImage21LocalAdapter
from .thx01 import Thx01LocalAdapter
from .ternary_bonsai import TernaryBonsaiAdapter
from .wan22 import Wan22Adapter

__all__ = [
    "CatVTONAdapter",
    "CladBodyLocalAdapter",
    "DeepSeekOCRAdapter",
    "LightOnOCRLocalAdapter",
    "DeepSeekVL2Adapter",
    "Flux2TurboAdapter",
    "Flux3ImageKleinLocalAdapter",
    "KimiVLAdapter",
    "LeffaAdapter",
    "LimiteAdapter",
    "LTX25Adapter",
    "FashnVTONLocalAdapter",
    "Klein4BTryOnAdapter",
    "TryOnSafetyAdapter",
    "FashionOpenCLIPAdapter",
    "ZooClawFashionSigLIP2Adapter",
    "GraniteDoclingV2LocalAdapter",
    "FashionFlorenceAdapter",
    "ExtractOutfitAdapter",
    "Cosmos3LocalAdapter",
    "MoondreamLocalAdapter",
    "D3LocalAdapter",
    "MiniMaxH3LocalAdapter",
    "MiniMaxH3ImageLocalAdapter",
    "Qwen38Adapter",
    "QwenImageLocalAdapter",
    "QwenImage21LocalAdapter",
    "Thx01LocalAdapter",
    "TernaryBonsaiAdapter",
    "Wan22Adapter",
]
