---
sidebar_position: 8
title: Pixelcut Virtual Try-On
description: Person + garment try-on via Pixelcut developer API (beta).
keywords:
  - Pixelcut
  - virtual try-on
  - VTON
  - e-commerce
---

# Pixelcut Virtual Try-On

[Pixelcut Try-On](https://www.pixelcut.ai/api/try-on) is a hosted shopper try-on API (`POST /v1/try-on`, beta). OpenTryOn registers it as **`pixelcut-vton`** on the `vton` service. Pricing is credit-based (~10 credits ≈ $0.10/image per Pixelcut’s product page).

Pixelcut does **not** publish open try-on weights. For **local** Path B VTON in OpenTryOn, use **`leffa`** (MIT code) or **`catvton`** (CC BY-NC-SA — not commercial D2C).

## Prerequisites

```bash
PIXELCUT_API_KEY=sk_...
# Optional override:
# PIXELCUT_BASE_URL=https://api.developer.pixelcut.ai
```

Create a key at [Pixelcut developer settings](https://www.pixelcut.ai/developer-settings).

## CLI

```bash
# Local files (multipart upload)
opentryon vton --model pixelcut-vton \
  --person-image data/model-1.jpg \
  --garment-image data/garment.png

# Public URLs (JSON)
opentryon vton --model pixelcut-vton \
  --person-image https://cdn.example.com/model.jpg \
  --garment-image https://cdn.example.com/sku.jpg \
  --remove-background

opentryon vton --model pixelcut-vton \
  --person-image data/model-1.jpg \
  --garment-image data/garment.png \
  --dry-run
```

### Flags

| Flag | Default | Notes |
| --- | --- | --- |
| `--garment-mode` | `auto` | `auto`, `full`, `upper`, `lower` (upstream deprecating manual modes) |
| `--no-preprocess-garment` | preprocess on | Skip garment bg removal when flat-lay is already clean |
| `--remove-background` | off | Strip scene from output |
| `--async-job` | blocking | Poll `/v1/try-on/job/{id}` instead of `wait_for_result` |

## Python

```python
from tryon.api import PixelcutVTONAdapter

adapter = PixelcutVTONAdapter()
images = adapter.generate_and_decode(
    person="data/model-1.jpg",
    garment="data/garment.png",
    preprocess_garment=True,
)
images[0].save("outputs/pixelcut_tryon.jpeg")
```

## MCP

After registry changes, restart MCP. Tool: `vton_pixelcut_vton` (unlocks with `PIXELCUT_API_KEY`).

## Related

- [Photoroom](photoroom) — shopper + catalog on-model (`photoroom-vton`, `photoroom-virtual-model`)
- [Leffa (local)](../local-models/leffa) — open-weight dedicated VTON
- [CatVTON (local)](../local-models/catvton) — lightweight SD inpainting VTON