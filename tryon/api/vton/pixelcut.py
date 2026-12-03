"""Pixelcut Virtual Try-On API (beta).

First-party ``POST /v1/try-on`` on the Pixelcut developer API. Accepts public
image URLs (JSON) or local files (multipart ``person_image`` /
``garment_image``).

Official docs:
    https://www.pixelcut.ai/docs/api-reference/try-on
    https://www.pixelcut.ai/openapi.yaml

Auth: ``X-API-Key`` header (`PIXELCUT_API_KEY`).

There is **no** Pixelcut open-weight try-on checkpoint — local inference is
not offered by the vendor. OpenTryOn already ships MIT ``leffa`` and
``catvton`` for local Path B VTON.

Example:
    >>> from tryon.api import PixelcutVTONAdapter
    >>> adapter = PixelcutVTONAdapter()
    >>> images = adapter.generate_and_decode(person="model.jpg", garment="top.png")
    >>> images[0].save("tryon.jpeg")
"""

from __future__ import annotations

import io
import os
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Union

import requests
from PIL import Image as PILImage

ImageInput = Union[str, Path, io.BytesIO, bytes, PILImage.Image]

DEFAULT_BASE_URL = "https://api.developer.pixelcut.ai"
TRY_ON_PATH = "/v1/try-on"
GARMENT_MODES = ("auto", "full", "upper", "lower")
MAX_BYTES = 25 * 1024 * 1024


