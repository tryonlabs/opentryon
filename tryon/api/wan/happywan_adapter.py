"""
Alibaba HappyWan video generation (Model Studio workspace API).

All-in-one video: T2V, first/last frame I2V, reference-to-video, edit, and extend.
Requires a **workspace** base URL (`{WorkspaceId}.{region}.maas.aliyuncs.com`);
the generic DashScope host does not work for HappyWan.

Docs:
  https://www.alibabacloud.com/help/en/model-studio/happywan-guide
  https://www.alibabacloud.com/help/en/model-studio/happywan-video-generation-api-reference

Env:
  DASHSCOPE_API_KEY
  HAPPYWAN_API_BASE_URL — e.g. https://{WorkspaceId}.ap-southeast-1.maas.aliyuncs.com/api/v1
  (WAN_API_BASE_URL is accepted when it points at a workspace maas host)
"""

from __future__ import annotations

import base64
import io
import mimetypes
import os
from typing import Any, Dict, List, Optional, Sequence, Union

from PIL import Image

from .adapter import WanVideoAdapter

HAPPYWAN_MODELS = {
    "happywan",
    "happywan-prime",
    "happywan-prime-us",
}

REFERENCE_TASK_TYPES = ("auto", "reference", "edit", "extend")
VALID_RATIOS = ("adaptive", "21:9", "16:9", "4:3", "1:1", "3:4", "9:16")
VALID_RESOLUTIONS = ("480P", "720P", "1080P")
MAX_REFERENCE_IMAGES = 50
MAX_REFERENCE_VIDEOS = 10
MAX_REFERENCE_AUDIOS = 10

MediaInput = Union[str, io.BytesIO, bytes]
ImageInput = Union[str, io.BytesIO, Image.Image, bytes]


