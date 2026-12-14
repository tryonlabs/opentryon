---
sidebar_position: 22
title: HappyWan (Alibaba Model Studio)
description: Alibaba HappyWan all-in-one video — T2V, I2V, references, edit, and extend on the workspace maas API.
keywords:
  - HappyWan
  - Alibaba
  - DashScope
  - Model Studio
  - video generation
  - reference-to-video
---

# HappyWan (Alibaba Model Studio)

[HappyWan](https://www.alibabacloud.com/help/en/model-studio/happywan-guide) is Alibaba’s **All-in-One** hosted video model: text-to-video, first/last-frame control, multimodal references (image, video, audio), video editing, and extension. Clips up to **45 seconds**, **480P / 720P / 1080P**, **24 fps**, with optional native dialogue and SFX.

OpenTryOn registry id: **`happywan`** (`HappyWanVideoAdapter`). Model ids: `happywan`, `happywan-prime` (default), `happywan-prime-us` (US Virginia workspace).

Unlike Wan 2.x/3.0 on the shared DashScope host, HappyWan **only** works on your **workspace** domain:

`https://{WorkspaceId}.{region}.maas.aliyuncs.com/api/v1`

Cross-region or `dashscope-intl.aliyuncs.com` calls fail.

| CLI | API model | Notes |
|---|---|---|
| `happywan` | `--model-version happywan-prime` | Fast tier; same capabilities as `happywan` |
| | `happywan-prime-us` | US workspace variant |

See also [Wan](./wan.md) (`wan-api`, `wan-3.0`) on the standard DashScope base URL.

## Environment

```bash
export DASHSCOPE_API_KEY=...
export HAPPYWAN_API_BASE_URL=https://{WorkspaceId}.ap-southeast-1.maas.aliyuncs.com/api/v1
# Or cn-beijing, us-east-1, ap-northeast-1, eu-central-1, cn-hongkong — must match your key/workspace.
```

## CLI

```bash
# Text-to-video
opentryon video-generate --model happywan \
  --prompt "A model walks a runway at dusk, cinematic light, gentle fabric motion" \
  --duration 5 --resolution 720P --ratio 16:9

# First-frame image-to-video
opentryon video-generate --model happywan \
  --image look.jpg --prompt "Subject turns toward camera, soft wind in fabric" \
  --ratio adaptive --duration 8

# Reference-to-video (cite Image 1 / Video 1 in the prompt)
opentryon video-generate --model happywan \
  --prompt "Image 1 is the model. Match her identity in a studio walk." \
  --reference-image model.jpg --reference-video gait.mp4 \
  --reference-task-type reference

# Video edit (requires reference video; smart duration)
opentryon video-generate --model happywan \
  --reference-video runway.mp4 --reference-task-type edit \
  --prompt "Change the jacket to a red wool coat, keep motion and audio" \
  --duration -1 --ratio adaptive
```

Async flow: create task with `X-DashScope-Async: enable`, poll `GET /tasks/{task_id}` (default poll interval 15s in the adapter).

## Python

```python
from tryon.api.wan import HappyWanVideoAdapter

adapter = HappyWanVideoAdapter(
    base_url="https://{WorkspaceId}.ap-southeast-1.maas.aliyuncs.com/api/v1",
    model="happywan-prime",
)
video = adapter.generate_text_to_video(
    prompt="Editorial fashion film, slow dolly, neutral studio",
    duration=5,
    resolution="720P",
    ratio="16:9",
)
open("out.mp4", "wb").write(video)
```

## MCP

Auto-generated: **`video_generate_happywan`** (requires `DASHSCOPE_API_KEY` and workspace base URL via env or tool args).

## References

- [HappyWan guide](https://www.alibabacloud.com/help/en/model-studio/happywan-guide)
- [HappyWan API reference](https://www.alibabacloud.com/help/en/model-studio/happywan-video-generation-api-reference)
- [Prompt guide](https://www.alibabacloud.com/help/en/model-studio/happywan-video-generation-prompt-guide)