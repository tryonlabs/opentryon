"""
Fal Recast Pro — video person replacement (third-party hoster).

Replaces one or more people in a source clip with identities from reference
photos while preserving motion, camera, cuts, and audio.

Docs: https://fal.ai/models/fal-ai/recast-pro/api
Queue: https://queue.fal.run/fal-ai/recast-pro

Env: FAL_KEY (alias FAL_API_KEY), optional FAL_QUEUE_BASE_URL
"""

from __future__ import annotations

import base64
import io
import os
import time
from typing import Any, Dict, List, Optional, Sequence, Union

import requests
from PIL import Image

from .h3_max_adapter import DEFAULT_QUEUE_URL, ImageLike, MediaLike

RECAST_ENDPOINT = "fal-ai/recast-pro"
RESOLUTIONS = ("480p", "720p", "1080p")
MAX_REFERENCE_IMAGES = 10


class FalRecastProAdapter:
    """Fal-hosted Recast Pro video-to-video person replacement."""

    def __init__(
        self,
        api_key: Optional[str] = None,
        queue_url: Optional[str] = None,
        poll_interval: float = 2.0,
        timeout: float = 1200.0,
    ):
        self.api_key = api_key or os.getenv("FAL_KEY") or os.getenv("FAL_API_KEY")
        if not self.api_key:
            raise ValueError(
                "Fal API key is required. Set FAL_KEY "
                "(https://fal.ai/dashboard/keys). FAL_API_KEY is an alias."
            )
        self.queue_url = (
            queue_url or os.getenv("FAL_QUEUE_BASE_URL") or DEFAULT_QUEUE_URL
        ).rstrip("/")
        self.poll_interval = float(poll_interval)
        self.timeout = float(timeout)

    def _headers(self) -> Dict[str, str]:
        return {
            "Authorization": f"Key {self.api_key}",
            "Content-Type": "application/json",
        }

    @staticmethod
    def _raise_http(resp: requests.Response, context: str) -> None:
        if resp.status_code < 400:
            return
        try:
            data = resp.json()
        except Exception:
            raise RuntimeError(
                f"Fal Recast Pro {context} failed ({resp.status_code}): {resp.text}"
            ) from None
        detail = data.get("detail") or data.get("error") or data
        raise RuntimeError(
            f"Fal Recast Pro {context} failed ({resp.status_code}): {detail}"
        )

    def _prepare_image_uri(self, image: ImageLike) -> str:
        if isinstance(image, str):
            if image.startswith(("http://", "https://", "data:")):
                return image
            if os.path.exists(image):
                with open(image, "rb") as f:
                    raw = f.read()
                b64 = base64.b64encode(raw).decode("ascii")
                ext = os.path.splitext(image)[1].lower()
                mime = {
                    ".jpg": "image/jpeg",
                    ".jpeg": "image/jpeg",
                    ".png": "image/png",
                    ".webp": "image/webp",
                }.get(ext, "image/jpeg")
                return f"data:{mime};base64,{b64}"
            raise ValueError(f"Image path does not exist: {image}")
        if isinstance(image, Image.Image):
            buf = io.BytesIO()
            image.convert("RGB").save(buf, format="JPEG", quality=95)
            b64 = base64.b64encode(buf.getvalue()).decode("ascii")
            return f"data:image/jpeg;base64,{b64}"
        if isinstance(image, (bytes, bytearray)):
            b64 = base64.b64encode(bytes(image)).decode("ascii")
            return f"data:image/jpeg;base64,{b64}"
        if hasattr(image, "read"):
            image.seek(0)
            b64 = base64.b64encode(image.read()).decode("ascii")
            return f"data:image/jpeg;base64,{b64}"
        raise ValueError("Unsupported image input for Fal Recast Pro.")

    def _prepare_video_uri(self, video: MediaLike) -> str:
        if isinstance(video, str):
            if video.startswith(("http://", "https://", "data:")):
                return video
            if os.path.exists(video):
                with open(video, "rb") as f:
                    raw = f.read()
                b64 = base64.b64encode(raw).decode("ascii")
                ext = os.path.splitext(video)[1].lower()
                mime = {".mov": "video/quicktime", ".webm": "video/webm"}.get(
                    ext, "video/mp4"
                )
                return f"data:{mime};base64,{b64}"
            raise ValueError(f"Video path does not exist: {video}")
        if isinstance(video, (bytes, bytearray)):
            b64 = base64.b64encode(bytes(video)).decode("ascii")
            return f"data:video/mp4;base64,{b64}"
        if hasattr(video, "read"):
            video.seek(0)
            b64 = base64.b64encode(video.read()).decode("ascii")
            return f"data:video/mp4;base64,{b64}"
        raise ValueError("Unsupported video input for Fal Recast Pro.")

    @staticmethod
    def _as_image_list(
        value: Union[ImageLike, Sequence[ImageLike]],
    ) -> List[ImageLike]:
        if isinstance(value, (bytes, bytearray, str)) and not isinstance(value, Sequence):
            return [value]  # type: ignore[list-item]
        if isinstance(value, Sequence) and not isinstance(value, (str, bytes, bytearray)):
            return list(value)
        return [value]  # type: ignore[list-item]

    def _submit(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        url = f"{self.queue_url}/{RECAST_ENDPOINT}"
        resp = requests.post(url, headers=self._headers(), json=payload, timeout=120)
        self._raise_http(resp, "submit")
        data = resp.json()
        if not data.get("request_id"):
            raise RuntimeError(f"Fal Recast Pro submit missing request_id: {data}")
        return data

    def _poll(self, submitted: Dict[str, Any]) -> Dict[str, Any]:
        request_id = submitted["request_id"]
        status_url = submitted.get("status_url") or (
            f"{self.queue_url}/{RECAST_ENDPOINT}/requests/{request_id}/status"
        )
        deadline = time.time() + self.timeout
        while time.time() < deadline:
            resp = requests.get(
                status_url, headers=self._headers(), timeout=60, params={"logs": 0}
            )
            self._raise_http(resp, "poll")
            body = resp.json()
            status = (body.get("status") or "").upper()
            if status == "COMPLETED":
                return body
            if status in {"FAILED", "ERROR", "CANCELLED", "CANCELED"}:
                raise RuntimeError(
                    f"Fal Recast Pro task {request_id} {status.lower()}: "
                    f"{body.get('error') or body}"
                )
            time.sleep(self.poll_interval)
        raise TimeoutError(
            f"Fal Recast Pro task {request_id} timed out after {self.timeout}s"
        )

    def _download(self, submitted: Dict[str, Any], polled: Dict[str, Any]) -> bytes:
        request_id = submitted["request_id"]
        result_url = (
            submitted.get("response_url")
            or polled.get("response_url")
            or f"{self.queue_url}/{RECAST_ENDPOINT}/requests/{request_id}"
        )
        resp = requests.get(result_url, headers=self._headers(), timeout=120)
        self._raise_http(resp, "result")
        data = resp.json()
        video = data.get("video") or {}
        download_url = video.get("url") if isinstance(video, dict) else None
        if not download_url:
            raise RuntimeError(f"Fal Recast Pro result missing video.url: {data}")
        video_resp = requests.get(download_url, stream=True, timeout=300)
        if video_resp.status_code != 200:
            raise RuntimeError(
                f"Fal Recast Pro video download failed ({video_resp.status_code})"
            )
        return video_resp.content

    def _run(self, payload: Dict[str, Any]) -> bytes:
        submitted = self._submit(payload)
        polled = self._poll(submitted)
        return self._download(submitted, polled)

    def generate_video_recast(
        self,
        video: MediaLike,
        reference_images: Union[ImageLike, Sequence[ImageLike]],
        *,
        prompt: Optional[str] = None,
        keep_original_outfit: bool = False,
        resolution: str = "720p",
        enable_safety_checker: bool = True,
        **kwargs: Any,
    ) -> bytes:
        if kwargs:
            raise TypeError(f"Unexpected keyword arguments: {', '.join(kwargs)}")
        refs = self._as_image_list(reference_images)
        if not refs:
            raise ValueError("At least one reference image is required.")
        if len(refs) > MAX_REFERENCE_IMAGES:
            raise ValueError(
                f"At most {MAX_REFERENCE_IMAGES} reference images are supported."
            )
        res = (resolution or "720p").strip().lower()
        if res not in RESOLUTIONS:
            raise ValueError(f"resolution must be one of {RESOLUTIONS} (got {res!r})")

        payload: Dict[str, Any] = {
            "video_url": self._prepare_video_uri(video),
            "reference_image_urls": [self._prepare_image_uri(img) for img in refs],
            "keep_original_outfit": bool(keep_original_outfit),
            "resolution": res,
            "enable_safety_checker": bool(enable_safety_checker),
        }
        if prompt:
            payload["prompt"] = prompt.strip()
        return self._run(payload)