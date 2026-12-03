---
sidebar_position: 5
title: FLUX 3.1 Image
description: Generate and edit images with Black Forest Labs FLUX 3.1 Image — quality/fast modes, up to 16MP, masks, and bounding boxes.
keywords:
  - FLUX 3.1
  - FLUX 3.1 Image
  - image generation
  - image editing
  - BFL AI
  - bounding boxes
---

# FLUX 3.1 Image

[FLUX 3.1 Image](https://docs.bfl.ml/flux_3_1/flux31_image_overview) is Black Forest Labs' GA still-image endpoint (3 Dec 2026): one API handles text-to-image, edits, multi-reference composition (up to **10** images), painted **masks**, and structured **`bounding_boxes`**. OpenTryOn exposes it as **`flux3-1-image`** on the `generate` and `edit` services (same adapter class, same `BFL_API_KEY`). For the prior 3.0 endpoint, see **[FLUX 3 Image](flux3-image)** (`flux3-image`).

## Prerequisites

```bash
BFL_API_KEY=your_bfl_api_key
```

Sign up and create a key in the [BFL dashboard](https://docs.bfl.ml/).

## CLI

```bash
# Text-to-image (quality mode, 2k tier)
opentryon generate --model flux3-1-image \
  --prompt "Editorial fashion still, soft window light" \
  --aspect-ratio 3:4 --resolution 2k --generation-mode quality

# Fast mode with grounding
opentryon generate --model flux3-1-image \
  --prompt "The Elbphilharmonie at blue hour" \
  --aspect-ratio 16:9 --generation-mode fast --grounding force

# Edit with mask
opentryon edit --model flux3-1-image \
  --image data/wall.jpg \
  --mask data/wall-mask.png \
  --prompt "Paint a geometric mural inside the white mask region"

# Dry-run (no API call)
opentryon generate --model flux3-1-image --prompt "test" --dry-run
```

### Notable flags

| Flag | Default | Notes |
| --- | --- | --- |
| `--generation-mode` | `quality` | `quality` or `fast` |
| `--aspect-ratio` | `auto` | Includes `match_first_image` with edits |
| `--resolution` | `auto` | `1MP`–`16MP`, `1k`/`2k`/`4k`, `hd`/`fhd`/`qhd`/`uhd`, `match_first_image`, `auto` |
| `--grounding` | `off` | `off`, `auto`, or `force` (web/image lookup) |
| `--safety-tolerance` | `2` | `0` (strictest) through `7` |
| `--bounding-boxes` | — | JSON array or path to a JSON file (up to 32 boxes) |
| `--mask` | — | **Edit only** — black/white mask for local edits |
| `--width` / `--height` | — | Exact pixels (250k–16.8MP total); overrides aspect/resolution |
| `--reference-images` | — | **Edit only** — extra refs beyond `--image` (10 total) |

See BFL tutorials for [edits](https://docs.bfl.ml/flux_3_1/flux31_image_edit), [bounding boxes](https://docs.bfl.ml/flux_3_1/flux31_image_bounding_boxes), and the [API reference](https://docs.bfl.ml/api-reference/utility/generate-an-image-with-flux-3-1).

## Python

```python
from tryon.api import Flux31ImageAdapter

adapter = Flux31ImageAdapter()

images = adapter.generate_text_to_image(
    prompt="Minimal product photo on warm stone",
    aspect_ratio="16:9",
    resolution="2k",
    mode="quality",
)

images[0].save("outputs/flux31_t2i.jpeg")

edited = adapter.generate_image_edit(
    prompt="Replace the background with a runway set",
    input_image="data/model-1.jpg",
    resolution="match_first_image",
    aspect_ratio="match_first_image",
)
edited[0].save("outputs/flux31_edit.jpeg")
```

## MCP

After registry changes, restart the MCP server. Tools are generated from the registry:

- `generate_flux3_1_image`
- `edit_flux3_1_image`

Unlock with `BFL_API_KEY` (same provider bucket as FLUX.2 and FLUX 3 Image).

## Related

- **[FLUX 3 Image](flux3-image)** — prior `flux-3-image` endpoint
- **[FLUX 3 Image Klein](flux3-image-klein)** — distilled faster sibling