---
title: Magi-2 Preview (Sand.ai)
description: Sand.ai Magi-2 hosted audio-video generation API
---

# Magi-2 Preview (Sand.ai)

**Registry id:** `magi-2-preview` · **Service:** `video-generate` · **Output:** MP4 with muxed audio (unless `--no-audio`)

Sand.ai's [Magi-2](https://platform.sand.ai/docs/create-generation/) API generates **1080p** video with **synchronized audio** from a text prompt (and optional reference image). This is the first-party hosted path for the MAGI-2 family; the open **MAGI-2 Preview** research weights (`sand-ai/MAGI-2-preview`, ~307 GB, eight Hopper GPUs) are not wired in the registry.

| | |
|---|---|
| Auth | `SAND_API_KEY` ([Open Platform Console](https://platform.sand.ai)) |
| API model id | `magi-2` (default `--model-version`) |
| Duration | 4–30 seconds (integer) |
| Aspect ratios | `21:9`, `16:9`, `4:3`, `1:1`, `3:4`, `9:16` |
| Resolution | `1080p` only |

## CLI

```bash
export SAND_API_KEY=...

# Text-to-video with native audio (default)
opentryon video-generate --model magi-2-preview \
  --prompt "Slow dolly on a model; soft studio ambience and faint heels on marble." \
  --duration 6 --aspect-ratio 16:9

# Image-to-video (reference frame uploaded via POST /v1/assets)
opentryon video-generate --model magi-2-preview \
  --prompt "Gentle wind moves the fabric; quiet room tone." \
  --image hero_frame.png --enhance-prompt

# Silent clip
opentryon video-generate --model magi-2-preview --prompt "Product spin" --no-audio
```

## Behaviour

1. **Create** — `POST https://api.sand.ai/v2/generations` → generation id (`202 Accepted`).
2. **Poll** — `GET /v2/generations/{id}` every ~10s until `succeeded` / `failed` / `canceled`.
3. **Download** — fetch `output.videoUrl` (no API key on download; URLs expire ~60 minutes).

I2V uploads stills with `POST /v1/assets`, then references `assetId` in `parts`.

## Related

- Joint audio-video peer: [Seedance](seedance-seedream.md), [MiniMax H3](hailuo.md)
- Open-weight doc parsing: [Granite Docling V2](../local-models/granite-docling-v2.md)