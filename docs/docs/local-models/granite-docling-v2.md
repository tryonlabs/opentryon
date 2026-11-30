---
title: Granite Docling V2
description: IBM Granite Docling V2 open-weight document parsing (DocLang → Markdown)
---

# Granite Docling V2 (local)

[IBM Granite Docling V2](https://huggingface.co/ibm-granite/granite-docling-v2-2b) converts a **page image** into **DocLang** markup: reading order, bounding boxes, tables, formulas, code, and picture text. Export to **Markdown**, **HTML**, or **JSON** with [`docling-core`](https://pypi.org/project/docling-core/). Apache-2.0 weights — no IBM-hosted public parse API; use in-process Transformers or your own vLLM server.

Fashion fit: size charts, tech packs, care-label scans, supplier invoices, and PDP spec PDFs (strong multilingual and table structure vs plain OCR).

| Registry id | Path | Hardware |
|---|---|---|
| `granite-docling-v2-local` | Hugging Face Transformers in-process | CUDA GPU recommended; 500M or 2B |
| `granite-docling-v2-vllm` | OpenAI-compatible client | Your vLLM server |

## CLI

```bash
# Full page structure -> Markdown (default)
opentryon parse --model granite-docling-v2-local --image tech_pack.pdf --pages 1-2

# Raw DocLang + smaller 500M model with coarse vision route
opentryon parse --model granite-docling-v2-local --image page.png --variant 500m \
  --fine-route coarse --export-format doclang

# vLLM server you run
vllm serve ibm-granite/granite-docling-v2-2b --trust-remote-code
opentryon parse --model granite-docling-v2-vllm --image invoice.pdf --export-format html
```

### Flags

| Flag | Notes |
|---|---|
| `--prompt` | Default `<doclang>` (full page). Model card lists task-specific prompts (tables-only, etc.). |
| `--export-format` | `markdown` (default), `html`, `json`, or raw `doclang` |
| `--max-tokens` | Per-page generation budget (default **16384** — DocLang pages are long) |
| `--pages` | PDF page selection, e.g. `1-3,5` |
| `--variant`, `--model-id`, `--device` | `granite-docling-v2-local` only (`2b` default, `500m` with `--fine-route auto\|fine\|coarse`) |
| `--base-url`, `--served-model` | `granite-docling-v2-vllm` (`GRANITE_DOCLING_BASE_URL`, `GRANITE_DOCLING_MODEL`) |

## Dependencies

```bash
pip install "transformers>=5.23.0" torch torchvision pillow docling-core
```

Granite Docling needs **Transformers ≥ 5.23** (GraniteDocling classes). That is newer than the shared `opentryon[local]` pin — use a dedicated env if loading fails. PDF input uses the same `pypdfium2` path as [LightOnOCR-3](./lightonocr.md).

## Output shape

JSON result includes `markdown`, `doclang`, `pages[]` (per-page exports), and `export_format`. Unlike LightOnOCR grounding blocks, layout boxes live inside DocLang; deserialize with `docling-core` for structured access.

## Related

- NVIDIA hosted alternative: [Nemotron Parse](../api-reference/nemotron-parse.md)
- Fast OCR markdown: [LightOnOCR-3](./lightonocr.md)