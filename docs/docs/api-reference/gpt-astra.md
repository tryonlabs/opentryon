---
sidebar_position: 29
title: GPT-6.3 Astra Understanding
description: Multimodal understanding with OpenAI GPT-6.3 Astra via the opentryon GPTAstraUnderstandAdapter.
keywords:
  - GPT-6.3 Astra
  - gpt-6.3-astra
  - OpenAI
  - multimodal understanding
  - reasoning
---

# GPT-6.3 Astra Understanding

[GPT-6.3 Astra](https://platform.openai.com/docs/models/gpt-6.3-astra) (`gpt-6.3-astra`) is OpenAI's flagship reasoning model for multimodal understanding: text, images, audio, and video in, text out. OpenTryOn routes it through the first-party **Responses API** (`GPTAstraUnderstandAdapter`, `openai` SDK).

Fashion workflows: QC over generated lookbook stills, transcribing showroom narration, summarising runway clips, and long-form merchandising briefs with `--reasoning-effort` or `--persistent-reasoning`.

| Property | Value |
|---|---|
| Model id | `gpt-6.3-astra` |
| Input / output | Text, image, audio, video in → text out |
| Context / max output | ~1.05M tokens / 128K tokens (`--max-output-tokens` up to 131072) |
| Reasoning | `low`, `medium`, `high`, `xhigh`, `max`; optional 24h persistent mode |

## Authentication

```bash
export OPENAI_API_KEY="sk-..."
```

Same key as `gpt-image`, `gpt-image-2.6`, and legacy Sora adapters.

## CLI

```bash
opentryon understand --model gpt-6.3-astra \
  --image lookbook.jpg --prompt "List fabrics and silhouettes."

opentryon understand --model gpt-6.3-astra \
  --video runway.mp4 --prompt "Summarise the color story." --reasoning-effort high

opentryon understand --model gpt-6.3-astra \
  --audio voice_note.m4a --prompt "Turn this into bullet merchandising notes."
```

| Flag | Notes |
|---|---|
| `--image`, `-i` | One or more images (path or URL) |
| `--video` | Path or URL (uploaded to the Files API server-side) |
| `--audio` | Local audio paths only (Responses API does not accept remote audio URLs) |
| `--prompt`, `-p` | Instruction or question |
| `--system` | Optional system instructions |
| `--reasoning-effort` | `low` … `max` (omit when using persistent reasoning) |
| `--persistent-reasoning` | 24h persistent reasoning experiment |
| `--max-output-tokens` | Default 4096; up to 131072 |

## Python

```python
from tryon.api.openAI import GPTAstraUnderstandAdapter

adapter = GPTAstraUnderstandAdapter()
result = adapter.understand(
    image="garment.jpg",
    prompt="Describe the outfit.",
    reasoning_effort="medium",
)
print(result["text"], result.get("reasoning"))
```

## Notes

- MCP tool: `understand_gpt_6_3_astra` (generated from the registry).
- Planner: `gpt 6.3 astra` / `gpt astra` pin this model. Fast Anthropic QC: [`claude-haiku-5-5`](claude). Fast Google multimodal: [`gemini-3.8-flash`](gemini-3-8).