class HappyWanVideoAdapter(WanVideoAdapter):
    """Alibaba Model Studio HappyWan (workspace maas endpoint only)."""

    def __init__(
        self,
        api_key: Optional[str] = None,
        base_url: Optional[str] = None,
        model: str = "happywan-prime",
        poll_interval: float = 15.0,
        timeout: float = 1200.0,
    ):
        resolved_base = (
            base_url
            or os.getenv("HAPPYWAN_API_BASE_URL")
            or os.getenv("WAN_API_BASE_URL")
        )
        super().__init__(
            api_key=api_key,
            base_url=resolved_base,
            model=model,
            poll_interval=poll_interval,
            timeout=timeout,
        )
        if "maas.aliyuncs.com" not in self.base_url:
            raise ValueError(
                "HappyWan requires a Model Studio workspace endpoint. Set "
                "HAPPYWAN_API_BASE_URL=https://{WorkspaceId}.{region}.maas.aliyuncs.com/api/v1 "
                "(region, workspace id, and API key must match)."
            )
        self.model = self._resolve_happywan_model(model)

    @staticmethod
    def _resolve_happywan_model(model: str) -> str:
        key = (model or "").strip()
        if key in HAPPYWAN_MODELS:
            return key
        raise ValueError(
            f"Invalid HappyWan model {model!r}. Supported: {sorted(HAPPYWAN_MODELS)}"
        )

    def _media_to_uri(self, source: MediaInput, kind: str) -> str:
        if isinstance(source, str):
            if source.startswith(("http://", "https://", "data:", "oss://")):
                return source
            if os.path.isfile(source):
                with open(source, "rb") as f:
                    raw = f.read()
                mime, _ = mimetypes.guess_type(source)
                if not mime:
                    mime = "video/mp4" if kind == "video" else "audio/mpeg"
                b64 = base64.b64encode(raw).decode("ascii")
                return f"data:{mime};base64,{b64}"
            raise ValueError(f"{kind} path does not exist: {source}")
        if isinstance(source, (bytes, bytearray)):
            mime = "video/mp4" if kind == "video" else "audio/mpeg"
            b64 = base64.b64encode(bytes(source)).decode("ascii")
            return f"data:{mime};base64,{b64}"
        if hasattr(source, "read"):
            source.seek(0)
            raw = source.read()
            mime = "video/mp4" if kind == "video" else "audio/mpeg"
            b64 = base64.b64encode(raw).decode("ascii")
            return f"data:{mime};base64,{b64}"
        raise ValueError(f"Unsupported {kind} input for HappyWan.")

    def _happywan_parameters(
        self,
        *,
        reference_task_type: str,
        duration: int,
        resolution: str,
        ratio: str,
        audio: bool,
        watermark: bool,
        output_format: str,
        return_last_frame: bool,
    ) -> Dict[str, Any]:
        rtt = (reference_task_type or "auto").strip().lower()
        if rtt not in REFERENCE_TASK_TYPES:
            raise ValueError(
                f"reference_task_type must be one of {REFERENCE_TASK_TYPES} (got {rtt!r})"
            )
        res = (resolution or "1080P").strip().upper()
        if res not in VALID_RESOLUTIONS:
            raise ValueError(f"resolution must be one of {VALID_RESOLUTIONS} (got {res!r})")
        rat = (ratio or "adaptive").strip()
        if rat not in VALID_RATIOS:
            raise ValueError(f"ratio must be one of {VALID_RATIOS} (got {rat!r})")
        dur = int(duration)
        if dur != -1 and not (2 <= dur <= 45):
            raise ValueError("duration must be -1 (smart) or an integer from 2 to 45.")
        if rtt in {"edit", "extend"}:
            if rat != "adaptive":
                raise ValueError(f"HappyWan {rtt} tasks require ratio=adaptive.")
            if rtt == "edit" and dur != -1:
                raise ValueError("HappyWan edit tasks require duration=-1.")
        out_fmt = (output_format or "mp4").strip().lower()
        if out_fmt not in {"mp4", "mov"}:
            raise ValueError("output_format must be mp4 or mov.")
        return {
            "reference_task_type": rtt,
            "resolution": res,
            "ratio": rat,
            "duration": dur,
            "audio": bool(audio),
            "watermark": bool(watermark),
            "output_format": out_fmt,
            "return_last_frame": bool(return_last_frame),
        }

    def _build_media(
        self,
        *,
        image: Optional[ImageInput] = None,
        last_frame: Optional[ImageInput] = None,
        reference_images: Optional[Sequence[ImageInput]] = None,
        reference_videos: Optional[Sequence[MediaInput]] = None,
        reference_audios: Optional[Sequence[MediaInput]] = None,
    ) -> List[Dict[str, str]]:
        media: List[Dict[str, str]] = []
        if image is not None:
            media.append(
                {"type": "first_frame", "url": self._prepare_image_uri(image)}
            )
        if last_frame is not None:
            media.append(
                {"type": "last_frame", "url": self._prepare_image_uri(last_frame)}
            )
        refs = list(reference_images or [])
        ref_v = list(reference_videos or [])
        ref_a = list(reference_audios or [])
        if refs or ref_v or ref_a:
            frame_types = {m["type"] for m in media}
            if frame_types & {"first_frame", "last_frame"}:
                raise ValueError(
                    "HappyWan cannot combine first/last-frame images with "
                    "reference_image/reference_video/reference_audio."
                )
        if len(refs) > MAX_REFERENCE_IMAGES:
            raise ValueError(f"At most {MAX_REFERENCE_IMAGES} reference images.")
        if len(ref_v) > MAX_REFERENCE_VIDEOS:
            raise ValueError(f"At most {MAX_REFERENCE_VIDEOS} reference videos.")
        if len(ref_a) > MAX_REFERENCE_AUDIOS:
            raise ValueError(f"At most {MAX_REFERENCE_AUDIOS} reference audio clips.")
        for img in refs:
            media.append(
                {"type": "reference_image", "url": self._prepare_image_uri(img)}
            )
        for vid in ref_v:
            media.append(
                {"type": "reference_video", "url": self._media_to_uri(vid, "video")}
            )
        for aud in ref_a:
            media.append(
                {"type": "reference_audio", "url": self._media_to_uri(aud, "audio")}
            )
        if ref_a and not (refs or ref_v):
            raise ValueError(
                "Reference audio requires at least one reference image or video."
            )
        return media

    def _generate(
        self,
        *,
        prompt: Optional[str],
        model: Optional[str] = None,
        image: Optional[ImageInput] = None,
        last_frame: Optional[ImageInput] = None,
        reference_images: Optional[Sequence[ImageInput]] = None,
        reference_videos: Optional[Sequence[MediaInput]] = None,
        reference_audios: Optional[Sequence[MediaInput]] = None,
        reference_task_type: str = "auto",
        duration: int = -1,
        resolution: str = "1080P",
        ratio: str = "adaptive",
        audio: bool = True,
        watermark: bool = False,
        output_format: str = "mp4",
        return_last_frame: bool = False,
    ) -> bytes:
        resolved = self._resolve_happywan_model(model) if model else self.model
        media = self._build_media(
            image=image,
            last_frame=last_frame,
            reference_images=reference_images,
            reference_videos=reference_videos,
            reference_audios=reference_audios,
        )
        rtt = (reference_task_type or "auto").strip().lower()
        has_refs = any(
            m["type"] in {"reference_image", "reference_video", "reference_audio"}
            for m in media
        )
        if rtt == "auto" and has_refs:
            rtt = "reference"
        if rtt == "extend" and not any(m["type"] == "reference_video" for m in media):
            raise ValueError("HappyWan extend requires at least one reference video.")
        if rtt == "edit" and not any(m["type"] == "reference_video" for m in media):
            raise ValueError("HappyWan edit requires at least one reference video.")

        if not (prompt or "").strip() and not media:
            raise ValueError("HappyWan requires a prompt and/or media input.")

        input_obj: Dict[str, Any] = {}
        if prompt and prompt.strip():
            input_obj["prompt"] = prompt.strip()
        if media:
            input_obj["media"] = media

        payload: Dict[str, Any] = {
            "model": resolved,
            "input": input_obj,
            "parameters": self._happywan_parameters(
                reference_task_type=rtt,
                duration=duration,
                resolution=resolution,
                ratio=ratio,
                audio=audio,
                watermark=watermark,
                output_format=output_format,
                return_last_frame=return_last_frame,
            ),
        }
        task_id = self._submit(payload)
        return self._download(self._poll(task_id))

    def generate_text_to_video(
        self,
        prompt: Optional[str] = None,
        model: Optional[str] = None,
        image: Optional[ImageInput] = None,
        last_frame: Optional[ImageInput] = None,
        reference_images: Optional[Sequence[ImageInput]] = None,
        reference_videos: Optional[Sequence[MediaInput]] = None,
        reference_audios: Optional[Sequence[MediaInput]] = None,
        reference_task_type: str = "auto",
        duration: int = -1,
        resolution: str = "1080P",
        ratio: str = "adaptive",
        audio: bool = True,
        watermark: bool = False,
        output_format: str = "mp4",
        return_last_frame: bool = False,
        **kwargs: Any,
    ) -> bytes:
        if kwargs:
            raise TypeError(f"Unexpected keyword arguments: {sorted(kwargs)}")
        return self._generate(
            prompt=prompt,
            model=model,
            image=image,
            last_frame=last_frame,
            reference_images=reference_images,
            reference_videos=reference_videos,
            reference_audios=reference_audios,
            reference_task_type=reference_task_type,
            duration=duration,
            resolution=resolution,
            ratio=ratio,
            audio=audio,
            watermark=watermark,
            output_format=output_format,
            return_last_frame=return_last_frame,
        )

    def generate_image_to_video(
        self,
        image: ImageInput,
        prompt: Optional[str] = None,
        model: Optional[str] = None,
        last_frame: Optional[ImageInput] = None,
        reference_images: Optional[Sequence[ImageInput]] = None,
        reference_videos: Optional[Sequence[MediaInput]] = None,
        reference_audios: Optional[Sequence[MediaInput]] = None,
        reference_task_type: str = "auto",
        duration: int = -1,
        resolution: str = "1080P",
        ratio: str = "adaptive",
        audio: bool = True,
        watermark: bool = False,
        output_format: str = "mp4",
        return_last_frame: bool = False,
        **kwargs: Any,
    ) -> bytes:
        if kwargs:
            raise TypeError(f"Unexpected keyword arguments: {sorted(kwargs)}")
        return self._generate(
            prompt=prompt,
            model=model,
            image=image,
            last_frame=last_frame,
            reference_images=reference_images,
            reference_videos=reference_videos,
            reference_audios=reference_audios,
            reference_task_type=reference_task_type,
            duration=duration,
            resolution=resolution,
            ratio=ratio,
            audio=audio,
            watermark=watermark,
            output_format=output_format,
            return_last_frame=return_last_frame,
        )