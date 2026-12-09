---
sidebar_position: 25
title: Recast Pro (Fal)
description: Fal-hosted Recast Pro video person replacement — swap identities in a clip using reference photos while preserving motion and audio.
keywords:
  - Fal
  - Recast Pro
  - video person replacement
  - virtual casting
  - third-party
---

# Recast Pro (Fal)

[Fal Recast Pro](https://fal.ai/models/fal-ai/recast-pro/api) is a **third-party hosted** video-to-video model that replaces one or more people in a source clip with identities from reference photos. Motion, camera work, cuts, and audio stay aligned with the source; there is no separate first-party Recast API in OpenTryOn.

Registry id: **`fal-recast-pro`** (`FalRecastProAdapter.generate_video_recast`). Same **`FAL_KEY`** as `fal-h3-max`.

| CLI model | Host | Use case | Key |
|---|---|---|---|
| `fal-recast-pro` | Fal queue `fal-ai/recast-pro` | Video person replacement (5–45s clip) | `FAL_KEY` |
| `fal-h3-max` | Fal queue | T2V / I2V / R2V | `FAL_KEY` |

## Environment

```bash
export FAL_KEY=...          # https://fal.ai/dashboard/keys
# export FAL_API_KEY=...    # alias
```

## CLI

```bash
opentryon video-generate --model fal-recast-pro \
  --video runway.mp4 \
  --reference-images model_a.jpg model_b.jpg \
  --prompt "Replace the model with @Image1 and @Image2" \
  --resolution 720p
```

- **`--video`**: Source clip (local path, `https://` URL, or data URI). Fal documents **5–45 seconds**.
- **`--reference-images`**: One to ten photos. Reference them in **`--prompt`** as `@Image1`, `@Image2`, …
- **`--keep-original-outfit`**: Keep garments from the source video; change face/hair only.
- **`--resolution`**: `480p`, `720p`, or `1080p` (per-second pricing on Fal).

## MCP

Auto-generated tool: **`video_generate_fal_recast_pro`** (requires `FAL_KEY`).

## Python

```python
from tryon.api.fal import FalRecastProAdapter

adapter = FalRecastProAdapter()
mp4 = adapter.generate_video_recast(
    "runway.mp4",
    ["model_a.jpg", "model_b.jpg"],
    prompt="Replace the model with @Image1 and @Image2",
    resolution="720p",
)
```

## References

- [Recast Pro API](https://fal.ai/models/fal-ai/recast-pro/api)
- [Fal queue](https://docs.fal.ai/model-apis/inference/queue)
- [MiniMax H3 Max on Fal](./fal-h3-max.md) (same provider key)