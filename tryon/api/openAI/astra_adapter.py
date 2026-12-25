"""
GPT-6.3 Astra (OpenAI Responses API) multimodal understanding adapter.

Text, image, audio, and video in; text out. Uses the first-party Responses API
(``openai`` SDK) with reasoning effort controls and optional persistent reasoning.

Model:
- gpt-6.3-astra: flagship reasoning; ~1.05M context, 128K max output.

Env:
  OPENAI_API_KEY (required)
  OPENAI_BASE_URL (optional)

References:
https://platform.openai.com/docs/models/gpt-6.3-astra
https://developers.openai.com/api/docs/guides/reasoning
"""

from __future__ import annotations

import base64
import io
import mimetypes
import os
import tempfile
from pathlib import Path
from typing import Any, Dict, List, Optional, Union

import requests
from PIL import Image

try:
    from openai import OpenAI

    _OPENAI_AVAILABLE = True
except ImportError:
    _OPENAI_AVAILABLE = False
    OpenAI = None

VALID_MODELS = {"gpt-6.3-astra"}
VALID_REASONING_EFFORTS = {"low", "medium", "high", "xhigh", "max"}
MAX_OUTPUT_TOKENS = 131_072
DEFAULT_PROMPT = "Describe what is shown in as much relevant detail as possible."

AUDIO_EXT_TO_FORMAT = {
    "wav": "wav",
    "mp3": "mp3",
    "m4a": "m4a",
    "webm": "webm",
    "ogg": "ogg",
    "flac": "flac",
}

MediaInput = Union[str, Path, io.BytesIO, bytes, Image.Image]


