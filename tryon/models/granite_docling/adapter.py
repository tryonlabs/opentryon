"""
IBM Granite Docling V2 — local Transformers (Apache-2.0).

Granite Docling V2 turns a page image into DocLang markup (layout, tables, formulas,
pictures). Export to Markdown / HTML / JSON with ``docling-core``. No IBM-hosted public
parse API exists for these weights; for a served vLLM stack use ``granite-docling-v2-vllm``.

Variants:
  - ``500m`` -> ``ibm-granite/granite-docling-v2-500m`` (adaptive 64/256 vision tokens)
  - ``2b``   -> ``ibm-granite/granite-docling-v2-2b`` (default quality tier)

References:
  https://huggingface.co/ibm-granite/granite-docling-v2-2b
  https://huggingface.co/docs/transformers/model_doc/granite_docling
"""

from __future__ import annotations

import os
from typing import Any, Dict, List, Optional, Sequence, Union

from tryon.docling_util import export_doclang, package_docling_pages
from tryon.ocr import PageInput, load_pages

VARIANTS = {
    "500m": "ibm-granite/granite-docling-v2-500m",
    "2b": "ibm-granite/granite-docling-v2-2b",
}
DEFAULT_VARIANT = "2b"
DEFAULT_PROMPT = "<doclang>"
DEFAULT_MAX_NEW_TOKENS = 16384
EXPORT_CHOICES = ("markdown", "html", "json", "doclang")


class GraniteDoclingV2LocalAdapter:
    """Run Granite Docling V2 in-process (weights load on first use)."""

    def __init__(
        self,
        variant: str = DEFAULT_VARIANT,
        model_id: Optional[str] = None,
        device: Optional[str] = None,
    ):
        if variant not in VARIANTS:
            raise ValueError(f"variant must be one of {sorted(VARIANTS)} (got {variant!r}).")
        self.variant = variant
        self.model_id = model_id or os.getenv("GRANITE_DOCLING_MODEL_ID") or VARIANTS[variant]
        self.device = device
        self._model = None
        self._processor = None

    def _load(self) -> None:
        if self._model is not None:
            return
        try:
            import torch
            from transformers import AutoModelForImageTextToText, AutoProcessor
        except ImportError as exc:
            raise ImportError(
                "Granite Docling V2 needs torch and transformers>=5.23: "
                'pip install "transformers>=5.23.0" torch torchvision pillow docling-core'
            ) from exc
        kwargs: Dict[str, Any] = {"dtype": torch.bfloat16, "device_map": self.device or "auto"}
        self._model = AutoModelForImageTextToText.from_pretrained(self.model_id, **kwargs).eval()
        self._processor = AutoProcessor.from_pretrained(self.model_id)

    def _prepare_inputs(self, page, prompt: str, fine_route: bool):
        import torch

        messages = [
            {
                "role": "user",
                "content": [
                    {"type": "image", "image": page},
                    {"type": "text", "text": prompt},
                ],
            }
        ]
        template_kwargs: Dict[str, Any] = {
            "add_generation_prompt": True,
            "tokenize": True,
            "return_dict": True,
            "return_tensors": "pt",
        }
        if self.variant == "500m":
            template_kwargs["processor_kwargs"] = {"fine_route": fine_route}
        inputs = self._processor.apply_chat_template(messages, **template_kwargs)
        return inputs.to(self._model.device, dtype=torch.bfloat16)

    def _generate_doclang(self, page, prompt: str, max_new_tokens: int, fine_route: Optional[str]) -> str:
        self._load()
        if self.variant == "500m":
            if fine_route == "fine":
                inputs = self._prepare_inputs(page, prompt, fine_route=True)
            elif fine_route == "coarse":
                inputs = self._prepare_inputs(page, prompt, fine_route=False)
            else:
                inputs = self._prepare_inputs(page, prompt, fine_route=False)
                inner = getattr(self._model, "model", None)
                if inner is not None and hasattr(inner, "predict_fine_route"):
                    try:
                        if inner.predict_fine_route(inputs["pixel_values"], inputs["pixel_attention_mask"])[0]:
                            inputs = self._prepare_inputs(page, prompt, fine_route=True)
                    except Exception:
                        pass
        else:
            inputs = self._prepare_inputs(page, prompt, fine_route=False)

        import torch

        with torch.inference_mode():
            output = self._model.generate(**inputs, max_new_tokens=max_new_tokens, do_sample=False)
        start = inputs["input_ids"].shape[1]
        doclang = self._processor.decode(output[0, start:], skip_special_tokens=False)
        eos = getattr(self._processor.tokenizer, "eos_token", None) or ""
        if eos and doclang.endswith(eos):
            doclang = doclang[: -len(eos)]
        return doclang.strip()

    def parse_document(
        self,
        image: PageInput,
        prompt: str = DEFAULT_PROMPT,
        pages: Optional[Union[str, Sequence[int]]] = None,
        max_tokens: Optional[int] = None,
        export_format: str = "markdown",
        fine_route: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Parse page image(s) or a PDF via Granite Docling V2.

        Args:
            image: Image or PDF path / URL / bytes / PIL.
            prompt: DocLang task prompt (default ``<doclang>`` for full page structure).
            pages: PDF page selection, e.g. ``\"1-3,5\"``.
            max_tokens: Generation budget per page (default 16384).
            export_format: ``markdown`` (default), ``html``, ``json``, or raw ``doclang``.
            fine_route: ``500m`` only — ``auto`` (default), ``fine``, or ``coarse``.
        """
        fmt = (export_format or "markdown").strip().lower()
        if fmt not in EXPORT_CHOICES:
            raise ValueError(f"export_format must be one of {EXPORT_CHOICES}")
        if fine_route is not None and fine_route not in {"auto", "fine", "coarse"}:
            raise ValueError("fine_route must be auto, fine, or coarse.")
        if self.variant != "500m" and fine_route not in (None, "auto"):
            raise ValueError("fine_route applies only to the 500m variant.")
        limit = int(max_tokens or DEFAULT_MAX_NEW_TOKENS)
        task_prompt = (prompt or DEFAULT_PROMPT).strip() or DEFAULT_PROMPT
        page_images = load_pages(image, pages)
        self._load()
        results: List[Dict[str, str]] = []
        for page in page_images:
            doclang = self._generate_doclang(page, task_prompt, limit, fine_route)
            if fmt == "doclang":
                results.append({"doclang": doclang, "markdown": "", "html": "", "json": ""})
            else:
                results.append(export_doclang(doclang, fmt))
        return package_docling_pages(self.model_id, "local", task_prompt, fmt, results)