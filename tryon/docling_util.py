"""
Helpers for IBM Granite Docling V2 (DocLang markup + docling-core export).

Granite Docling emits DocLang XML-like markup. ``docling-core`` deserializes it into
a ``DoclingDocument`` for Markdown / HTML / JSON export. Fashion fit: tech packs,
size charts, care-label scans, supplier invoices, and PDP spec PDFs.
"""

from __future__ import annotations

from typing import Any, Dict, List, Sequence


def export_doclang(doclang: str, export_format: str = "markdown") -> Dict[str, str]:
    """Convert raw DocLang to the requested export. ``doclang`` returns the string unchanged."""
    fmt = (export_format or "markdown").strip().lower()
    raw = doclang or ""
    if fmt == "doclang":
        return {"doclang": raw, "markdown": "", "html": "", "json": ""}
    try:
        from docling_core.transforms.deserializer.doclang import DocLangDocDeserializer
    except ImportError as exc:
        raise ImportError(
            'Granite Docling export needs docling-core: pip install "docling-core>=2.0.0"'
        ) from exc
    document = DocLangDocDeserializer().deserialize_str(raw)
    out: Dict[str, str] = {"doclang": raw, "markdown": "", "html": "", "json": ""}
    if fmt in {"markdown", "md"}:
        out["markdown"] = document.export_to_markdown() or ""
    elif fmt == "html":
        out["html"] = document.export_to_html() or ""
    elif fmt == "json":
        import json

        out["json"] = json.dumps(document.export_to_dict(), ensure_ascii=False)
    else:
        raise ValueError(f"export_format must be markdown, html, json, or doclang (got {export_format!r}).")
    return out


def package_docling_pages(
    model: str,
    endpoint: str,
    prompt: str,
    export_format: str,
    page_results: Sequence[Dict[str, str]],
) -> Dict[str, Any]:
    """Assemble a ``parse`` payload from per-page DocLang / exports."""
    pages: List[Dict[str, Any]] = []
    markdown_parts: List[str] = []
    for index, item in enumerate(page_results, start=1):
        md = item.get("markdown") or ""
        if md:
            markdown_parts.append(md)
        pages.append({
            "page": index,
            "markdown": md,
            "doclang": item.get("doclang") or "",
            "html": item.get("html") or "",
            "json": item.get("json") or "",
            "blocks": [],
        })
    return {
        "model": model,
        "endpoint": endpoint,
        "prompt": prompt,
        "export_format": export_format,
        "page_count": len(pages),
        "markdown": "\n\n".join(p for p in markdown_parts if p),
        "doclang": "\n".join(p["doclang"] for p in pages if p.get("doclang")),
        "pages": pages,
        "blocks": [],
    }