class PixelcutVTONAdapter:
    """Pixelcut developer API — virtual try-on (person + garment)."""

    def __init__(
        self,
        api_key: Optional[str] = None,
        base_url: Optional[str] = None,
        timeout: float = 180.0,
        poll_interval: float = 2.0,
        max_wait: float = 600.0,
    ):
        raw = api_key or os.getenv("PIXELCUT_API_KEY")
        if not raw:
            raise ValueError(
                "Pixelcut API key is required. Set PIXELCUT_API_KEY "
                "(https://www.pixelcut.ai/developer-settings) or pass api_key."
            )
        self.api_key = raw
        self.base_url = (
            base_url or os.getenv("PIXELCUT_BASE_URL") or DEFAULT_BASE_URL
        ).rstrip("/")
        self.timeout = float(timeout)
        self.poll_interval = float(poll_interval)
        self.max_wait = float(max_wait)

    def _headers_json(self) -> Dict[str, str]:
        return {
            "X-API-Key": self.api_key,
            "Content-Type": "application/json",
            "Accept": "application/json",
        }

    def _headers_poll(self) -> Dict[str, str]:
        return {"X-API-Key": self.api_key, "Accept": "application/json"}

    def _load_bytes(self, image_input: ImageInput) -> Tuple[bytes, str, str]:
        """Return (bytes, mime, suggested_filename) for non-URL inputs."""
        if isinstance(image_input, PILImage.Image):
            return self._pil_to_jpeg_or_png(image_input)
        if isinstance(image_input, (bytes, bytearray)):
            return self._as_jpeg_or_png(bytes(image_input))
        if hasattr(image_input, "read"):
            image_input.seek(0)
            data = image_input.read()
            image_input.seek(0)
            return self._as_jpeg_or_png(data)
        if isinstance(image_input, Path):
            image_input = str(image_input)
        if isinstance(image_input, str):
            path = image_input
            with open(path, "rb") as fh:
                data = fh.read()
            if len(data) > MAX_BYTES:
                raise ValueError(
                    f"Image {path} exceeds Pixelcut try-on limit ({MAX_BYTES} bytes)"
                )
            name = os.path.basename(path) or "image.jpg"
            blob, mime, _ = self._as_jpeg_or_png(data)
            return blob, mime, name
        raise ValueError(
            "Invalid image input: must be a file path, URL, PIL Image, "
            "bytes, or file-like object."
        )

    @staticmethod
    def _pil_to_jpeg_or_png(image: PILImage.Image) -> Tuple[bytes, str, str]:
        fmt = (image.format or "PNG").upper()
        buf = io.BytesIO()
        if fmt in ("JPEG", "JPG"):
            image.convert("RGB").save(buf, format="JPEG")
            return buf.getvalue(), "image/jpeg", "image.jpg"
        image.save(buf, format="PNG")
        return buf.getvalue(), "image/png", "image.png"

    @classmethod
    def _as_jpeg_or_png(cls, data: bytes) -> Tuple[bytes, str, str]:
        if data.startswith(b"\xff\xd8"):
            return data, "image/jpeg", "image.jpg"
        if data.startswith(b"\x89PNG"):
            return data, "image/png", "image.png"
        return cls._pil_to_jpeg_or_png(PILImage.open(io.BytesIO(data)))

    def _resolve(self, image_input: ImageInput) -> Tuple[str, Any]:
        if isinstance(image_input, str) and image_input.startswith(("http://", "https://")):
            return "url", image_input
        data, mime, name = self._load_bytes(image_input)
        return "file", (name, data, mime)

    def _raise_api_error(self, response: requests.Response) -> None:
        try:
            body = response.json()
        except Exception:
            body = {"error": response.text or response.reason}
        message = body.get("error", body)
        code = body.get("error_code", "")
        detail = f"{message} ({code})" if code else str(message)
        raise ValueError(
            f"Pixelcut try-on API HTTP {response.status_code}: {detail}"
        )

    def _poll_job(self, job_id: str) -> str:
        url = f"{self.base_url}/v1/try-on/job/{job_id}"
        start = time.time()
        while True:
            if time.time() - start > self.max_wait:
                raise ValueError(f"Pixelcut try-on job {job_id} timed out")
            response = requests.get(
                url, headers=self._headers_poll(), timeout=self.timeout
            )
            if response.status_code >= 400:
                self._raise_api_error(response)
            data = response.json()
            status = (data.get("status") or "").lower()
            if status == "completed":
                result_url = data.get("result_url")
                if not result_url:
                    raise ValueError(f"Pixelcut job {job_id} completed without result_url")
                return result_url
            if status == "failed":
                err = data.get("error") or {}
                raise ValueError(
                    f"Pixelcut try-on job {job_id} failed: "
                    f"{err.get('message', err)} ({err.get('error_code', '')})"
                )
            if status in {"pending", "running", ""}:
                time.sleep(self.poll_interval)
                continue
            raise ValueError(f"Pixelcut try-on job {job_id} unknown status: {status}")

    def _download_result(self, result_url: str) -> PILImage.Image:
        response = requests.get(result_url, timeout=120)
        response.raise_for_status()
        image = PILImage.open(io.BytesIO(response.content))
        image.load()
        return image.convert("RGB")

    def generate_and_decode(
        self,
        person: ImageInput,
        garment: ImageInput,
        *,
        garment_mode: str = "auto",
        preprocess_garment: bool = True,
        remove_background: bool = False,
        wait_for_result: bool = True,
        **kwargs: Any,
    ) -> List[PILImage.Image]:
        if kwargs:
            raise TypeError(f"Unexpected keyword arguments: {', '.join(kwargs)}")
        if garment_mode not in GARMENT_MODES:
            raise ValueError(f"garment_mode must be one of {GARMENT_MODES}")

        person_kind, person_val = self._resolve(person)
        garment_kind, garment_val = self._resolve(garment)
        use_multipart = person_kind == "file" or garment_kind == "file"

        if use_multipart:
            files: Dict[str, Tuple[str, bytes, str]] = {}
            data: Dict[str, str] = {
                "garment_mode": garment_mode,
                "preprocess_garment": "true" if preprocess_garment else "false",
                "remove_background": "true" if remove_background else "false",
                "wait_for_result": "true" if wait_for_result else "false",
            }
            if person_kind == "url":
                data["person_image_url"] = person_val
            else:
                name, blob, mime = person_val
                files["person_image"] = (name, blob, mime)
            if garment_kind == "url":
                data["garment_image_url"] = garment_val
            else:
                name, blob, mime = garment_val
                files["garment_image"] = (name, blob, mime)

            response = requests.post(
                f"{self.base_url}{TRY_ON_PATH}",
                headers={"X-API-Key": self.api_key, "Accept": "application/json"},
                data=data,
                files=files or None,
                timeout=self.timeout,
            )
        else:
            payload = {
                "person_image_url": person_val,
                "garment_image_url": garment_val,
                "garment_mode": garment_mode,
                "preprocess_garment": preprocess_garment,
                "remove_background": remove_background,
                "wait_for_result": wait_for_result,
            }
            response = requests.post(
                f"{self.base_url}{TRY_ON_PATH}",
                headers=self._headers_json(),
                json=payload,
                timeout=self.timeout,
            )

        if response.status_code in (400, 401, 403, 429, 500):
            self._raise_api_error(response)
        response.raise_for_status()

        if response.status_code == 202 or not wait_for_result:
            body = response.json()
            job_id = body.get("job_id")
            if not job_id:
                raise ValueError(f"Pixelcut try-on returned no job_id: {body}")
            result_url = self._poll_job(job_id)
        else:
            body = response.json()
            result_url = body.get("result_url")
            if not result_url:
                raise ValueError(f"Pixelcut try-on returned no result_url: {body}")

        return [self._download_result(result_url)]