class GPTAstraUnderstandAdapter:
    """Multimodal understanding via OpenAI Responses API (GPT-6.3 Astra)."""

    def __init__(self, api_key: Optional[str] = None, model: str = "gpt-6.3-astra"):
        if not _OPENAI_AVAILABLE:
            raise ImportError("OpenAI SDK is required. Install: pip install openai")
        if model not in VALID_MODELS:
            raise ValueError(f"Invalid model: {model!r}. Supported models: {sorted(VALID_MODELS)}")
        self.api_key = api_key or os.getenv("OPENAI_API_KEY")
        if not self.api_key:
            raise ValueError(
                "OpenAI API key must be provided as a parameter or through OPENAI_API_KEY."
            )
        self.model = model
        base_url = os.getenv("OPENAI_BASE_URL")
        self.client = OpenAI(api_key=self.api_key, base_url=base_url) if base_url else OpenAI(api_key=self.api_key)

    @staticmethod
    def _is_url(value: str) -> bool:
        return value.startswith(("http://", "https://"))

    def _read_bytes(self, source: MediaInput, *, default_ext: str) -> tuple[bytes, str]:
        if isinstance(source, Image.Image):
            buf = io.BytesIO()
            source.convert("RGB").save(buf, format="JPEG", quality=92)
            return buf.getvalue(), "jpg"
        if isinstance(source, (bytes, bytearray)):
            return bytes(source), default_ext
        if isinstance(source, io.BytesIO):
            source.seek(0)
            return source.read(), default_ext
        text = str(source)
        if self._is_url(text):
            resp = requests.get(text, timeout=120)
            resp.raise_for_status()
            ext = Path(text.split("?")[0]).suffix.lstrip(".").lower() or default_ext
            return resp.content, ext
        path = Path(text)
        if not path.exists():
            raise FileNotFoundError(f"File not found: {text}")
        ext = path.suffix.lstrip(".").lower() or default_ext
        return path.read_bytes(), ext

    def _image_url(self, image: MediaInput) -> str:
        if isinstance(image, (str, Path)) and self._is_url(str(image)):
            return str(image)
        data, ext = self._read_bytes(image, default_ext="png")
        mime = "jpeg" if ext in {"jpg", "jpeg"} else ext if ext in {"png", "gif", "webp"} else "png"
        if mime not in {"jpeg", "png", "gif", "webp"}:
            buf = io.BytesIO()
            Image.open(io.BytesIO(data)).convert("RGB").save(buf, format="PNG")
            data, mime = buf.getvalue(), "png"
        return f"data:image/{mime};base64,{base64.b64encode(data).decode('utf-8')}"

    def _audio_data_url(self, audio: MediaInput) -> tuple[str, Optional[str]]:
        if isinstance(audio, (str, Path)) and self._is_url(str(audio)):
            raise ValueError("Remote audio URLs are not supported by the Responses API; use a local file path.")
        data, ext = self._read_bytes(audio, default_ext="mp3")
        fmt = AUDIO_EXT_TO_FORMAT.get(ext)
        return f"data:audio/{ext if ext in AUDIO_EXT_TO_FORMAT else 'mpeg'};base64,{base64.b64encode(data).decode('utf-8')}", fmt

    def _upload_file(self, data: bytes, suffix: str) -> str:
        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
            tmp.write(data)
            path = tmp.name
        try:
            with open(path, "rb") as f:
                uploaded = self.client.files.create(file=f, purpose="user_data")
        finally:
            try:
                os.remove(path)
            except OSError:
                pass
        return uploaded.id

    def _video_reference(self, video: MediaInput) -> Dict[str, Any]:
        if isinstance(video, (str, Path)) and self._is_url(str(video)):
            data, ext = self._read_bytes(video, default_ext="mp4")
        else:
            data, ext = self._read_bytes(video, default_ext="mp4")
        file_id = self._upload_file(data, f".{ext}" if ext else ".mp4")
        return {"type": "input_video_reference", "execution": "server", "file_id": file_id}

    @staticmethod
    def _response_text(response: Any) -> str:
        if hasattr(response, "output_text"):
            text = response.output_text
            if text:
                return text
        chunks: List[str] = []
        for item in getattr(response, "output", None) or []:
            if getattr(item, "type", None) == "message":
                for block in getattr(item, "content", None) or []:
                    if getattr(block, "type", None) == "output_text" and getattr(block, "text", None):
                        chunks.append(block.text)
        return "".join(chunks)

    @staticmethod
    def _response_reasoning(response: Any) -> Optional[str]:
        parts: List[str] = []
        for item in getattr(response, "output", None) or []:
            if getattr(item, "type", None) != "reasoning":
                continue
            for block in getattr(item, "content", None) or []:
                text = getattr(block, "text", None)
                if text:
                    parts.append(text)
            summary = getattr(item, "summary", None)
            if summary and getattr(summary, "text", None):
                parts.append(summary.text)
        return "\n".join(parts) if parts else None

    def _respond(
        self,
        content: List[Dict[str, Any]],
        *,
        system: Optional[str],
        reasoning_effort: Optional[str],
        persistent_reasoning: bool,
        max_output_tokens: int,
    ) -> Dict[str, Any]:
        if reasoning_effort is not None and reasoning_effort not in VALID_REASONING_EFFORTS:
            raise ValueError(
                f"Invalid reasoning_effort: {reasoning_effort!r}. "
                f"Supported values: {sorted(VALID_REASONING_EFFORTS)}"
            )
        if persistent_reasoning and reasoning_effort is not None:
            raise ValueError("Omit --reasoning-effort when --persistent-reasoning is set (API requirement).")
        mt = int(max_output_tokens)
        if not 1 <= mt <= MAX_OUTPUT_TOKENS:
            raise ValueError(f"max_output_tokens must be between 1 and {MAX_OUTPUT_TOKENS}.")

        kwargs: Dict[str, Any] = {
            "model": self.model,
            "input": [{"role": "user", "type": "message", "content": content}],
            "max_output_tokens": mt,
        }
        if system:
            kwargs["instructions"] = system
        if persistent_reasoning:
            kwargs["reasoning"] = {"experimental": {"persistent": {"deadline": "24h"}}}
        elif reasoning_effort is not None:
            kwargs["reasoning"] = {"effort": reasoning_effort}

        response = self.client.responses.create(**kwargs)
        usage = getattr(response, "usage", None)
        return {
            "text": self._response_text(response),
            "reasoning": self._response_reasoning(response),
            "model": getattr(response, "model", self.model),
            "usage": usage.model_dump() if usage is not None and hasattr(usage, "model_dump") else None,
        }

    def understand(
        self,
        image: Optional[Union[MediaInput, List[MediaInput]]] = None,
        video: Optional[MediaInput] = None,
        audio: Optional[Union[MediaInput, List[MediaInput]]] = None,
        prompt: str = DEFAULT_PROMPT,
        system: Optional[str] = None,
        reasoning_effort: Optional[str] = None,
        persistent_reasoning: bool = False,
        max_output_tokens: int = 4096,
    ) -> Dict[str, Any]:
        """CLI entry point: optional text, image(s), video, and/or audio."""
        if not prompt and image is None and video is None and audio is None:
            raise ValueError("Provide a prompt and/or at least one media input.")

        content: List[Dict[str, Any]] = []
        if image is not None:
            images = image if isinstance(image, list) else [image]
            for img in images:
                content.append({"type": "input_image", "image_url": self._image_url(img)})
        if video is not None:
            content.append(self._video_reference(video))
        if audio is not None:
            clips = audio if isinstance(audio, list) else [audio]
            for clip in clips:
                data_url, fmt = self._audio_data_url(clip)
                block: Dict[str, Any] = {"type": "input_audio", "audio_url": data_url}
                if fmt is not None:
                    block["format"] = fmt
                content.append(block)
        if prompt:
            content.append({"type": "input_text", "text": prompt})

        return self._respond(
            content,
            system=system,
            reasoning_effort=reasoning_effort,
            persistent_reasoning=persistent_reasoning,
            max_output_tokens=max_output_tokens,
        )