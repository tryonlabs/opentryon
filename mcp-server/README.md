# OpenTryOn MCP Server

An [MCP](https://modelcontextprotocol.io) (Model Context Protocol) server that exposes every model in the [`opentryon`](../README.md) toolkit -- virtual try-on, image/video generation & editing, multimodal image & video understanding, and background removal -- as tools an LLM agent (Claude, Cursor, ChatGPT, or any MCP client) can call directly.

Requires **OpenTryOn v0.0.9+** (`pip install -U opentryon`).

**Documentation:**

- [MCP Server guide](https://tryonlabs.github.io/opentryon/getting-started/mcp) — install, transports, Cursor / Claude / Studio
- [TryOn Studio](https://tryonlabs.github.io/opentryon/getting-started/tryon-studio) — Next.js MCP client (Agent, Connect, capability screens)
- This README — architecture notes and the full generated tool table

Built on [FastMCP](https://gofastmcp.com) 3.x, the actively-maintained, high-level Python framework for MCP servers (FastMCP 1.0 was folded into the official MCP Python SDK in 2024; this server uses the standalone FastMCP 2/3 project, which adds streamable-HTTP transport, better auth, and much less boilerplate).

## Why this is registry-driven

Every tool below is generated **dynamically** at import time from `tryon.cli.registry.SERVICES` -- the exact same data-driven registry that powers the `opentryon` CLI (see [`getting-started/cli.md`](../docs/docs/getting-started/cli.md)). There is no hand-written per-model wrapper function and no JSON schema to maintain by hand.

This means:

- **New models require zero MCP-server changes.** Add a model to `tryon/cli/registry.py` (see [`advanced/new-model-checklist.md`](../docs/docs/advanced/new-model-checklist.md)) and it instantly appears here as a new tool, with an accurate schema, the next time the server starts.
- **The CLI and the MCP server can never drift apart.** Both call the same `tryon.cli.runner.invoke_model()` execution path.
- Tool schemas (required/optional fields, enums for `choices`, per-field descriptions) are generated straight from each model's `Arg` definitions via Python's `inspect` + Pydantic, not duplicated JSON.

## Installation

```bash
cd opentryon
pip install -e .              # core (API-backed) models
# or, to also enable local/GPU models (llava-next, kimi-vl, qwen3.8, qwen-image-local, leffa, catvton, fashn-vton-1.5, flux2-turbo, ben2, ltx-2.5, wan-2.2):
pip install -e ".[local]"

cd mcp-server
pip install -r requirements.txt
```

Copy `env.template` (repo root) to `.env` and fill in whichever API keys you plan to use -- the server (and every adapter) reads that same `.env` file, so no separate MCP-specific secret handling is needed.

## Running

```bash
# stdio transport (what Claude Desktop / Cursor / most MCP clients expect)
python server.py

# streamable-HTTP transport, for TryOn Studio and network clients
python server.py --transport http --host 127.0.0.1 --port 8000
```

TryOn Studio needs the HTTP transport (`OPENTRYON_MCP_URL=http://127.0.0.1:8000/mcp`). Setup: [TryOn Studio](https://tryonlabs.github.io/opentryon/getting-started/tryon-studio).

On startup the server prints a configuration status report to stderr (which API keys are set, which models are ready) -- the same information the `opentryon_status` tool returns at runtime.

### Claude Desktop

Add to `claude_desktop_config.json` (see [`examples/claude_desktop_config.json`](examples/claude_desktop_config.json)):

```json
{
  "mcpServers": {
    "opentryon": {
      "command": "python",
      "args": ["/absolute/path/to/opentryon/mcp-server/server.py"]
    }
  }
}
```

### Cursor

Add to `.cursor/mcp.json` (project) or `~/.cursor/mcp.json` (global) -- see [`examples/cursor_mcp_config.json`](examples/cursor_mcp_config.json):

```json
{
  "mcpServers": {
    "opentryon": {
      "command": "python",
      "args": ["/absolute/path/to/opentryon/mcp-server/server.py"]
    }
  }
}
```

### Programmatically (FastMCP client)

See [`examples/example_usage.py`](examples/example_usage.py) for a full walkthrough. Quick version:

```python
import asyncio
from fastmcp import Client

async def main():
    async with Client("server.py") as client:
        result = await client.call_tool("vton_flux_vto", {
            "person": "model.jpg",
            "garment": "garment.jpg",
            "dry_run": True,   # preview the call, spend no API credits
        })
        print(result.data)

asyncio.run(main())
```

## Discovery tools

Two meta tools are always available regardless of what's configured:

- **`list_opentryon_tools(service=None)`** -- lists every service/model combination, its MCP tool name, which env var(s) it needs, and whether it's currently configured. Call this first.
- **`opentryon_status()`** -- the same human-readable status report printed on startup.

## API keys (host `.env`)

Studio Connect and other MCP clients can inspect and upsert keys **on this machine**. Secrets are written to `opentryon/.env` (mode `0600`) and applied to the running process. Tools never return secret values.

- **`list_api_keys()`** -- unique env vars from the registry, grouped by provider, with `configured` true/false and which models they unlock.
- **`set_api_keys(keys)`** -- `{ "GEMINI_API_KEY": "..." }` (Kling/AWS send both vars in one call). Unknown names are rejected. Most adapters pick up the new value without a restart.

## Agent entrypoint

- **`planner_agent(prompt, person_image=None, garment_image=None, image=None, images=None, dry_run=false)`** -- TryOn Studio chat entrypoint. A cheap LLM (`OPENTRYON_PLANNER_LLM_MODEL`) classifies intent (**help**, VTON, model-swap, generate/edit/video, …) then runs a **filtered slice** of the same registry tools listed below via `invoke_model`. Named models in the prompt (e.g. `wan-3.0`) pin the registry id. `dry_run=true` resolves the call without hitting an image API. Capability screens still call the model tools directly. See [Planner Agent](../docs/docs/agents/planner-agent.md).

## Every generated tool accepts

- All of the model's own parameters (mirrors `opentryon <service> --model <model> --help` exactly), with the same required/optional-ness, defaults, and choice/enum constraints as the CLI.
- **`dry_run`** (bool, default `false`) -- preview the resolved adapter call (`ClassName(**init_kwargs).method(**call_kwargs)`) without hitting any API, GPU, or network.
- **`output_dir`** (str, default `"outputs"`) -- where to save any resulting images/video/audio/JSON.

Every tool returns a structured dict: `{"success": true/false, ...}` -- never raises, so an LLM caller always gets a clean result to reason about instead of a stack trace.

## Available tools (registry-driven; count grows with `tryon/cli/registry.py`)

### vton -- Virtual try-on: compose a garment onto a person image

| Tool | Model | Requires |
|---|---|---|
| `vton_flux_vto` | Black Forest Labs FLUX VTO | `BFL_API_KEY` |
| `vton_google_vton` | Google Vertex Virtual Try-On (`virtual-try-on-001`) | `GOOGLE_CLOUD_PROJECT` + ADC |
| `vton_outfitanyone_plus` | Alibaba OutfitAnyone-Plus (`aitryon-plus`) | Beijing `DASHSCOPE_API_KEY` |
| `vton_photoroom_vton` | Photoroom Virtual Try-On | `PHOTOROOM_API_KEY` |
| `vton_photoroom_virtual_model` | Photoroom Virtual Model (flat-lay → on-model) | `PHOTOROOM_API_KEY` |
| `vton_nova_canvas` | Amazon Nova Canvas | `AWS_ACCESS_KEY_ID` / `AWS_SECRET_ACCESS_KEY` |
| `vton_kling_ai` | Kling AI (Kolors Virtual Try-On) | `KLING_AI_API_KEY` / `KLING_AI_SECRET_KEY` |
| `vton_segmind` | Segmind Try-On Diffusion | `SEGMIND_API_KEY` |
| `vton_p_image_tryon` | Pruna P-Image-Try-On | `PRUNA_API_KEY` |
| `vton_nano_banana_2_lite` | Nano Banana 2 Lite (composition try-on) | `GEMINI_API_KEY` |
| `vton_qwen_image` | Qwen-Image 3.0 (person + garment I2I) | `DASHSCOPE_API_KEY` |
| `vton_qwen_image_local` | Qwen-Image-Edit-2511 (open-weight, local) | local/GPU |
| `vton_leffa` | Leffa (CVPR 2025 local VTON) | local/GPU |
| `vton_catvton` | CatVTON (ICLR 2025 local VTON, CC BY-NC-SA) | local/GPU |
| `vton_fashn_vton_1_5` | FASHN VTON v1.5 (maskless local VTON, Apache-2.0) | local/GPU |
| `vton_klein_4b_tryon` | FLUX.2-klein-4B try-on LoRA (Apache-2.0 stack, local) | local/GPU |
| `vton_muse_image` | Muse Image (composition try-on) | `MODEL_API_KEY` |

### generate -- Text-to-image generation

| Tool | Model | Requires |
|---|---|---|
| `generate_nano_banana` | Nano Banana (Gemini 2.5 Flash Image) | `GEMINI_API_KEY` |
| `generate_nano_banana_pro` | Nano Banana Pro (Gemini 3 Pro Image Preview) | `GEMINI_API_KEY` |
| `generate_nano_banana_2` | Nano Banana 2 (Gemini 3.1 Flash Image; deprecated upstream) | `GEMINI_API_KEY` |
| `generate_nano_banana_2_1` | Nano Banana 2.1 (`gemini-nano-banana-2.1`; adds 1:4/4:1/1:8/8:1) | `GEMINI_API_KEY` |
| `generate_fashn_model_create` | FASHN Model Create (fashion model from a prompt) | `FASHN_API_KEY` |
| `generate_flux3_image` | FLUX 3 Image | `BFL_API_KEY` |
| `generate_flux3_image_klein` | FLUX 3 Image Klein (distilled) | `BFL_API_KEY` |
| `generate_cosmos3_nano_t2i` | Cosmos 3 Nano text-to-image (self-hosted certified NIM) | `COSMOS3_NIM_URL` |
| `generate_flux3_image_klein_local` | FLUX 3 Image Klein (local Diffusers) | local/GPU |
| `generate_sana_sprint` | SANA-Sprint (local, 1–4 steps) | local/GPU |
| `generate_flux2_pro` | FLUX.2 [pro] | `BFL_API_KEY` |
| `generate_flux2_flex` | FLUX.2 [flex] | `BFL_API_KEY` |
| `generate_flux2_turbo` | FLUX.2-dev Turbo (local, 8-step) | local/GPU |
| `generate_gpt_image` | OpenAI GPT Image 1.5 | `OPENAI_API_KEY` |
| `generate_gpt_image_2_5` | ChatGPT Images 2.5 Flare | `OPENAI_API_KEY` |
| `generate_gpt_image_2_5_sunburst` | ChatGPT Images 2.5 Sunburst | `OPENAI_API_KEY` |
| `generate_gpt_image_2_6` | ChatGPT Images 2.6 Flare | `OPENAI_API_KEY` |
| `generate_gpt_image_2_6_sunburst` | ChatGPT Images 2.6 Sunburst | `OPENAI_API_KEY` |
| `generate_luma_image` | Luma Photon | `LUMA_AI_API_KEY` |
| `generate_seedream` | ByteDance Seedream 5.0 Pro | `ARK_API_KEY` |
| `generate_ideogram` | Ideogram 4.0 | `IDEOGRAM_API_KEY` |
| `generate_recraft_v3` | Recraft V3 | `RECRAFT_API_TOKEN` |
| `generate_grok_imagine_image` | xAI Grok Imagine Image Quality | `XAI_API_KEY` |
| `generate_p_image` | Pruna P-Image | `PRUNA_API_KEY` |
| `generate_p_image_ideogram` | P-Image-Ideogram (Pruna × Ideogram) | `PRUNA_API_KEY` |
| `generate_qwen_image` | Qwen-Image 3.0 | `DASHSCOPE_API_KEY` |
| `generate_qwen_image_local` | Qwen-Image-2512 (open-weight, local) | local/GPU |
| `generate_muse_image` | Muse Image (Meta Model API) | `MODEL_API_KEY` |

### edit -- Image editing (image + instruction -> image)

| Tool | Model | Requires |
|---|---|---|
| `edit_nano_banana` | Nano Banana (Gemini 2.5 Flash Image) | `GEMINI_API_KEY` |
| `edit_nano_banana_pro` | Nano Banana Pro | `GEMINI_API_KEY` |
| `edit_nano_banana_2` | Nano Banana 2 | `GEMINI_API_KEY` |
| `edit_nano_banana_2_1` | Nano Banana 2.1 | `GEMINI_API_KEY` |
| `edit_fashn_product_to_model` | FASHN Product to Model (product photo → person wearing it) | `FASHN_API_KEY` |
| `edit_fashn_model_swap` | FASHN Model Swap (change the model, keep the outfit) | `FASHN_API_KEY` |
| `edit_fashn_face_to_model` | FASHN Face to Model (headshot → try-on-ready avatar) | `FASHN_API_KEY` |
| `edit_fashn_reframe` | FASHN Reframe (expand/crop to an aspect ratio) | `FASHN_API_KEY` |
| `edit_fashn_edit` | FASHN Edit (prompt edit with optional mask/context) | `FASHN_API_KEY` |
| `edit_qie_2511_extract_outfit` | QIE-2511 Extract-Outfit (worn photo → flat mockup, local) | local/GPU |
| `edit_flux3_image` | FLUX 3 Image | `BFL_API_KEY` |
| `edit_flux3_image_klein` | FLUX 3 Image Klein (distilled) | `BFL_API_KEY` |
| `edit_flux3_image_klein_local` | FLUX 3 Image Klein (local Diffusers) | local/GPU |
| `edit_flux2_pro` | FLUX.2 [pro] | `BFL_API_KEY` |
| `edit_flux2_flex` | FLUX.2 [flex] | `BFL_API_KEY` |
| `edit_flux2_turbo` | FLUX.2-dev Turbo (local, image-to-image) | local/GPU |
| `edit_gpt_image` | OpenAI GPT Image 1.5 | `OPENAI_API_KEY` |
| `edit_gpt_image_2_5` | ChatGPT Images 2.5 Flare | `OPENAI_API_KEY` |
| `edit_gpt_image_2_5_sunburst` | ChatGPT Images 2.5 Sunburst | `OPENAI_API_KEY` |
| `edit_gpt_image_2_6` | ChatGPT Images 2.6 Flare | `OPENAI_API_KEY` |
| `edit_gpt_image_2_6_sunburst` | ChatGPT Images 2.6 Sunburst | `OPENAI_API_KEY` |
| `edit_seedream` | ByteDance Seedream 5.0 Pro (edit / multi-ref) | `ARK_API_KEY` |
| `edit_p_image_edit` | Pruna P-Image-Edit | `PRUNA_API_KEY` |
| `edit_p_image_upscale` | Pruna P-Image-Upscale | `PRUNA_API_KEY` |
| `edit_qwen_image` | Qwen-Image 3.0 (I2I, 1–3 refs) | `DASHSCOPE_API_KEY` |
| `edit_qwen_image_local` | Qwen-Image-Edit-2511 (open-weight, local) | local/GPU |
| `edit_muse_image` | Muse Image (Meta Model API, edit / multi-ref) | `MODEL_API_KEY` |
| `edit_recraft_v3` | Recraft V3 (image-to-image) | `RECRAFT_API_TOKEN` |

### understand -- Image & video understanding / captioning

General-purpose multimodal understanding (not fashion-only). Useful for garments
and lookbooks as well as documents, UI screenshots, product photos, and video clips.

| Tool | Model | Requires | Notes |
|---|---|---|---|
| `understand_llava_next` | LLaVA-NeXT (local VLM captioning) | local/GPU | Fashion-oriented captioning helper |
| `understand_gemini_3_8_flash` | Gemini 3.8 Flash (Google) | `GEMINI_API_KEY` | Image + video + audio + PDF; `thinking_level` low/medium/high |
| `understand_gpt_6_3_astra` | GPT-6.3 Astra (OpenAI) | `OPENAI_API_KEY` | Image + audio + video; Responses API reasoning |
| `understand_claude_opus_5_6` | Claude Opus 5.6 (Anthropic) | `ANTHROPIC_API_KEY` | Flagship text + image (no video); `effort`, thinking toggle |
| `understand_claude_haiku_5_5` | Claude Haiku 5.5 (Anthropic) | `ANTHROPIC_API_KEY` | Text + image (no video); `effort`, thinking toggle |
| `understand_fashion_florence` | Fashion Florence (local garment tagger, JSON attributes) | local/GPU | category / colour / material / style tags |
| `understand_kimi_k2_6` | Kimi K2.6 (Moonshot AI) | `MOONSHOT_API_KEY` | Image + video; optional thinking |
| `understand_kimi_k2_7_code` | Kimi K2.7 Code | `MOONSHOT_API_KEY` | Coding-focused multimodal; thinking always on |
| `understand_kimi_k3` | Kimi K3 | `MOONSHOT_API_KEY` | Flagship reasoning; `reasoning_effort` |
| `understand_ripple_65b_openrouter` / `understand_ripple_65b_local` | Ricursive Ripple-65B Preview (text-only coding LLM) | `OPENROUTER_API_KEY` / local server | Named-model-only |
| `understand_gemini_4_argon` / `understand_gemini_4_argon_cyber_permissive` | Gemini 4 Argon (reasoning, agentic video, long decode) | `GEMINI_API_KEY` | v0.0.9 |
| `understand_mercury_3` | Inception Mercury 3 (text-only diffusion LLM) | `INCEPTION_API_KEY` | v0.0.9 |
| `understand_flint_local` / `understand_flint_openrouter` | Recursive Flint (text-only coding agent) | local server / `OPENROUTER_API_KEY` | Named-model-only |
| `understand_sage_a1_5_local` | Sage-A1.5 (text-only agent) | local server | Named-model-only |
| `understand_kimi_k3_1_pro` | Kimi K3.1 Pro (+ Highspeed via `kimi_model`) | `MOONSHOT_API_KEY` | Post-trained K3 successor; `reasoning_effort` |
| `understand_kimi_vl` | Kimi-VL (open-weight, local) | local/GPU | Open counterpart to Kimi APIs |
| `understand_qwen3_8_max` | Qwen3.8-Max (DashScope) | `DASHSCOPE_API_KEY` | Native text/image/video; thinking + `reasoning_effort` (`xhigh`/`medium`/`low`); hosted Max ~1M context, long video |
| `understand_qwen3_8_omni_flash` | Qwen3.8-Omni-Flash (DashScope) | `DASHSCOPE_API_KEY` | Native omni-modal; adds `audio`; text/image/audio/video in, text out; 1M context |
| `understand_qwen3_8` | Qwen3.8-27B (open-weight, local) | local/GPU | Dense open multimodal (`Qwen/Qwen3.8-27B`); thinking toggle; frame-sampled video |
| `understand_glm_5_3_flashx` | GLM-5.3-FlashX (Zhipu / Z.ai) | `ZAI_API_KEY` | Native text/image/video; thinking always on; `reasoning_effort` (`low`/`high`/`max`); 200 tok/s serving tier |
| `understand_deepseek_flash` | DeepSeek-V4.1-Flash | `DEEPSEEK_API_KEY` | Native text/image only (**no video**); thinking on by default; `reasoning_effort` (`none`/`low`/`high`/`max`, `none` disables thinking); cheapest frontier-class VLM available |
| `understand_deepseek_vl2` | DeepSeek-VL2 (open-weight, local) | local/GPU + `deepseek_vl2` package | No first-party hosted API exists. Default `deepseek-ai/deepseek-vl2-tiny`; image + frame-sampled video |
| `understand_deepseek_ocr` | DeepSeek-OCR (open-weight, local) | local/GPU + `flash-attn` | No first-party hosted API exists. Document/label OCR -> markdown or free text; care labels, size tags, SKU sheets |
| `understand_ternary_bonsai_2_27b` | Ternary Bonsai 2 27B (PrismML) | local server | OpenAI-compatible client for a self-hosted llama.cpp/MLX server (`BONSAI_BASE_URL`); not in-process GPU |
| `understand_limite_1b_violetto` | Limite 1B - Violetto (Paradigma Inc, open-weight, local) | local/GPU | No first-party hosted API exists. Text-only 1B math reasoning, no image/video — out of fashion/media scope; named-model-only, not a capability default |
| `understand_beam` | Reflection Beam 1.0 | `REFLECTION_API_KEY` | Text chat only (`Beam-1.0-501B-A23B`); reasoning always on |
| `understand_laguna_xs_2` / `understand_laguna_xs_2_1` / `understand_laguna_m_1` | Poolside Laguna | `POOLSIDE_API_KEY` | Text chat only; thinking on by default |
| `understand_trinity_large` / `understand_trinity_large_thinking` / `understand_trinity_mini` | Arcee Trinity (400B Large hosted) | `ARCEE_API_KEY` | Text chat only |
| `understand_trinity_nano` | Arcee Trinity Nano | local server | Not hosted; `TRINITY_BASE_URL` |
| `understand_hy4_preview` | Tencent Hy4 preview (TokenHub) | `TOKENHUB_API_KEY` | 770B MoE LLM; text (+ optional image); `reasoning_effort` |
| `understand_hy4_preview_local` | Hy4 local vLLM/SGLang | local server | Same adapter; `HY4_BASE_URL` (not in-process GPU) |
| `understand_nemotron_omni` | Nemotron 3 Nano Omni (NVIDIA NIM) | `NVIDIA_API_KEY` | Image + video + audio; thinking on by default |
| `understand_nemotron_3_5_super_vl` | Nemotron 3.5 Super VL (NVIDIA NIM) | `NVIDIA_API_KEY` | Image + video + text; no audio |
| `understand_moondream_3_1` | Moondream 3.1 query / caption | `MOONDREAM_API_KEY` | `--skill query` or `caption`; preview and Photon local twins exist |
| `understand_cosmos3_reasoner` | Cosmos 3 Reasoner (NVIDIA NIM) | `NVIDIA_API_KEY` | Physical-world image/video QA |

**Qwen3.8 via MCP:** both tools call the shared `understand` entry point (`image`
and/or `video` + `prompt`). Hosted Max also accepts `enable_thinking` /
`reasoning_effort` / `max_tokens`; local accepts `num_frames`, `max_new_tokens`,
`temperature`, and `enable_thinking`. Vendor coding/agent/tool surfaces beyond
understand remain on DashScope / self-hosted stacks — OpenTryOn exposes the
vision-understanding path here. See
[`docs/docs/api-reference/qwen3.8.md`](../docs/docs/api-reference/qwen3.8.md) and
[`docs/docs/local-models/qwen3.8.md`](../docs/docs/local-models/qwen3.8.md).
**Hy4 via MCP:** TokenHub (`understand_hy4_preview`) needs `TOKENHUB_API_KEY`.
The local twin (`understand_hy4_preview_local`) talks to a vLLM/SGLang OpenAI
server (`HY4_BASE_URL`); it does not load 770B in-process. See
[`docs/docs/api-reference/hy4.md`](../docs/docs/api-reference/hy4.md) and
[`docs/docs/local-models/hy4.md`](../docs/docs/local-models/hy4.md).

Image generate / edit / VTON use the sibling Qwen-Image tools
(`generate_qwen_image`, `edit_qwen_image`, `vton_qwen_image`) — see
[`docs/docs/api-reference/qwen-image.md`](../docs/docs/api-reference/qwen-image.md).
Local Diffusers twin: `generate_qwen_image_local`, `edit_qwen_image_local`,
`vton_qwen_image_local` — see
[`docs/docs/local-models/qwen-image.md`](../docs/docs/local-models/qwen-image.md).

### video-generate -- Text/image-to-video generation

| Tool | Model | Requires |
|---|---|---|
| `video_generate_veo` | Google Veo 3.1 (Generate / Fast / Lite) | `GEMINI_API_KEY` |
| `video_generate_flux3_video` | FLUX 3 Video (text, keyframes, video-to-video) | `BFL_API_KEY` |
| `video_generate_cosmos3_nano_v2v` | Cosmos 3 Nano video-to-video (self-hosted certified NIM) | `COSMOS3_NIM_URL` |
| `video_generate_flux3_max` | FLUX 3 Max (fastest tier, version=max) | `BFL_API_KEY` |
| `video_generate_kling_v4` | Kling 4.0 | `KLING_AI_API_KEY` / `KLING_AI_SECRET_KEY` |
| `video_generate_sora` | OpenAI Sora (**deprecated — API removed 2026-09-24**) | `OPENAI_API_KEY` |
| `video_generate_luma_video` | Luma Dream Machine (Ray 2) | `LUMA_AI_API_KEY` |
| `video_generate_luma_ray_3_2` | Luma Ray 3.2 (Agents API) | `LUMA_AGENTS_API_KEY` / `LUMA_AI_API_KEY` |
| `video_generate_seedance` | ByteDance Seedance 2.5 | `ARK_API_KEY` |
| `video_generate_magi_2_preview` | Sand.ai Magi-2 audio-video | `SAND_API_KEY` |
| `video_generate_kling_v3` | Kling 3.0 | `KLING_AI_API_KEY` / `KLING_AI_SECRET_KEY` |
| `video_generate_kling_v3_omni` | Kling 3.0 Omni | `KLING_AI_API_KEY` / `KLING_AI_SECRET_KEY` |
| `video_generate_kling_v2_5_turbo` | Kling 2.5 Turbo | `KLING_AI_API_KEY` / `KLING_AI_SECRET_KEY` |
| `video_generate_grok_imagine_video` | xAI Grok Imagine Video 1.5 | `XAI_API_KEY` |
| `video_generate_gemini_omni` | Gemini Omni 1.2 Flash (1.1 via `omni_model`) | `GEMINI_API_KEY` |
| `video_generate_p_video` | Pruna P-Video | `PRUNA_API_KEY` |
| `video_generate_p_video_2_pro` | Pruna P-Video-2-Pro (fast, MiniMax H3-based) | `PRUNA_API_KEY` |
| `video_generate_p_video_replace` | Pruna P-Video-Replace | `PRUNA_API_KEY` |
| `video_generate_p_video_avatar` | Pruna P-Video-Avatar | `PRUNA_API_KEY` |
| `video_generate_p_video_animate` | Pruna P-Video-Animate | `PRUNA_API_KEY` |
| `video_generate_ltx_2_5_api` | LTX-2.5 (official API) | `LTX_API_KEY` |
| `video_generate_ltx_2_5` | LTX-2.5 (local Diffusers) | local/GPU |
| `video_generate_hailuo_2_3` | MiniMax Hailuo 2.3 | `MINIMAX_API_KEY` |
| `video_generate_minimax_h3` | MiniMax H3 (official API) | `MINIMAX_API_KEY` |
| `video_generate_minimax_h3_max` | MiniMax H3 Max (official API, fast) | `MINIMAX_API_KEY` |
| `video_generate_fal_recast_pro` | Recast Pro (Fal, video person replacement) | `FAL_KEY` |
| `video_generate_fal_h3_max` | MiniMax H3 Max (Fal, T2V / I2V / R2V) | `FAL_KEY` |
| `video_generate_fal_h3_max_lipsync` | MiniMax H3 Max Lip Sync (Fal, image + audio → video) | `FAL_KEY` |
| `video_generate_fal_h3_max_relight` | MiniMax H3 Max Relight (Fal, video + lighting sphere → video) | `FAL_KEY` |
| `video_generate_minimax_h3_local` | MiniMax H3 (local Diffusers) | local/GPU |
| `video_generate_wan_api` | Alibaba Wan 2.x (DashScope) | `DASHSCOPE_API_KEY` |
| `video_generate_wan_3_0` | Alibaba Wan 3.0 (DashScope) | `DASHSCOPE_API_KEY` |
| `video_generate_happywan` | HappyWan All-in-One (workspace maas URL) | `DASHSCOPE_API_KEY` + `HAPPYWAN_API_BASE_URL` |
| `video_generate_wan_2_2` | Wan 2.2 (local Diffusers) | local/GPU |
| `video_generate_runway_gen4_5` | Runway Gen-4.5 | `RUNWAYML_API_SECRET` |
| `video_generate_cosmos3` | NVIDIA Cosmos 3 Generator nano | `NVIDIA_API_KEY` |
| `video_generate_cosmos3_local` | NVIDIA Cosmos 3 Nano (local Diffusers) | local/GPU |
| `video_generate_fashn_image_to_video` | FASHN Image to Video (5/10 s) | `FASHN_API_KEY` |

### bg-remove -- Background removal

| Tool | Model | Requires |
|---|---|---|
| `bg_remove_ben2` | BEN2 background remover (local) | local/GPU |
| `bg_remove_fashn_bg_remove` | FASHN Background Remove (hosted, 1 credit) | `FASHN_API_KEY` |
| `bg_remove_recraft_v3` | Recraft V3 background remove | `RECRAFT_API_TOKEN` |

### tts -- Text-to-speech

ElevenLabs (`ELEVENLABS_API_KEY`) and Google Gemini 3.8 TTS (`GEMINI_API_KEY`). OpenTryOn's first `tts` service (synchronous -- audio bytes come back directly, no job/poll cycle).

| Tool | Model | Requires |
|---|---|---|
| `tts_eleven_v4` | ElevenLabs Eleven v4 (most expressive; 90+ languages, 10K char limit) | `ELEVENLABS_API_KEY` |
| `tts_eleven_v4_turbo` | ElevenLabs Eleven v4 Turbo (~100ms latency; audio tags e.g. `[whispers]`) | `ELEVENLABS_API_KEY` |
| `tts_gemini_3_8_flash_tts` | Gemini 3.8 Flash TTS (30 voices, 130+ languages, two-speaker `dialogue`) | `GEMINI_API_KEY` |
| `tts_gemini_3_8_flash_lite_tts` | Gemini 3.8 Flash-Lite TTS (fast, low cost) | `GEMINI_API_KEY` |

See [`docs/docs/api-reference/elevenlabs.md`](../docs/docs/api-reference/elevenlabs.md).

### decide -- Calibrated decisions (no text output)

"System One" models: `questions` (JSON string or path; `noul` / `choice` / `score`) plus a `state` and/or media in, typed answers with probabilities out. Named-model-only in the planner.

| Tool | Model | Requires |
|---|---|---|
| `robot_act_dream_1` | Dream Labs Dream-1 (robot policy API) | `DREAM_API_KEY` |
| `robot_act_dream_1_flash` | Dream Labs Dream-1-flash | `DREAM_API_KEY` |
| `decide_d3_turbo` | vLLM-SR d3-turbo (multimodal Decision 3.0 API) | `DECISION_API_KEY` |
| `decide_d3_turbo_local` | vLLM-SR d3-turbo (local weights) | local/GPU |
| `decide_mercury_decide` | Inception Mercury Decide (text + images) | `INCEPTION_API_KEY` |
| `decide_jev` | Typesafe AI Jev (text/JSON only; early access) | `TYPESAFE_API_KEY` |
| `decide_pplx_decider` | Perplexity Decider v1.2 / Flash (text + images, web grounding) | `PERPLEXITY_API_KEY` |
| `decide_pplx_decider_local` | Perplexity Decider on your SGLang server | local server |
| `decide_clef` | Cloudflare Clef / Clef-flash on Workers AI (text + images) | `CLOUDFLARE_API_TOKEN` / `CLOUDFLARE_ACCOUNT_ID` |
| `decide_clef_local` | Cloudflare Clef on your SGLang server | local server |
| `decide_kev_openrouter` | Jared Palmer's Kev 4B via OpenRouter (text) | `OPENROUTER_API_KEY` |
| `decide_kev_local` | Kev on your `kev.serve` server (text) | local server |
| `decide_autotrust_jev_local` | AutoTrust JEV on your vLLM `/v1/decide` server (text + images) | local server |
| `decide_d1_3b` | Liquid AI d1-3B (text/JSON + images) | local/GPU |
| `decide_d1_omni_600m` | Liquid AI d1-omni-600M (text/JSON + images or speech) | local/GPU |
| `decide_videojev_4b` | VideoJev 4B (local video grounding / MCQ) | local/GPU |
| `decide_videojev_35b_a3b` | VideoJev 35B-A3B (local video grounding / MCQ) | local/GPU |

### audio-to-video -- Lip-sync

| Tool | Model | Requires |
|---|---|---|
| `audio_to_video_nvidia_lipsync` | NVIDIA Maxine LipSync NIM (self-hosted gRPC) | `LIPSYNC_GRPC_TARGET` |

### generate-3d -- Mesh

| Tool | Model | Requires |
|---|---|---|
| `generate_3d_trellis` | Microsoft TRELLIS (image or text → GLB/STL) | `NVIDIA_API_KEY` |

### measure -- Body measurements

| Tool | Model | Requires |
|---|---|---|
| `measure_clad_body_photo` | Clad photo + height → ISO 8559-1 | `CLAD_API_KEY` |
| `measure_clad_body_questionnaire` | Clad eight-question sizing flow | `CLAD_API_KEY` |
| `measure_clad_body_local` | Measure Anny/MHR param JSON | local / `clad-body` |

### detect -- Open-vocabulary grounding

| Tool | Model | Requires |
|---|---|---|
| `detect_moondream_3_1` | Moondream 3.1 boxes, points, or SVG mask | `MOONDREAM_API_KEY` |
| `detect_moondream_3_preview` | Moondream 3 Preview | `MOONDREAM_API_KEY` |
| `detect_moondream_3_1_local` | Moondream 3.1 Photon | `pip install moondream` |

`--skill detect` (boxes), `point` (centroids), or `segment` (SVG path). Coordinates are normalized 0–1.

### parse -- Document parsing

| Tool | Model | Requires |
|---|---|---|
| `parse_nemotron_parse` | NVIDIA Nemotron Parse (document OCR, NIM) | `NVIDIA_API_KEY` |
| `parse_nemotron_parse_local` | Nemotron Parse (local NIM Docker) | local NIM |
| `parse_lightonocr_3_local` | LightOnOCR-3 (Apache-2.0 OCR, in-process Transformers) | local/GPU |
| `parse_lightonocr_3_vllm` | LightOnOCR-3 on your vLLM / SGLang server | local server |
| `parse_granite_docling_v2_local` | Granite Docling V2 (IBM DocLang, in-process Transformers) | local/GPU |
| `parse_granite_docling_v2_vllm` | Granite Docling V2 on your vLLM server | local server |

### classify -- Fixed-label classification

| Tool | Model | Requires |
|---|---|---|
| `classify_tryon_safety_classifier` | Genlook try-on safety classifier (gate garments before try-on; Apache-2.0) | local/GPU |

Pass **all photos of one product**; the result carries `level`, `blocked`, `probs`, `subject`, `swimwear`, `ravewear`. See [`tryon-safety-classifier.md`](../docs/docs/local-models/tryon-safety-classifier.md).

### embed -- Embeddings

Vectors are saved to an `.npz` file; the tool returns the path, shapes, labels and optional `query` scores.

| Tool | Model | Requires |
|---|---|---|
| `embed_gemini_embedding_2` | Google Gemini Embedding 2 (3072-d Matryoshka; text/image/audio/video/PDF) | `GEMINI_API_KEY` |
| `embed_nemotron_3_5_embed_1b` / `embed_nemotron_3_5_embed_1b_local` | NVIDIA Nemotron 3.5 Embed 1B (text + document images) | `NVIDIA_API_KEY` / local NIM |
| `embed_embeddinggemma_2` | Google EmbeddingGemma 2 (768-d; text/code/image/video/audio) | local/GPU |
| `embed_pplx_embed_v2_late_0_6b` | Perplexity pplx-embed-v2-late 0.6B (multi-vector, MaxSim) | local/GPU |
| `embed_pplx_embed_v2_late_9b` | Perplexity pplx-embed-v2-late 9B (multi-vector, MaxSim) | local/GPU |
| `embed_marqo_fashionsiglip` | Marqo-FashionSigLIP (fashion image + text retrieval) | local/GPU |
| `embed_moda_fashion_distilled` | MODA fashion-distilled (image-to-image fashion retrieval) | local/GPU |
| `embed_moda_pro_lite` | MODA Pro Lite (fashion text-to-image encoder) | local/GPU |
| `embed_zooclaw_fashionsiglip2` | ZooClaw-FashionSigLIP2 (fashion SigLIP2 retriever) | local/GPU |

See [`claude.md`](../docs/docs/api-reference/claude.md), [`typesafe-jev.md`](../docs/docs/api-reference/typesafe-jev.md), [`liquid-d1.md`](../docs/docs/local-models/liquid-d1.md), [`embeddinggemma.md`](../docs/docs/local-models/embeddinggemma.md), [`pplx-embed.md`](../docs/docs/local-models/pplx-embed.md).

Run `list_opentryon_tools()` at any time for the live, authoritative version of this table (including per-model parameter docs) plus real-time configuration status.

## Architecture

```
mcp-server/
├── server.py       # FastMCP app; builds one tool per (service, model) from the registry
├── config.py       # .env loading + registry-driven readiness/status report
├── pyproject.toml
├── requirements.txt
├── test_server.py  # offline dry-run tests (no pytest, no network/API keys needed)
└── examples/
    ├── claude_desktop_config.json
    ├── cursor_mcp_config.json
    └── example_usage.py
```

`server.py`'s core trick (`_build_tool_fn`): for each `ModelSpec` in the registry, it builds a real Python function whose `inspect.signature()` has one keyword-only parameter per `Arg` (correct type -- `str`/`int`/`float`/`List[str]`/`Literal[...]` for `choices`/`bool` for flags -- and correct required-ness/default), then registers it with `@mcp.tool`. FastMCP inspects that signature to generate the tool's JSON schema, so the schema is always in sync with the registry with no manual duplication. The function body itself is a one-liner that forwards everything to `tryon.cli.runner.invoke_model(service, model, **kwargs)` -- the same execution path `opentryon <service> --model <model>` uses on the CLI.

## Testing

```bash
python test_server.py
```

Checks (all offline, no API keys or GPU required):
- every registry (service, model) has a corresponding MCP tool, and vice versa
- generated schemas have the right required/optional fields and turn `choices` into JSON schema enums
- representative `dry_run` calls resolve to the expected adapter call across services (vton, generate, edit, understand, video-generate, bg-remove)
- `alt_method_on_image` models (veo/sora/luma-video) switch from text-to-video to image-to-video only when an image is supplied
- unknown service/model and missing-local-extra cases return structured errors instead of raising
- the two discovery tools (`list_opentryon_tools`, `opentryon_status`) work and reject invalid input
- `list_api_keys` / `set_api_keys` report provider status and upsert a temp `.env` without echoing secrets

## Troubleshooting

- **"requires local ML dependencies that aren't installed"** -- run `pip install opentryon[local]` in the same environment the server runs in, and make sure you have a CUDA GPU for the local models that need one.
- **A tool call returns `{"success": false, "error": "..."}`** -- this is by design: adapter/API errors are caught and returned as structured data rather than crashing the MCP connection. Check `error` (and `traceback` for real failures) for details, or call `opentryon_status` to check whether the required API key is set.
- **Tool not appearing** -- restart the server after editing the registry; tools are built once at import time. API keys set via `set_api_keys` (or Connect) update this process immediately.
