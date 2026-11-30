"""
Granite Docling V2 — client for an OpenAI-compatible vLLM server you run.

IBM publishes no hosted parse API for Granite Docling V2. Serve weights locally, e.g.::

    vllm serve ibm-granite/granite-docling-v2-2b --trust-remote-code

Each page is a ``/v1/chat/completions`` call with prompt ``<doclang>`` and the page image.
Decode on the server should keep special tokens (DocLang markup).

Env:
  GRANITE_DOCLING_BASE_URL (default http://127.0.0.1:8000/v1)
  GRANITE_DOCLING_MODEL    (default ibm-granite/granite-docling-v2-2b)
  GRANITE_DOCLING_API_KEY  (optional)

In-process Transformers: :class:`tryon.models.granite_docling.GraniteDoclingV2LocalAdapter`.
"""

from __future__ import annotations

import base64
import io
import os
from typing import Any, Dict, List, Optional, Sequence, Union

from tryon.docling_util import export_doclang, package_docling_pages
from tryon.ocr import PageInput, load_pages

try:
    from openai import OpenAI

    _OPENAI_AVAILABLE = True
except ImportError:
    _OPENAI_AVAILABLE = False
    OpenAI = None

DEFAULT_BASE_URL = "http://127.0.0.1:8000/v1"
DEFAULT_MODEL = "ibm-granite/granite-docling-v2-2b"
DEFAULT_PROMPT = "<doclang>"
DEFAULT_MAX_TOKENS = 16384
EXPORT_CHOICES = ("markdown", "html", "json", "doclang")


class GraniteDoclingV2ServerAdapter:
    """OpenAI-compatible client for a Granite Docling V2 vLLM server."""

    def __init__(self, base_url: Optional[str] = None, model: Optional[str] = None, api_key: Optional[str] = None):
        if not _OPENAI_AVAILABLE:
            raise ImportError("OpenAI SDK required. Install: pip install openai")
        self.base_url = (base_url or os.getenv("GRANITE_DOCLING_BASE_URL") or DEFAULT_BASE_URL).rstrip("/")
        self.model = model or os.getenv("GRANITE_DOCLING_MODEL") or DEFAULT_MODEL
        self.api_key = api_key or os.getenv("GRANITE_DOCLING_API_KEY") or "EMPTY"
        self.client = OpenAI(api_key=self.api_key, base_url=self.base_url)

    @staticmethod
    def _data_url(page) -> str:
        buf = io.BytesIO()
        page.save(buf, format="PNG")
        return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode("ascii")

    def parse_document(
        self,
        image: PageInput,
        prompt: str = DEFAULT_PROMPT,
        pages: Optional[Union[str, Sequence[int]]] = None,
        max_tokens: Optional[int] = None,
        export_format: str = "markdown",
    ) -> Dict[str, Any]:
        """Parse via your vLLM server (see module docstring)."""
        fmt = (export_format or "markdown").strip().lower()
        if fmt not in EXPORT_CHOICES:
            raise ValueError(f"export_format must be one of {EXPORT_CHOICES}")
        limit = int(max_tokens or DEFAULT_MAX_TOKENS)
        task_prompt = (prompt or DEFAULT_PROMPT).strip() or DEFAULT_PROMPT
        results: List[Dict[str, str]] = []
        for page in load_pages(image, pages):
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[{
                    "role": "user",
                    "content": [
                        {"type": "image_url", "image_url": {"url": self._data_url(page)}},
                        {"type": "text", "text": task_prompt},
                    ],
                }],
                max_tokens=limit,
                temperature=0.0,
            )
            doclang = (response.choices[0].message.content or "").strip()
            if fmt == "doclang":
                results.append({"doclang": doclang, "markdown": "", "html": "", "json": ""})
            else:
                results.append(export_doclang(doclang, fmt))
        return package_docling_pages(self.model, "server", task_prompt, fmt, results)