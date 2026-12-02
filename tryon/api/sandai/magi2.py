"""
Sand.ai Magi-2 — unified audio-video generation (hosted API).

Sand.ai's native ``POST /v2/generations`` API returns 1080p video with synchronized
audio (dialogue, SFX, music). The open-weight **MAGI-2 Preview** research checkpoint
(``sand-ai/MAGI-2-preview`` on Hugging Face) is local-only and needs eight Hopper
GPUs; this adapter targets the **first-party Sand API** (model id ``magi-2``).

Docs:
  https://platform.sand.ai/docs/create-generation/
  https://platform.sand.ai/docs/get-generation/
  https://platform.sand.ai/docs/upload-asset/
"""

from __future__ import annotations

import io
import mimetypes
import os
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Union

import requests
from PIL import Image

DEFAULT_BASE_URL = "https://api.sand.ai"
DEFAULT_MODEL = "magi-2"
API_MODELS = {
    "magi-2": "magi-2",
    "magi-2-preview": "magi-2",
}
ASPECT_RATIOS = ("21:9", "16:9", "4:3", "1:1", "3:4", "9:16")
ImageLike = Union[str, Path, io.BytesIO, bytes, Image.Image]


class Magi2PreviewAdapter:
    """Sand.ai Magi-2 audio-video generation (T2V / I2V via asset upload)."""

    def __init__(
        self,
        api_key: Optional[str] = None,
        base_url: Optional[str] = None,
        model: str = DEFAULT_MODEL,
        poll_interval: float = 10.0,
        timeout: float = 1800.0,
    ):
        self.api_key = api_key or os.getenv("SAND_API_KEY")
        if not self.api_key:
            raise ValueError("SAND_API_KEY is required (or pass api_key=). Get a key at https://platform.sand.ai")
        self.base_url = (base_url or os.getenv("SAND_API_BASE_URL") or DEFAULT_BASE_URL).rstrip("/")
        key = (model or DEFAULT_MODEL).strip()
        self.model = API_MODELS.get(key, key)
        self.poll_interval = max(1.0, float(poll_interval))
        self.timeout = float(timeout)

    def _auth_headers(self, *, json: bool = False) -> Dict[str, str]:
        headers = {"Authorization": f"Bearer {self.api_key}"}
        if json:
            headers["Content-Type"] = "application/json"
        return headers

    @staticmethod
    def _normalize_aspect_ratio(value: str) -> str:
        ratio = (value or "16:9").strip()
        if ratio not in ASPECT_RATIOS:
            raise ValueError(f"aspect_ratio must be one of {ASPECT_RATIOS} (got {ratio!r}).")
        return ratio

    def _upload_bytes(self, raw: bytes, filename: str) -> str:
        url = f"{self.base_url}/v1/assets"
        files = {"file": (filename, io.BytesIO(raw))}
        resp = requests.post(url, headers=self._auth_headers(), files=files, timeout=180)
        if resp.status_code >= 400:
            raise RuntimeError(f"Sand asset upload failed ({resp.status_code}): {resp.text}")
        data = resp.json()
        asset_id = data.get("id")
        if asset_id is None:
            raise RuntimeError(f"Sand asset upload missing id: {data}")
        return str(int(asset_id))

    def _upload_image(self, image: ImageLike) -> str:
        if isinstance(image, (str, Path)):
            path = str(image)
            if path.startswith(("http://", "https://")):
                dl = requests.get(path, timeout=120)
                dl.raise_for_status()
                ext = mimetypes.guess_extension(dl.headers.get("content-type", "") or "") or ".png"
                return self._upload_bytes(dl.content, f"reference{ext}")
            if not os.path.isfile(path):
                raise ValueError(f"Image path does not exist: {path}")
            with open(path, "rb") as f:
                return self._upload_bytes(f.read(), os.path.basename(path))
        if isinstance(image, Image.Image):
            buf = io.BytesIO()
            image.save(buf, format="PNG")
            return self._upload_bytes(buf.getvalue(), "reference.png")
        if isinstance(image, (bytes, bytearray)):
            return self._upload_bytes(bytes(image), "reference.png")
        if hasattr(image, "read"):
            image.seek(0)
            return self._upload_bytes(image.read(), getattr(image, "name", "reference.png"))
        raise ValueError("Unsupported image input for Magi-2.")

    def _build_parts(self, prompt: str, image: Optional[ImageLike] = None) -> List[Dict[str, Any]]:
        text = (prompt or "").strip()
        if not text:
            raise ValueError("prompt is required.")
        parts: List[Dict[str, Any]] = [{"type": "text", "text": text}]
        if image is not None:
            asset_id = self._upload_image(image)
            parts.append({"type": "reference_image", "image": {"assetId": asset_id}})
        return parts

    def _create(self, payload: Dict[str, Any]) -> str:
        url = f"{self.base_url}/v2/generations"
        resp = requests.post(url, headers=self._auth_headers(json=True), json=payload, timeout=120)
        if resp.status_code >= 400:
            raise RuntimeError(f"Magi-2 create failed ({resp.status_code}): {resp.text}")
        data = resp.json()
        gen_id = data.get("id")
        if not gen_id:
            raise RuntimeError(f"Magi-2 create missing id: {data}")
        return str(gen_id)

    def _poll(self, generation_id: str) -> str:
        url = f"{self.base_url}/v2/generations/{generation_id}"
        deadline = time.time() + self.timeout
        while time.time() < deadline:
            resp = requests.get(url, headers=self._auth_headers(), timeout=60)
            if resp.status_code == 404:
                raise RuntimeError(f"Magi-2 generation not found: {generation_id}")
            if resp.status_code >= 400:
                raise RuntimeError(f"Magi-2 poll failed ({resp.status_code}): {resp.text}")
            data = resp.json()
            status = (data.get("status") or "").lower()
            if status == "succeeded":
                output = data.get("output") or {}
                video_url = output.get("videoUrl")
                if not video_url:
                    raise RuntimeError(f"Magi-2 succeeded without videoUrl: {data}")
                return video_url
            if status in {"failed", "canceled"}:
                err = data.get("error") or {}
                raise RuntimeError(
                    f"Magi-2 generation {status}: {err.get('message') or err.get('code') or data}"
                )
            time.sleep(self.poll_interval)
        raise TimeoutError(f"Magi-2 generation {generation_id} timed out after {self.timeout}s")

    @staticmethod
    def _download(video_url: str) -> bytes:
        resp = requests.get(video_url, timeout=300)
        if resp.status_code >= 400:
            raise RuntimeError(f"Magi-2 video download failed ({resp.status_code}): {resp.text[:500]}")
        return resp.content

    def _run(
        self,
        prompt: str,
        *,
        image: Optional[ImageLike] = None,
        duration: int = 5,
        aspect_ratio: str = "16:9",
        resolution: str = "1080p",
        generate_audio: bool = True,
        enhance_prompt: Optional[bool] = None,
        seed: Optional[int] = None,
        model: Optional[str] = None,
    ) -> bytes:
        duration_i = int(duration)
        if duration_i < 4 or duration_i > 30:
            raise ValueError("duration must be between 4 and 30 seconds (inclusive).")
        res = (resolution or "1080p").strip().lower()
        if res != "1080p":
            raise ValueError("resolution must be 1080p for Magi-2 on Sand.ai.")
        chosen_model = self.model
        if model:
            key = str(model).strip()
            chosen_model = API_MODELS.get(key, key)
        payload: Dict[str, Any] = {
            "model": chosen_model,
            "parts": self._build_parts(prompt, image=image),
            "duration": duration_i,
            "aspectRatio": self._normalize_aspect_ratio(aspect_ratio),
            "resolution": "1080p",
            "generateAudio": bool(generate_audio),
        }
        if enhance_prompt is not None:
            payload["enhancePrompt"] = bool(enhance_prompt)
        if seed is not None:
            if seed == -1:
                payload["seed"] = -1
            elif 0 <= int(seed) <= 4294967295:
                payload["seed"] = int(seed)
            else:
                raise ValueError("seed must be -1 or 0..4294967295.")
        gen_id = self._create(payload)
        video_url = self._poll(gen_id)
        return self._download(video_url)

    def generate_text_to_video(
        self,
        prompt: str,
        duration: int = 5,
        aspect_ratio: str = "16:9",
        resolution: str = "1080p",
        generate_audio: bool = True,
        enhance_prompt: Optional[bool] = None,
        seed: Optional[int] = None,
        model: Optional[str] = None,
    ) -> bytes:
        """Text-to-video with native audio (default on)."""
        return self._run(
            prompt,
            duration=duration,
            aspect_ratio=aspect_ratio,
            resolution=resolution,
            generate_audio=generate_audio,
            enhance_prompt=enhance_prompt,
            seed=seed,
            model=model,
        )

    def generate_image_to_video(
        self,
        image: ImageLike,
        prompt: str,
        duration: int = 5,
        aspect_ratio: str = "16:9",
        resolution: str = "1080p",
        generate_audio: bool = True,
        enhance_prompt: Optional[bool] = None,
        seed: Optional[int] = None,
        model: Optional[str] = None,
    ) -> bytes:
        """Image-to-video with optional prompt (Sand requires exactly one text part)."""
        return self._run(
            prompt,
            image=image,
            duration=duration,
            aspect_ratio=aspect_ratio,
            resolution=resolution,
            generate_audio=generate_audio,
            enhance_prompt=enhance_prompt,
            seed=seed,
            model=model,
        )