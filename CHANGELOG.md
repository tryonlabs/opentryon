# Changelog

All notable changes to OpenTryOn will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added

- `understand`: **`gpt-6.3-astra`** — OpenAI GPT-6.3 Astra multimodal understanding (`GPTAstraUnderstandAdapter`, Responses API, `OPENAI_API_KEY`). Docs: `api-reference/gpt-astra.md`.
- `understand`: **`claude-opus-5-6`** — Anthropic Claude Opus 5.6 flagship (`ClaudeUnderstandAdapter`, `ANTHROPIC_API_KEY`). Docs: `api-reference/claude.md`.
- `generate` / `edit`: **`gpt-image-2.6`**, **`gpt-image-2.6-sunburst`** — OpenAI GPT-Image-2.6 Flare and Sunburst (`GPTImageAdapter`, `OPENAI_API_KEY`). Adds `complexity` and `output_format` (incl. svg/gif on generate); 2.6 edits omit `input_fidelity`. Docs: `api-reference/gpt-image.md`.
- `video-generate`: **`happywan`** — Alibaba HappyWan All-in-One video (`HappyWanVideoAdapter`, `DASHSCOPE_API_KEY` + `HAPPYWAN_API_BASE_URL` workspace maas host). T2V, I2V, reference/edit/extend up to 45s. Docs: `api-reference/happywan.md`.
- `generate` / `edit`: **`nano-banana-3`** — Google Nano Banana 3 (`gemini-nano-banana-3`, GA 2026-12-08; `NanoBanana3Adapter`, `GEMINI_API_KEY`). Same surface as 2.1 with **8K** output and video-to-image via `--video`. Docs: `api-reference/nano-banana.md`.
- `video-generate`: **`fal-recast-pro`** — Fal Recast Pro person replacement (`FalRecastProAdapter`, `FAL_KEY`, queue `fal-ai/recast-pro`). Docs: `api-reference/fal-recast-pro.md`.
- `understand`: **`glm-5.4`** — Z.ai flagship multimodal understanding (`GLMUnderstandAdapter`, `ZAI_API_KEY`). Docs: `api-reference/glm.md`.
- `vton`: **`pixelcut-vton`** — Pixelcut developer virtual try-on API (`tryon.api.vton.pixelcut.PixelcutVTONAdapter`, `PIXELCUT_API_KEY`, beta `POST /v1/try-on`). Supports URL JSON and multipart local uploads; optional async job polling. No vendor open weights (local VTON remains `leffa` / `catvton`). Docs: `api-reference/pixelcut-vton.md`.
- `generate` / `edit`: **`flux3-1-image`** — Black Forest Labs FLUX 3.1 Image (`tryon.api.flux3.Flux31ImageAdapter`, `BFL_API_KEY`). `POST /v1/flux-3.1-image` with quality/fast mode, megapixel tiers to 16MP, masks, structured bounding boxes, and grounding off/auto/force. Docs: `api-reference/flux3-1-image.md`.
- `video-generate`: **`magi-2-preview`** — Sand.ai Magi-2 hosted audio-video API (`tryon.api.sandai.Magi2PreviewAdapter`, `SAND_API_KEY`). 1080p T2V/I2V, 4–30s, native audio; asset upload for I2V. Docs: `api-reference/magi-2-preview.md`. Open MAGI-2 Preview weights are not registered (8× Hopper).
- `generate` / `edit`: **`minimax-h3-image`**, **`minimax-h3-image-local`** — MiniMax H3-Image (`tryon.api.minimax.MiniMaxH3ImageAdapter`, `tryon.models.minimax_h3_image.MiniMaxH3ImageLocalAdapter`). Builds on #171 generate-only (`h3_image_adapter.py`): adds `edit` (1–16 refs), local Diffusers, planner needles, and full docs. Docs: `api-reference/minimax-h3-image.md`, `local-models/minimax-h3-image.md`.
- `understand`: **`inkling-2-mini`**, **`inkling-2-mini-local`** — Thinking Machines Inkling 2 Mini (`tryon.api.thinkingmachines.Inkling2MiniAdapter`). Tinker OpenAI chat (`TINKER_API_KEY`, multimodal with data-URI images) or local vLLM/SGLang/Ollama (`INKLING_BASE_URL`). Docs: `api-reference/inkling-2-mini.md`.
- `understand`: **`laguna-xs.2`**, **`laguna-xs.2.1`**, **`laguna-m.1`** — Poolside Laguna chat (`tryon.api.poolside.LagunaAdapter`, `POOLSIDE_API_KEY`). Text only; thinking on by default (`--no-thinking` sends `chat_template_kwargs.enable_thinking=false`). XS.2 is 33B-A3B; XS 2.1 is the successor; M.1 is 225B-A23B. Docs: `api-reference/laguna.md`.
- `understand`: **`trinity-large`**, **`trinity-large-thinking`**, **`trinity-mini`**, **`trinity-nano`** — Arcee Trinity (`tryon.api.arcee.TrinityAdapter`). Hosted Large Preview is 400B / 13B-active (`ARCEE_API_KEY`); Nano is a local vLLM/SGLang client (`TRINITY_BASE_URL`) because Arcee does not host it. Docs: `api-reference/trinity.md`.
- `generate` / `edit` / `bg-remove`: **`recraft-v3`** — Recraft V3 (`tryon.api.recraft.RecraftAdapter`, `RECRAFT_API_TOKEN`) for text-to-image, image-to-image (`--strength`), and background remove. Docs: `api-reference/recraft.md`.
- Watch doc only (no adapter): Wayve **GAIA-2** latent-diffusion world model — no public API or weights. See `advanced/gaia-2-watch.md`. Ideogram 4.0 is already `--model ideogram` (`IDEOGRAM_API_KEY`); not re-added.
- `parse`: **`granite-docling-v2-local`** and **`granite-docling-v2-vllm`** — IBM Granite Docling V2 (Apache-2.0, 500M / 2B). Page images and PDFs → DocLang via prompt `<doclang>`; export Markdown / HTML / JSON with `docling-core` (`tryon/docling_util.py`). In-process Transformers (`tryon.models.granite_docling`, needs `transformers>=5.23`) or vLLM client (`tryon.api.granite`, `GRANITE_DOCLING_BASE_URL`). No first-party hosted API. Docs: `local-models/granite-docling-v2.md`.
- `parse`: **`lightonocr-3-local`** and **`lightonocr-3-vllm`** — LightOn's Apache-2.0 LightOnOCR-3 (0.8B default, 4B via `--variant`). Page images and PDFs to markdown; `--grounding` adds labelled blocks with 0-1000 boxes (tables and charts as HTML); `--pages` for PDFs. In-process Transformers (`tryon.models.lightonocr`, needs `transformers>=5.2`) or a client for your own vLLM / SGLang server (`tryon.api.lighton`, `LIGHTONOCR_BASE_URL`). No hosted API exists. Shared helpers in `tryon/ocr.py`. Docs: `local-models/lightonocr.md`.

## [0.0.9] - 11 November 2026

**210 models** across **16 services** (up from 163 across 13), **215 MCP tools**. Three new services: `robot-act`, `detect` and `parse`.

### Added

#### ⚖️ Decision models (`decide`)
- **vLLM Semantic Router Decision 3.0**: `d3-turbo`, `d3-flash`, `d3-mini`, `d3-nano`, `d3-lite`, `d3-edge` (hosted, `DECISION_API_KEY`) and a `-local` twin for each (`tryon.api.vllm_sr`, `tryon.models.d3`); adds `box` and `track` question types
- **`mercury-decide`** (`tryon.api.inception.MercuryDecideAdapter`, `INCEPTION_API_KEY`): Inception Labs `POST /v1/decisions`, text/JSON state plus base64 image parts
- **`pplx-decider`** — Perplexity Decider v1.2 / Flash v1.2 through the first-party Decisions API (`PERPLEXITY_API_KEY`; images, `--web-grounding`), and **`pplx-decider-local`** for the open weights on SGLang
- **`clef`** — Cloudflare Clef / Clef-flash on Workers AI (`CLOUDFLARE_API_TOKEN` + `CLOUDFLARE_ACCOUNT_ID`; up to 64 questions, 4 images), and **`clef-local`** on SGLang
- **`kev-openrouter`** — Jared Palmer's Kev 4B via OpenRouter's System One endpoint (third-party; Kev has no first-party API), and **`kev-local`** for the Kev repo's own server
- **`autotrust-jev-local`** — AutoTrust JEV on the self-hosted vLLM `/v1/decide` server (no hosted API exists); one request per question, mapped onto the shared answer shape
- New generic `tryon.api.systemone.SystemOneAdapter` for any `/v1/systemone` server, plus `PerplexityDeciderAdapter`, `ClefAdapter` and `AutoTrustJevAdapter`. Docs: `api-reference/decision-models.md`

#### 🧭 Understand
- **`gemini-4-argon`** (`GEMINI_API_KEY`): Google's flagship reasoning model — agentic video processing, long decode via automatic continuation, text-only background jobs; plus allowlisted **`gemini-4-argon-cyber-permissive`** for defensive cyber work
- **`kimi-k3.1-pro`** — Moonshot's post-trained K3 successor (1M context, image + video, always-on thinking, `--reasoning-effort`), with `--kimi-model kimi-k3.1-pro-highspeed`. Reuses `KimiUnderstandAdapter`
- **`moondream-3.1`** / **`moondream-3-preview`** (`tryon.api.moondream`, `MOONDREAM_API_KEY`) query and caption, with local Photon twin **`moondream-3.1-local`**
- **`mercury-3`** (`INCEPTION_API_KEY`): Inception's text-only diffusion LLM, 1M context
- Text-only agent and coding models, named-model-only in the planner: **`beam`** (Reflection, `REFLECTION_API_KEY`), **`flint-local`** / **`flint-openrouter`** (Recursive Flint), **`sage-a1.5-local`**, **`ripple-65b-openrouter`** / **`ripple-65b-local`** (Ricursive Ripple-65B Preview, new `tryon.api.ricursive.RippleAdapter`)

#### 🎬 Image and video
- **`flux3-max`** (`video-generate`, `BFL_API_KEY`): FLUX 3 Max on BFL's `/v1/flux-3-video`; `flux3-video` gains `--version latest|max`
- **`kling-v4`** (`video-generate`): Kling 4.0 on the 2026 REST API
- **Seedream 5.0 Flash** via `generate` / `edit` `seedream --model-version seedream-5-0-flash` (`dola-seedream-5-0-flash-260915`)
- **Nano Banana video-to-image**: `generate --video` on `nano-banana-2`, `nano-banana-2.1` and `nano-banana-2-lite` (poster or thumbnail from a clip, Interactions API)
- **Cosmos 3 Nano certified NIM** (`tryon.api.nvidia.cosmos_nano`, `COSMOS3_NIM_URL`): `cosmos3-nano-t2i` (`generate`), `cosmos3-nano-v2v` (`video-generate`) and `cosmos3-nano-droid` (`robot-act`)

#### 🆕 New services
- **`robot-act`**: **`dream-1`** / **`dream-1-flash`** (Dream Labs World Action Model, `DREAM_API_KEY`) and `cosmos3-nano-droid`
- **`detect`**: Moondream 3.1 / 3 Preview / 3.1 local — boxes, points and SVG segmentation masks
- **`parse`**: **`nemotron-parse`** (NVIDIA NIM document OCR, `NVIDIA_API_KEY`) and **`nemotron-parse-local`**

#### 🔎 Embed
- **`nemotron-3.5-embed-1b`** (`NVIDIA_API_KEY`, text + document images) and **`nemotron-3.5-embed-1b-local`**

#### Docs
- New pages: `api-reference/decision-models.md`, `api-reference/ripple.md`, Gemini 4 Argon, Moondream, Mercury 3 / Mercury Decide, Nemotron embed / parse, Flint, Sage-A1.5, Dream-1, D3; Gemini Omni page updated for 1.2; Seedream table shows ModelArk ids
- Backlog (`integrate-next.md`): Inkling 2 Small, Hima ASR, VFlash and Seedream 5.5 recorded as pending, with reasons

### Changed
- **`gemini-omni` now defaults to `gemini-omni-1.2-flash`** (GA 5 Nov 2026): clips up to 15s with native audio, new `--duration` (3–15s; 1.1 and extension turns cap at 10s). `--omni-model gemini-omni-1.1-flash` keeps 1.1; Google routes 1.1 to 1.2 from 3 Dec 2026
- **`google-genai>=2.30.1`** in `setup.py` (was `>=1.52.0`), matching `requirements.txt`. The Interactions API used by Gemini Omni, Gemini 4 Argon background jobs and Nano Banana video-to-image is not in the 1.x SDK

### Fixed
- `seedream` now sends BytePlus ModelArk's published model ids: 5.0 Pro is `dola-seedream-5-0-pro-260628` (was `seedream-5-0-pro-260628`, which BytePlus does not list), 5.0 Lite is `seedream-5-0-lite-260128` and 4.5 is `seedream-4-5-251128`. Short names are unchanged
- MCP `set_api_keys` accepts `RIPPLE_BASE_URL` and `RIPPLE_MODEL`

## [0.0.8] - 19 October 2026

### Added

#### 📏 New `measure` service — Clad body sizing
- **`clad-body-photo`** and **`clad-body-questionnaire`** (`tryon.api.clad.CladBodyApiAdapter`, `CLAD_API_KEY`): hosted Clad API — photo + height (async job) or the eight-question flow → ISO 8559-1 measurements
- **`clad-body-local`** (`tryon.models.clad_body.CladBodyLocalAdapter`): Apache-2.0 `clad-body` on existing Anny/MHR param JSON (not photo reconstruction)
- MCP tools `measure_clad_body_*`; planner pins; docs `api-reference/clad-body.md`, `local-models/clad-body-local.md`

#### 🎬 FLUX 3 Image Klein, FLUX 3 Video, SANA-Sprint
- **`flux3-image-klein`** (`generate` + `edit`, `tryon.api.flux3.Flux3ImageKleinAdapter`): first-party `POST /v1/flux-3-image-klein` — distilled FLUX 3 Image sibling (seed/steps, safety 0–7, no grounding). Same `BFL_API_KEY` as `flux3-image`
- **`flux3-image-klein-local`** (`generate` + `edit`, `tryon.models.flux3_image_klein.Flux3ImageKleinLocalAdapter`): Hugging Face `ModularPipeline` for `black-forest-labs/flux-3-image-klein` (and `-klein-base` via `--model-id` / `FLUX3_IMAGE_KLEIN_MODEL_ID`)
- **`flux3-video`** (`video-generate`, `tryon.api.flux3_video.Flux3VideoAdapter`): first-party `POST /v1/flux-3-video` — t2v, i2v keyframes, v2v, draft preview and enhance. Same `BFL_API_KEY`
- **`sana-sprint`** (`generate`, local `SanaSprintAdapter`): NVLabs 1–4 step text-to-image via Diffusers `SanaSprintPipeline`

#### 🔊 New `audio-to-video` and `generate-3d` services
- **`nvidia-lipsync`** (`audio-to-video`, `LipSyncAdapter`): NVIDIA Maxine LipSync NIM via self-hosted gRPC (`LIPSYNC_GRPC_TARGET`, `LIPSYNC_CLIENT_SCRIPT`); no hosted REST
- **`trellis`** (`generate-3d`, `TrellisMeshAdapter`): Microsoft TRELLIS on `ai.api.nvidia.com` (GLB/STL; optional `TRELLIS_INFER_URL`). New runner `mesh_bytes` output kind

#### 🧭 Understand, decide, embed
- **`nemotron-3.5-super-vl`** (`understand`, `Nemotron35SuperVLUnderstandAdapter`): NVIDIA NIM `nvidia/nemotron-3.5-super-vl-120b-a12b` — image/video/text VLM with reasoning (no audio). Same `NVIDIA_API_KEY`
- **`videojev-4b`** and **`videojev-35b-a3b`** (`decide`, `tryon.models.videojev.VideoJevAdapter`): open-weight temporal grounding and multiple-choice video QA. No hosted VideoJev API
- **`gemini-embedding-2`** (`embed`, `GeminiEmbeddingAdapter`): hosted multimodal embeddings (text, images, audio, video, PDF; 3072-d, Matryoshka `--dim` 128–3072). One vector per input by default; `--aggregate` fuses inputs. `GEMINI_API_KEY`

#### Docs
- New pages: `api-reference/clad-body.md`, `api-reference/flux3-image-klein.md`, `api-reference/flux3-video.md`, `api-reference/gemini-embedding-2.md`, `local-models/clad-body-local.md`, `local-models/flux3-image-klein.md`, `local-models/videojev.md`, `advanced/new-services-backlog.md` (`segment` / `detect` still queued)
- Docs site restyled to the TryOn brand system (dark-theme footer contrast included)

## [0.0.7] - 13 October 2026

### Removed
- **Deprecated root-level wrapper scripts** (each printed a deprecation warning and forwarded to a copy elsewhere): `bg_remove.py`, `caption_images.py`, `gpt_image.py`, `image_gen.py`, `luma_image.py`, `run_ootd.py`, `sora_video.py`, `veo_video.py`, `video_gen.py`, `vton.py` (now only in `examples/legacy/`), `fashion_agent.py`, `model_swap_agent.py`, `vton_agent.py` (`examples/agents/`), `luma_video_test.py`, `test_gpt_image.py`, `test_luma.py` (`tests/legacy/`). Use the `opentryon` CLI (for example `opentryon vton --model ...`) or run the copies under `examples/` and `tests/legacy/` directly. `main.py`, `run_demo.py` and `api_server.py` are real scripts and stay for now. The BEN2, Nano Banana and Sora docs now show the `opentryon` CLI instead of the removed scripts

### Added

#### 🛡 FLUX.2-klein-4B try-on LoRA + try-on safety classifier (new `classify` service)
- **`klein-4b-tryon`** (`vton`, `tryon.models.klein_tryon.Klein4BTryOnAdapter`): `xocialize/tryon-FLUX.2-klein-4B-lora` on `FLUX.2-klein-4B` — Apache-2.0 base and LoRA (the popular klein 9B try-on LoRAs sit on a non-commercial base). Ordered inputs person, top, bottom (`--dress-image` fills both slots); the person must be clothing-agnostic or pass `--mask-image` (greyed by the adapter; no segmentation is bundled). Defaults are BFL's klein-4B settings (4 steps, guidance 1.0). v1 community LoRA (273 training tuples, no published metrics). Needs CUDA, diffusers from GitHub and peft
- **New `classify` service** with **`tryon-safety-classifier`** (`tryon.models.tryon_safety.TryOnSafetyAdapter`): Genlook's Apache-2.0 SigLIP2 classifier of what a try-on would show — `level` ok/revealing/lingerie/adult, `blocked` (P(adult) ≥ threshold, default 0.3), `subject`, `swimwear`, `ravewear` — computed over all photos of one product. Re-implements the model's inference instead of executing the repo's `tryon_safety.py`; downloads only `config.json` + `model.safetensors`, pinned to tag `v1.0`. Named-model-only in the planner
- MCP tools `vton_klein_4b_tryon`, `classify_tryon_safety_classifier`; planner pins; docs: new `local-models/klein-tryon.md` and `local-models/tryon-safety-classifier.md`; survey rows marked shipped

#### 🧵 Fashion Florence + QIE-2511 Extract-Outfit (local)
- **`fashion-florence`** (`understand`, `tryon.models.fashion_florence.FashionFlorenceAdapter`): `anushreeberlia/fashion-florence`, a MIT Florence-2-large LoRA (0.77B) that tags one clothing photo as JSON `{category, primary_color, material, style_tags}`. Single image returns flat `{tags, raw}`; several return `{results: [...]}`. CPU or GPU; `trust_remote_code` (Florence-2 custom code targets the transformers 4.4x line)
- **`qie-2511-extract-outfit`** (`edit`, `tryon.models.extract_outfit.ExtractOutfitAdapter`): Apache-2.0 LoRA `prithivMLmods/QIE-2511-Extract-Outfit` on Qwen-Image-Edit-2511 — worn outfit photo to flat studio mockup (garment extraction). Subclasses `QwenImageLocalAdapter`, attaches the LoRA before offload, trigger prompt as default; needs `peft`
- MCP tools `understand_fashion_florence`, `edit_qie_2511_extract_outfit`; planner pins `fashion florence`, `extract outfit`. Docs: new `local-models/fashion-florence.md` and `local-models/extract-outfit.md`

#### 👗 FASHN catalogue endpoints + fashion retrieval embeddings
- **FASHN catalogue endpoints** (`tryon.api.fashn.FashnAdapter`, extends `FashnVTONAdapter`; same `FASHN_API_KEY` and `/v1/run` + `/v1/status` protocol): `fashn-product-to-model`, `fashn-model-swap`, `fashn-face-to-model`, `fashn-reframe`, `fashn-edit` (`edit`), `fashn-model-create` (`generate`), `fashn-image-to-video` (`video-generate`, 5/10 s, 480p-1080p, optional `--end-image`) and `fashn-bg-remove` (`bg-remove`). Per-endpoint aspect-ratio / resolution / quality-mode / `num_images` validation; `--face-reference` identity locking. Product-to-model generates a new person and does not replace try-on (`fashn-tryon-max`). Integrated from FASHN's published docs without live calls
- **Fashion embeddings** in the `embed` service (`tryon.models.fashion_embed`): `marqo-fashionsiglip` (Apache-2.0), `moda-fashion-distilled` (MIT, image-only), `moda-pro-lite` (Apache-2.0), `zooclaw-fashionsiglip2` (Apache-2.0). Text or image queries (`--query` / `--query-image`) return cosine scores; vectors are saved to `.npz`. Needs `open_clip_torch` (ZooClaw uses transformers only)
- 12 new MCP tools (144 models, 149 tools), planner pins for all of them, docs: new `local-models/fashion-embeddings.md`, FASHN page extended, CLI / MCP / config / planner pages updated
- Backlog: the 13 Oct 2026 fashion-domain survey (Fashion Florence, Extract-Outfit, klein-4B try-on LoRA, try-on safety classifier, segmentation / measurement / 3D candidates and licence-blocked models) added to `docs/docs/community/integrate-next.md`

## [0.0.6] - 12 October 2026

### Added

#### Qwen-Image-2.1 Pro/Turbo + THX-01 decision model
- **Qwen-Image-2.1** hosted: `qwen-image-2.1-pro` and `qwen-image-2.1-turbo` on `generate`, `edit`, and `vton` (DashScope; up to 10 refs on 2.1 Pro). Also selectable via `--model qwen-image --model-version qwen-image-2.1-pro|turbo`
- **Qwen-Image-2.1** local: `qwen-image-2.1-local` and `qwen-image-2.1-turbo-local` (`QwenImage21LocalAdapter`, HF `Qwen/Qwen-Image-2.1` and `Qwen/Qwen-Image-2.1-Turbo`, Diffusers `QwenImage21Pipeline`)
- **THX-01**: hosted `decide thx-01` (`Thx01Adapter`, `HALX_API_KEY`, https://api.hal-x.ai/v1/systemone) and local `decide thx-01-local` (`pip install thx01`, weights `doofz/THX-01`, Apache-2.0). MCP provider catalog key `halx`

#### 🖼 FLUX 3 Image (BFL)
- **`flux3-image`** (`generate` + `edit`, `tryon.api.flux3.Flux3ImageAdapter`): first-party `POST /v1/flux-3-image` with aspect-ratio tiers, resolution up to `4k`, optional grounding, and up to 10 reference images on edit. Same `BFL_API_KEY` as FLUX.2 / FLUX VTO; MCP tools `generate_flux3_image` and `edit_flux3_image`; planner pins `flux 3 image`. Docs: `docs/docs/api-reference/flux3-image.md`

#### 💎 Gemini 3.8 Flash understanding + Gemini 3.8 TTS
- **`gemini-3.8-flash`** (`understand`, `tryon.api.gemini.GeminiUnderstandAdapter`): text + image + video + audio + PDF in, text out; 1M context, 65,536 max output; `--thinking-level low|medium|high` (`minimal` is rejected by the API). Large media goes through the Files API, YouTube links are passed through. First Gemini model in the `understand` service
- **`gemini-3.8-flash-tts`**, **`gemini-3.8-flash-lite-tts`** (`tts`, `GeminiTTSAdapter`): second TTS vendor. Interactions API over plain REST (independent of the installed `google-genai`), 30 prebuilt voices + custom `voice_...` ids, `--style` delivery control, inline `<sigh>`/`<short pause>` tags, WAV (default) / `audio/l16` / `mulaw` / `alaw` output, two-speaker `--dialogue`
- Same `GEMINI_API_KEY`; MCP tools `understand_gemini_3_8_flash`, `tts_gemini_3_8_flash_tts`, `tts_gemini_3_8_flash_lite_tts`; planner pins `gemini 3.8 flash`, `gemini tts` (defaults unchanged). New docs page `api-reference/gemini-3-8.md`
- Not wired: Gemini voices listing, voice design and voice replication endpoints

#### 🍌 Nano Banana 2.1 + FASHN VTON v1.5 (local)
- **Nano Banana 2.1** (`nano-banana-2.1`, `NanoBanana21Adapter`, model `gemini-nano-banana-2.1`, GA 2026-10-06): `generate` + `edit`. Successor to Nano Banana 2 (`gemini-3.1-flash-image` is deprecated upstream, no shutdown date yet); adds wide ratios `1:4`, `4:1`, `1:8`, `8:1` on top of 1K/2K/4K. `NanoBanana2Adapter` now reads its ratio set from a class attribute (behaviour unchanged). Same `GEMINI_API_KEY`; not registered under `vton`
- **FASHN VTON v1.5 local** (`fashn-vton-1.5`, `tryon.models.fashn_vton.FashnVTONLocalAdapter`): maskless pixel-space try-on, 972M parameters, **Apache-2.0** code + weights. Model-worn or flat-lay garments, `tops` / `bottoms` / `one-pieces`, 1-4 samples. ~2 GB weights auto-download (override `FASHN_VTON_WEIGHTS_DIR`); needs `pip install "git+https://github.com/fashn-AI/fashn-vton-1.5.git"` (pulls `onnxruntime-gpu`). Hosted twin remains `fashn-tryon-max` / `fashn-tryon-v1.6`
- MCP tools `generate_nano_banana_2_1`, `edit_nano_banana_2_1`, `vton_fashn_vton_1_5`; planner pins `nano banana 2.1`, `fashn vton 1.5`. Docs: new `local-models/fashn-vton.md`; Nano Banana, FASHN, CLI, MCP, configuration pages updated

#### 🧭 New `decide` + `embed` services, Claude Haiku 5.5, H3 Max Relight (Oct 2026 wave)
- **`decide` service** (calibrated yes/no, choice and score answers; shared question schema in `tryon/decision.py`)
  - `jev` — Typesafe AI Jev, `tryon.api.typesafe.JevAdapter` (`POST /v1/systemone`, `TYPESAFE_API_KEY`, optional `TYPESAFE_BASE_URL`; text/JSON only; early access, sign-ups paused 2026-09-22). New provider in the MCP Connect catalog
  - `d1-3b`, `d1-omni-600m` — Liquid AI open-weight d1 decision models, `tryon.models.liquid_d1.LiquidD1Adapter` (text/JSON + images; omni adds one 16 kHz speech clip). Needs transformers>=5.14 / 5.15 in a separate env; LFM Open License v1.0
- **`embed` service** (new `output_kind="embeddings"`: vectors saved to `.npz`, response carries shapes/labels/optional `--query` scores)
  - `embeddinggemma-2` — Google EmbeddingGemma 2 (740M; text/code/image/video/audio in one 768-d space, Matryoshka `--dim`), `tryon.models.embeddinggemma`
  - `pplx-embed-v2-late-0.6b`, `pplx-embed-v2-late-9b` — Perplexity multimodal late-interaction (multi-vector, MaxSim) retrievers, MIT, `tryon.models.pplx_embed`. Local-only: Perplexity's hosted API serves only the v1 dense models
- **Claude Haiku 5.5** (`claude-haiku-5-5`): `understand` via the first-party Anthropic Messages API, new `tryon.api.claude.ClaudeUnderstandAdapter` (text + image, `--effort`, `--no-thinking`; `anthropic>=0.75.0` added to `install_requires`)
- **MiniMax H3 Max Relight** (`fal-h3-max-relight`): Fal `minimax/h3-max/relight` — re-light a clip from a lighting-sphere image (`FalH3MaxAdapter.generate_relight`)
- Planner: named-model pins for all of the above; `decide` / `embed` are named-model-only (no intent, no default change)
- Docs: new pages `api-reference/claude.md`, `api-reference/typesafe-jev.md`, `local-models/liquid-d1.md`, `local-models/embeddinggemma.md`, `local-models/pplx-embed.md`; Fal, CLI, MCP, configuration, planner and integrate-next pages updated
- **NVIDIA PivotOPD** not integrated: it is a research method (paper only; code "coming soon", no checkpoints) — tracked as `watch` in `integrate-next`
- Studio: no capability screens yet for `decide` / `embed` (tools are live to MCP clients and the Agent chat); tracked in `integrate-next`

#### 🎬 Video — model-wave audit (Seedance 2.5, MiniMax H3, Gemini Omni 1.1 Flash, Veo 3.1, Sora 2, Cosmos 3)
- **Cosmos 3 Nano local** (`cosmos3-local`, `tryon.models.cosmos3.Cosmos3LocalAdapter`): new Path B twin of the NIM `cosmos3`, Diffusers `Cosmos3OmniPipeline`, `nvidia/Cosmos3-Nano` (BF16/CUDA, OpenMDW 1.1). Env: `COSMOS3_MODEL_ID` / `COSMOS3_MODEL_PATH`. MCP tool `video_generate_cosmos3_local`; planner pins `cosmos3-local`, `cosmos 3 local`. Docs: `docs/docs/local-models/cosmos3.md`
- **Gemini Omni 1.1 Flash**: `gemini-omni` now targets `gemini-omni-1.1-flash` (the `gemini-omni-flash-preview` endpoint was deprecated 30 Sep 2026 and the old id is rejected). New `--resolution` (360p/720p/1080p/4k) and `--video` (extend an existing clip by 3-10s)
- **Veo 3.1**: model list is now 3.1 Generate / Fast / **Lite** (Veo 3.0 was shut down 30 Jun 2026 and is rejected); `4k` resolution; central validation (1080p/4k need 8s, Lite has no 4k or reference images); `--last-image` (first+last frame) and `--reference-image` (up to 3) are reachable from the CLI/MCP. New docs page `docs/docs/api-reference/veo.md`
- **Seedance 2.5**: multimodal reference-to-video via `--reference-image` / `--reference-video` / `--reference-audio`
- **MiniMax H3**: audited — API (`minimax-h3`, `minimax-h3-max`, `fal-h3-max`) and local (`minimax-h3-local`) already shipped; no change

### Deprecated / Changed
- **Sora 2** (`sora`): OpenAI removed the Sora video API on 24 Sep 2026. The registry id and adapter are kept for backwards compatibility (adapter emits a `DeprecationWarning`; label/notes flag the removal)
- **Planner default video model changed from `sora` to `veo`** (`tryon/agents/planner/bind.py`, `catalog.py`, Studio docs)
- `gemini-omni` now targets `gemini-omni-1.1-flash` and rejects the deprecated `gemini-omni-flash-preview`; `veo` is Veo 3.1 only and rejects the shut-down Veo 3.0 ids (see the video-wave entry above)
- New core dependency `anthropic>=0.75.0` (Claude Haiku 5.5); new `[local]` dependency `thx01>=0.1.0` (`decide thx-01-local`)
- Registry grew from 90 to 132 models (137 MCP tools) across nine services; `tts`, `decide` and `embed` are new since 0.0.5

#### 🧮 Understanding — Limite 1B - Violetto (out of fashion/media scope)
- **Limite 1B - Violetto** (`LimiteAdapter` / CLI `--model limite-1b-violetto`): new local model, `tryon.models.limite`
  - Out of OpenTryOn's fashion/media scope by design -- added as a reference point for a possible future generic model gateway, not roadmapped work
  - Paradigma Inc's 1B-parameter text-only math-reasoning LLM (~2.1GB, Apache-2.0). No image/video/audio; no first-party hosted API exists
  - Single-turn use only (system + current message), `attn_implementation="sdpa"` per the model card's numerical-correctness note
  - Named-model-only: no new planner intent, no capability-default change -- `--model limite-1b-violetto` or naming it in chat
  - MCP tool `understand_limite_1b_violetto`
  - Docs: `docs/docs/local-models/limite.md` (new page)

#### 🔊 Text-to-Speech — ElevenLabs Eleven v4 / Eleven v4 Turbo (new `tts` service)
- **New `tts` service** in the CLI/MCP registry — OpenTryOn's first non-media-generation category (previously vton / generate / edit / understand / video-generate / bg-remove only). New `output_kind="audio_bytes"` in `tryon/cli/runner.py` (`_save_audio`, `_sniff_audio_extension`): output file extension is sniffed from the actual audio bytes' magic number, not the requested `--output-format`, so it's correct even for mp3/wav/opus interchangeably; headerless formats (raw PCM, µ-law, A-law) fall back to `.raw`
- **Eleven v4** (`ElevenLabsAdapter` / CLI `--model eleven-v4`) and **Eleven v4 Turbo** (`--model eleven-v4-turbo`): new first-party provider, `tryon.api.elevenlabs`
  - ElevenLabs synchronous REST API, `ELEVENLABS_API_KEY`. Text → speech audio; 90+ languages; default voice ElevenLabs' premade "Rachel" (`--voice-id` to override)
  - v4: most expressive, 10,000 char limit. v4 Turbo: ~100ms latency, adds audio tags (`[whispers]`, `[laughs]`) for delivery control
  - MCP tools `tts_eleven_v4`, `tts_eleven_v4_turbo`
  - Full planner/chat wiring: new `tts` intent in `tryon/agents/planner/plan.py` + `agent.py` classifier prompt + `bind.py` (capability default `eleven-v4`), so Studio chat can dispatch "say this out loud" style requests, same as every other service
  - Voiceover pairs naturally with `p-video-avatar`'s `--audio` input for a talking-head clip in a specific voice
  - No dedicated Studio capability screen yet (those are currently Image / VTON / Understand / Video / BG Remove) — tools are live via Agent chat / MCP as soon as the server restarts; a Studio screen is a separate `tryon-studio`-side follow-up
  - Docs: `docs/docs/api-reference/elevenlabs.md` (new page)

#### 🧠 Understanding — DeepSeek-V4.1-Flash
- **DeepSeek-V4.1-Flash** (`DeepSeekUnderstandAdapter` / CLI `--model deepseek-flash`): new first-party provider, `tryon.api.deepseek`
  - DeepSeek Platform OpenAI-compatible API, `DEEPSEEK_API_KEY`. Text/image → text (**no video**), 1M context, cheapest frontier-class VLM available
  - Thinking on by default; `--reasoning-effort none/low/high/max` (`none` disables thinking)
  - MCP tool `understand_deepseek_flash`
  - Docs: `docs/docs/api-reference/deepseek.md` (new page)

#### 🧠 Understanding — DeepSeek-VL2 / DeepSeek-OCR (local, open-weight)
- **DeepSeek-VL2** (`DeepSeekVL2Adapter` / CLI `--model deepseek-vl2`): new local model, `tryon.models.deepseek_vl2`
  - No first-party hosted API exists for this model. Default `deepseek-ai/deepseek-vl2-tiny` (single-GPU friendly); `DEEPSEEK_VL2_MODEL_ID` overrides
  - Needs DeepSeek's own `deepseek_vl2` package (not on PyPI, not part of `opentryon[local]`): `pip install "git+https://github.com/deepseek-ai/DeepSeek-VL2.git"`
  - Image + frame-sampled video (no official video recipe, same fallback as Kimi-VL/Qwen3.8 local)
  - MCP tool `understand_deepseek_vl2`
  - Docs: `docs/docs/local-models/deepseek-vl2.md` (new page)
- **DeepSeek-OCR** (`DeepSeekOCRAdapter` / CLI `--model deepseek-ocr`): new local model, `tryon.models.deepseek_ocr`
  - No first-party hosted API exists for this model. "Contexts Optical Compression" — care labels, size tags, SKU/product-copy sheets
  - Default `deepseek-ai/DeepSeek-OCR`; `DEEPSEEK_OCR_MODEL_ID` overrides. Needs `flash-attn`; model card pins newer torch/transformers than this repo's shared `opentryon[local]` pin
  - `--ocr-mode markdown|free` (not `--mode` — that name abbreviation-collides with the CLI's own `--model` selector)
  - MCP tool `understand_deepseek_ocr`
  - Docs: `docs/docs/local-models/deepseek-ocr.md` (new page)

#### 🎬 Video — Pruna P-Video-2-Pro
- **P-Video-2-Pro** (`PVideo2ProAdapter` / CLI `--model p-video-2-pro`): Pruna's fast MiniMax H3-based endpoint (launched 17 Sep 2026)
  - Same `PRUNA_API_KEY` / `PrunaClient` as `p-video`. T2V / I2V, 480p/768p, 5–15s, fixed 24fps
  - Always-on generated audio; no audio *input* (unlike `p-video`)
  - MCP tool `video_generate_p_video_2_pro`
  - Docs: `docs/docs/api-reference/pruna.md`

#### 🎬 Video — Fal H3 Max Lip Sync
- **H3 Max Lip Sync** (`FalH3MaxAdapter.generate_lip_sync` / CLI `--model fal-h3-max-lipsync`): dedicated dubbing endpoint on Fal's MiniMax H3 Max stack
  - `minimax/h3-max/lip-sync/image-to-video`, same `FAL_KEY` as `fal-h3-max`
  - Portrait + audio in (no prompt), lip-synced video out. 480P–2K (higher ceiling than T2V/I2V/R2V's 768P cap)
  - MCP tool `video_generate_fal_h3_max_lipsync`
  - Docs: `docs/docs/api-reference/fal-h3-max.md`

#### 🧠 Understanding — Qwen3.8-Omni-Flash
- **Qwen3.8-Omni-Flash** (`QwenUnderstandAdapter` / CLI `--model qwen3.8-omni-flash`): Alibaba's native omni-modal sibling to `qwen3.8-max`
  - Same `DASHSCOPE_API_KEY`; adds `--audio` (text/image/audio/video in, text out), 1M-token context
  - MCP tool `understand_qwen3_8_omni_flash`
  - Docs: `docs/docs/api-reference/qwen3.8.md`

#### 🧠 Understanding — GLM-5.3-FlashX (Zhipu / Z.ai)
- **GLM-5.3-FlashX** (`GLMUnderstandAdapter` / CLI `--model glm-5.3-flashx`): new first-party provider, `tryon.api.zai`
  - Z.ai OpenAI-compatible Chat Completions, `ZAI_API_KEY`. Text/image/video → text, 1M context, 200 tok/s serving tier
  - MCP tool `understand_glm_5_3_flashx`
  - Docs: `docs/docs/api-reference/glm.md` (new page)

#### 🧠 Understanding — Ternary Bonsai 2 27B (PrismML, local server)
- **Ternary Bonsai 2 27B** (`TernaryBonsaiAdapter` / CLI `--model ternary-bonsai-2-27b`): new local model, `tryon.models.ternary_bonsai`
  - 27B, ternary-quantized (Apache 2.0). Thin OpenAI-compatible client for the PrismML llama.cpp fork / MLX server **you run yourself** — no `opentryon[local]` / torch needed for this adapter
  - `BONSAI_BASE_URL` (default `http://127.0.0.1:8080/v1`), optional `BONSAI_API_KEY`
  - MCP tool `understand_ternary_bonsai_2_27b`
  - Docs: `docs/docs/local-models/ternary-bonsai.md` (new page)

## [0.0.5] - 14 September 2026

### Changed

- **Planner is a super agent over the live registry.** `planner_agent` still has the same MCP arguments (Studio chat unchanged). After classify, it binds a **filtered** registry slice and calls `invoke_model` — the same runner MCP model tools use. Named models in the prompt (e.g. `wan-3.0`) pin that id. VTON / model-swap are recipes (defaults + outfit-preserving prompt rewrite), not LangChain `create_agent` loops. `tryon.tools` is frozen; do not add providers there.
- **Seedance 2.5** default `--model-version seedance-2-5` maps to official ModelArk id `dreamina-seedance-2-5-260628` ([product page](https://seed.bytedance.com/en/seedance2_5)). Image-to-video first frame uses `role: first_frame`.

### Fixed

- **Planner / Studio chat:** base64 photo uploads are materialized to 2048px temp files before `invoke_model` runs, so GPT-4o no longer 429s with `Request too large` / TPM on two phone images.

### Added

#### 🎨 Image — ChatGPT Images 2.5 (Flare + Sunburst)
- **GPT Image 2.5** (`GPTImageAdapter` / CLI `--model gpt-image-2.5` and `gpt-image-2.5-sunburst`): first-party OpenAI Images API
  - Official ids `gpt-image-2.5-flare` (everyday; `--model gpt-image-2.5`) and `gpt-image-2.5-sunburst` (precision edits)
  - Same `OPENAI_API_KEY` as `--model gpt-image` (still GPT-Image-1.5). Quality adds `xhigh` / `max`
  - MCP tools `generate_gpt_image_2_5`, `edit_gpt_image_2_5`, `generate_gpt_image_2_5_sunburst`, `edit_gpt_image_2_5_sunburst`
  - Docs: `docs/docs/api-reference/gpt-image.md`

#### 🎬 Video — Fal MiniMax H3 Max (third-party)
- **Fal H3 Max** (`FalH3MaxAdapter` / CLI `--model fal-h3-max`): first third-party hoster in OpenTryOn
  - Fal queue `minimax/h3-max/{text,image,reference}-to-video`. Auth `FAL_KEY` (`FAL_API_KEY` alias)
  - T2V, first/last I2V, and reference-to-video (up to 12 refs). 480P/768P, 5–15s
  - Distinct from first-party `--model minimax-h3-max` (`MINIMAX_API_KEY`, no R2V)
  - MCP tool `video_generate_fal_h3_max`
  - Docs: `docs/docs/api-reference/fal-h3-max.md`

#### 🧠 Understanding — Tencent Hy4 preview
- **Hy4 preview** (`Hy4Adapter` / CLI `--model hy4-preview` and `hy4-preview-local`): 770B MoE text LLM ([product](https://hy.tencent.ai/research/hy4-preview))
  - Path A: Tencent Cloud TokenHub OpenAI Chat Completions (`TOKENHUB_API_KEY`, model `hy4-preview`)
  - Path B: official vLLM/SGLang Docker, then the same OpenAI client (`HY4_BASE_URL`; not in-process 770B)
  - MCP tools `understand_hy4_preview`, `understand_hy4_preview_local`
  - Docs: `docs/docs/api-reference/hy4.md`, `docs/docs/local-models/hy4.md`

#### 👗 Virtual try-on — local weights (Leffa + CatVTON)
- **Leffa** (`LeffaAdapter` / CLI `--model leffa`): CVPR 2025 dedicated local VTON ([franciszzj/Leffa](https://github.com/franciszzj/Leffa))
  - VITON-HD / DressCode checkpoints + pose transfer; MIT code (confirm HF weight card for commercial D2C)
  - MCP tool `vton_leffa`. Docs: `docs/docs/local-models/leffa.md`
- **CatVTON** (`CatVTONAdapter` / CLI `--model catvton`): ICLR 2025 concatenation VTON ([zhengchong/CatVTON](https://huggingface.co/zhengchong/CatVTON))
  - SD 1.5 inpainting + attention adapters; typically &lt;8GB @ 1024×768
  - **CC BY-NC-SA 4.0** — not for commercial D2C. MCP tool `vton_catvton`. Docs: `docs/docs/local-models/catvton.md`

#### 👗 Virtual try-on — OutfitAnyone-Plus + Photoroom
- **Alibaba OutfitAnyone-Plus** (`OutfitAnyonePlusAdapter` / CLI `--model outfitanyone-plus`): first-party DashScope `aitryon-plus`
  - Dedicated person + flat-lay try-on (top, bottoms, combo, dress). **Not** Qwen-Image composition
  - Auth: Beijing-region `DASHSCOPE_API_KEY`. Async create + poll. Local files uploaded to temp OSS
  - MCP tool `vton_outfitanyone_plus`
  - Docs: `docs/docs/api-reference/outfitanyone-plus.md`
- **Photoroom Virtual Try-On / Virtual Model** (`PhotoroomVTONAdapter` / CLI `--model photoroom-vton` and `photoroom-virtual-model`)
  - First-party Image Editing API `POST /v2/edit`. Shopper try-on **or** flat-lay → on-model
  - Auth: `PHOTOROOM_API_KEY` (`sandbox_` prefix for watermarked tests)
  - MCP tools `vton_photoroom_vton`, `vton_photoroom_virtual_model`
  - Docs: `docs/docs/api-reference/photoroom.md`

#### 👗 Virtual try-on — Google Vertex (`virtual-try-on-001`)
- **Google Virtual Try-On** (`GoogleVTONAdapter` / CLI `--model google-vton`): first-party Vertex / Gemini Enterprise `recontext_image`
  - Dedicated person + product try-on; **not** Nano Banana and **not** `GEMINI_API_KEY`
  - Auth: `GOOGLE_CLOUD_PROJECT` + Application Default Credentials (`gcloud auth application-default login` or `GOOGLE_APPLICATION_CREDENTIALS`)
  - 1–4 samples; C2PA/SynthID watermark on by default; MCP tool `vton_google_vton`
  - Docs: `docs/docs/api-reference/google-vton.md`

#### 🧠 Understand + 🎬 Video — NVIDIA NIM (Nemotron Omni, Cosmos 3)
- **Nemotron 3 Nano Omni** (`NemotronOmniUnderstandAdapter` / CLI `--model nemotron-omni`): hosted NIM chat (`nvidia/nemotron-3-nano-omni-30b-a3b-reasoning`)
  - Image, video, and audio understand; `NVIDIA_API_KEY`; thinking on by default
  - MCP tool `understand_nemotron_omni`
- **Cosmos 3 Reasoner** (`Cosmos3ReasonerAdapter` / CLI `--model cosmos3-reasoner`): physical-world VLM (`nvidia/cosmos3-nano-reasoner`)
  - Same key; MCP tool `understand_cosmos3_reasoner`
- **Cosmos 3 Generator nano** (`Cosmos3VideoAdapter` / CLI `--model cosmos3`): T2V / I2V via NIM infer (`b64_video`)
  - Optional `COSMOS3_INFER_URL` for a self-hosted Generator container
  - MCP tool `video_generate_cosmos3`
  - Docs: `docs/docs/api-reference/nvidia-nim.md`

#### 🎨 Image — P-Image-Ideogram (Pruna × Ideogram)
- **P-Image-Ideogram** (`PImageIdeogramAdapter` / CLI `--model p-image-ideogram`): Pruna predictions `Model: p-image-ideogram`
  - Same `PRUNA_API_KEY` as the rest of the P-Image family (not `IDEOGRAM_API_KEY`)
  - Five `thinking` levels (`very-low` … `very-high`, default `high`); `1K`/`2K`; prompt upsampling on by default
  - **Not** Ideogram 4.0 (`--model ideogram`). Ideogram’s first-party P-Image-Ideogram endpoint is not duplicated
  - MCP tool `generate_p_image_ideogram`; Studio Image generate after MCP restart
  - Docs: `docs/docs/api-reference/p-image-ideogram.md`

#### 🎨 Image — Muse Image (Meta Model API)
- **Muse Image** (`MuseImageAdapter` / CLI `--model muse-image`): first-party Meta Model API `muse-image-1.0`
  - Same `MODEL_API_KEY` (aliases `META_MODEL_API_KEY` / `MUSE_API_KEY`)
  - T2I, I2I / multi-ref compose, composition VTON; $0.01/image; agentic search on by default
  - **No open weights.** Muse Glimmer is a separate text VLM, not an image generator
  - MCP tools `generate_muse_image`, `edit_muse_image`, `vton_muse_image`
  - Docs: `docs/docs/api-reference/muse-image.md`
- **Muse Video is not integrable yet.** Consumer preview only ([announcement](https://ai.meta.com/blog/introducing-muse-image-muse-video-msl/)); Meta Model API has video *understanding* (Muse Spark), not video *generation*. No `--model muse-video`. Docs: `docs/docs/api-reference/muse-video.md`

#### 🎬 Video — MiniMax H3 (API + local)
- **MiniMax H3** (`MiniMaxH3Adapter` / CLI `--model minimax-h3`): first-party V2 `POST /v2/video_generation`
  - Same `MINIMAX_API_KEY` as Hailuo 2.3; **does not** reuse the Hailuo 2.3 V1 adapter
  - T2V, first/last-frame I2V, optional reference-to-video in Python; 4–15s, 768P/2K, native stereo audio
  - MCP tool `video_generate_minimax_h3`
  - Docs: `docs/docs/api-reference/minimax-h3.md`
- **MiniMax H3 Max** (`MiniMaxH3Adapter` / CLI `--model minimax-h3-max`): same V2 adapter, official `MiniMax-H3-Max`
  - Fast hosted variant: T2V / first-last I2V only (no reference-to-video), 480P/768P (no 2K), 5–15s
  - Same `MINIMAX_API_KEY`. No local twin
  - MCP tool `video_generate_minimax_h3_max`
- **MiniMax H3 local Diffusers** (`MiniMaxH3LocalAdapter` / CLI `--model minimax-h3-local`): open-weight dual-path
  - `MiniMaxAI/MiniMax-H3` via `ModularPipeline` (`t2va` / `fl2va`); 768p H3-Base (2K regenerate is not open-sourced)
  - CUDA + Diffusers from main; ComponentsManager CPU offload by default
  - Community License excludes US/EU/UK/South Korea for local weights; hosted API is globally available
  - MCP tool `video_generate_minimax_h3_local`
  - Docs: `docs/docs/local-models/minimax-h3.md`

#### 🤖 Planner — catalog-grounded help
- **`help` intent** on `planner_agent`: greetings and “what can you do?” are answered from the live `tryon.cli.registry` catalog (not a vector RAG store). `out_of_scope` no longer returns “no fashion-related inputs”.

#### 🎬 Video — Wan 3.0 hosted API
- **Alibaba Wan 3.0** (`WanVideoAdapter` / CLI `--model wan-3.0`): first-party DashScope `wan3.0-video` (preview)
  - Same `DASHSCOPE_API_KEY` / `WAN_API_BASE_URL` as `--model wan-api`
  - T2V, first-frame I2V, first-last frame, document (`--file`) and webpage (`--link`); up to 30s, 480P/720P/1080P
  - **No official open weights.** Local Wan remains `--model wan-2.2` (Diffusers TI2V-5B)
  - MCP tool `video_generate_wan_3_0`
  - Docs: `docs/docs/api-reference/wan.md`

#### 🎨 Image — Qwen-Image generate / edit / VTON
- **Qwen-Image 3.0** (`QwenImageAdapter` / CLI `--model qwen-image`): DashScope first-party T2I, I2I (1–3 refs), and person+garment virtual try-on
  - Same `DASHSCOPE_API_KEY` as Qwen3.8-Max understand and Wan video
  - Default `qwen-image-3.0-pro`; `--model-version` also accepts `qwen-image-3.0` / `qwen-image-2.0-pro` / `qwen-image-2.0`
  - Thinking + prompt rewrite on by default (`--no-thinking`, `--no-prompt-extend`)
  - MCP tools `generate_qwen_image`, `edit_qwen_image`, `vton_qwen_image`
  - Docs: `docs/docs/api-reference/qwen-image.md` — compose with `understand --model qwen3.8-max` for caption → generate / try-on
- **Qwen-Image local Diffusers** (`QwenImageLocalAdapter` / CLI `--model qwen-image-local`): open-weight dual-path
  - **T2I** default `Qwen/Qwen-Image-2512` (`QwenImagePipeline`)
  - **Edit / VTON** default `Qwen/Qwen-Image-Edit-2511` (`QwenImageEditPlusPipeline`, 1–3 refs)
  - CPU offload on by default; CUDA required; MCP `generate_qwen_image_local`, `edit_qwen_image_local`, `vton_qwen_image_local`
  - Docs: `docs/docs/local-models/qwen-image.md`

## [0.0.4] - 17 August 2026

### Added

#### 🎬 Video — new APIs + local paths
- **LTX-2.5 official API** (`tryon.api.ltx.LTXVideoAdapter`, CLI `--model ltx-2.5-api`): async V2 T2V/I2V with synced audio (`ltx-2-5-fast` / `ltx-2-5-pro`)
- **LTX-2.5 local Diffusers** (`tryon.models.ltx25.LTX25Adapter`, CLI `--model ltx-2.5`): open-weight distilled T2V/I2V on CUDA (requires Diffusers from main + HF gated access)
- **MiniMax Hailuo 2.3** (`tryon.api.minimax.HailuoVideoAdapter`, CLI `--model hailuo-2.3`): official API T2V/I2V (API-only; no open weights)
- **Alibaba Wan dual-path**: API `WanVideoAdapter` (`wan-api`) + local Diffusers `Wan22Adapter` (`wan-2.2`, default TI2V-5B)
- **Runway Gen-4.5** (`tryon.api.runway.RunwayVideoAdapter`, CLI `--model runway-gen4.5`): official API T2V/I2V (API-only; no open weights)

#### 🧠 Understanding — Qwen3.8 dual-path
- **Qwen3.8 dual-path (understand)**: Alibaba’s native multimodal flagship family for text + image + video → text
  - **API** `QwenUnderstandAdapter` / CLI `--model qwen3.8-max` (DashScope OpenAI-compatible; `DASHSCOPE_API_KEY`)
  - **Local** `Qwen38Adapter` / CLI `--model qwen3.8` (default HF `Qwen/Qwen3.8-27B`; optional `QWEN38_MODEL_ID`)
  - Capabilities exposed via OpenTryOn: image & video understanding, thinking mode (`enable_thinking` / `--no-thinking`), reasoning depth (`reasoning_effort`: `xhigh` | `medium` | `low`)
  - Docs: `docs/docs/api-reference/qwen3.8.md`, `docs/docs/local-models/qwen3.8.md`; MCP tools `understand_qwen3_8_max`, `understand_qwen3_8`

#### 📘 Docs / agent DX
- **Model integration guidelines** for agents: `docs/docs/advanced/model-integration-guidelines.md` (Path A first-party API vs Path B local/HF/Ollama/LM Studio/Unsloth)
- Expanded CLI, MCP, env.template, and local-models docs for the new providers

## [0.0.3] - 2 August 2026

### Added

#### 🎬 Video / 🎨 Image — new provider models
- **ByteDance Seedance 2.5** (`tryon.api.byteplus.SeedanceAdapter`): ModelArk id `dreamina-seedance-2-5-260628` (CLI `--model-version seedance-2-5`). Product: [Seedance 2.5](https://seed.bytedance.com/en/seedance2_5).
- **ByteDance Seedream 5.0 Pro** (`SeedreamAdapter`): ModelArk image generate + edit/multi-ref (`opentryon generate|edit --model seedream`)
- **Luma Ray 3.2** (`tryon.api.lumaAI.LumaRay32Adapter`): Agents API T2V/I2V with HDR (`opentryon video-generate --model luma-ray-3.2`)
- **Kling 3.0 / 3.0 Omni / 2.5 Turbo** (`tryon.api.kling_video.KlingVideoAdapter`): official Open Platform video endpoints (`kling-v3`, `kling-v3-omni`, `kling-v2-5-turbo`)
- **xAI Grok Imagine Video 1.5** + **Image Quality** (`tryon.api.xai`)
- **Ideogram 4.0** (`tryon.api.ideogram.IdeogramAdapter`) with TURBO/DEFAULT/QUALITY rendering speeds
- **Pruna** (`tryon.api.pruna`): shared `PrunaClient` plus `p-image`, `p-image-edit`, `p-image-upscale`, `p-video`, `p-video-replace`, `p-video-avatar`, `p-video-animate` (try-on remains `vton --model p-image-tryon` and reuses the shared client)
- Postman collection (`postman/opentryon-media.postman_collection.json`) and OpenAPI snapshot (`openapi/opentryon-media.openapi.yaml`) for the new media models
- Docs pages under `docs/docs/api-reference/` for Seedance/Seedream, Kling Video, Luma Ray 3.2, Grok Imagine, Ideogram, expanded Pruna

### Changed

#### 🎨 Demos
- **The aggregated Next.js/Tailwind web UI has moved out of this repo.** `demo/virtual-tryon`, `demo/fashion-prompt-builder`, and `demo/tryon-agent` (the combined dashboard prototype) are removed; that UI now lives in the standalone [`tryon-studio`](https://github.com/tryonlabs/tryon-studio) app, which talks to `opentryon` exclusively over the MCP server (see below) so the two repos stay independently releasable
- `demo/` now contains only the Gradio demos (`extract_garment`, `model_swap`, `outfit_generator`) -- this package's own demos are Gradio apps and Jupyter notebooks, not a hosted web frontend
- Added `notebooks/virtual_tryon_demo.ipynb`, a runnable, dependency-light walkthrough of `tryon.cli.runner.invoke_model()` for the `vton` service (dry-run by default, no API key required to execute)

### Added (earlier in 0.0.3 cycle)

#### 🔌 MCP Server
- **Rebuilt `mcp-server/` on [FastMCP](https://gofastmcp.com) 3.x** (up from the low-level `mcp` SDK), replacing ~15 hand-written tool wrappers with 27 tools generated dynamically from `tryon.cli.registry` -- every model reachable via the `opentryon` CLI (Kimi, FLUX VTO/2, GPT Image, Sora, Veo, Nano Banana, BEN2, etc.) is now automatically exposed as an MCP tool, and new registry entries need zero MCP-server changes to show up
- New `tryon.cli.runner.invoke_model()`: a kwargs-based, non-argv equivalent of the CLI's `run_service()`, shared by both the CLI and the MCP server so they can never drift apart; always returns a structured `{"success": ...}` dict instead of raising
- Two discovery tools, `list_opentryon_tools` and `opentryon_status`, report live per-model configuration/readiness straight from the registry and the loaded `.env`
- Every generated tool supports `dry_run` (preview the resolved adapter call, no API/GPU cost) and `output_dir`, matching the CLI's `--dry-run`/`--output-dir` flags
- `mcp-server/test_server.py`: offline test suite covering tool/registry parity, schema generation (required fields, `choices` -> enum), dry-run calls across all six services, and `alt_method_on_image` switching (veo/sora/luma-video)
- `invoke_model()` / `run_service()` results for `images`/`image_bytes` outputs now include an `images_base64` list alongside `output_paths`, so remote MCP clients (e.g. a web frontend calling the server over the `http` transport) can render results directly without needing filesystem access to the server's `output_dir`

#### 🖥️ Unified CLI
- **`opentryon` command-line interface**: Installable console script exposing every adapter through `opentryon <service> --model <model> [params...]` (services: `vton`, `generate`, `edit`, `understand`, `video-generate`, `bg-remove`)
- Data-driven model registry (`tryon/cli/registry.py`) with two-stage argument parsing, `--dry-run`, and automatic `local`-extra detection
- `pip install opentryon[local]` extra to keep the core install lightweight while still supporting GPU-only models

#### 🧠 Multimodal Understanding
- **Kimi K2.6 & K2.7 Code (Moonshot AI)**: General-purpose text, image, and video understanding via the hosted API (`tryon.api.kimi.KimiUnderstandAdapter`), plus an open-weight local counterpart (`tryon.models.kimi_vl.KimiVLAdapter`, based on `moonshotai/Kimi-VL-A3B-Thinking-2506`)
  - Available in the CLI as `opentryon understand --model kimi-k2.6 / kimi-k2.7-code / kimi-vl`
  - Extends OpenTryOn's understanding capabilities beyond the fashion domain (documents, UI screenshots, general photography, etc.)

#### 👗 Virtual Try-On / 🎨 Image Generation
- **Pruna P-Image-Try-On** (`tryon.api.vton.PImageTryOnAdapter`): multi-garment virtual try-on -- fits up to 11 garment reference images onto a person photo in a single call. Available as `opentryon vton --model p-image-tryon` and the `vton_p_image_tryon` MCP tool. Lives under `tryon/api/vton/` (a use-case directory) rather than a new `tryon/api/pruna/` package -- see the updated "Decide where the adapter lives" section of `docs/docs/advanced/new-model-checklist.md` for the rationale (avoids one top-level vendor directory per new single-purpose provider)
- **Nano Banana 2 Lite** (`tryon.api.nano_banana.NanoBanana2LiteAdapter`, `gemini-3.1-flash-lite-image`): Google's fastest/cheapest Gemini image tier (1K resolution only). Registered under `generate` and `edit` (`opentryon generate|edit --model nano-banana-2-lite`), and under `vton` (`opentryon vton --model nano-banana-2-lite`) via a new `generate_virtual_tryon()` convenience method that composes a garment onto a person via multi-image composition -- a fast/cheap option, not the highest-fidelity one
- **FASHN AI Virtual Try-On** (`tryon.api.vton.FashnVTONAdapter`): fashion-focused try-on via FASHN's universal `/v1/run` API. Registered as `opentryon vton --model fashn-tryon-max` (recommended high-fidelity, up to 4K, prompt-based styling) and `opentryon vton --model fashn-tryon-v1.6` (fast/cheap real-time e-commerce). Also lives under `tryon/api/vton/`

#### 🎬 Video Generation
- **Gemini Omni Flash** (`tryon.api.omni.GeminiOmniAdapter`, `gemini-omni-flash-preview`): multimodal video generation and conversational editing via the Interactions API. Available as `opentryon video-generate --model gemini-omni` (text-to-video; pass `--image` for image-to-video; pass `--previous-interaction-id` for multi-turn edits). Uses the same `GEMINI_API_KEY` as Nano Banana / Veo

### Fixed
- Lazy (PEP 562) attribute loading for `tryon.api` so importing one adapter no longer transitively imports every adapter's dependencies (e.g. `torch`/`timm` for BEN2)
- Missing comma in `setup.py` `install_requires` that merged two dependency strings into one invalid requirement
- Missing `openai` dependency for GPT-Image/Sora adapters
- `tryon.api.nano_banana` adapters (`NanoBananaAdapter`, `NanoBananaProAdapter`, `NanoBanana2Adapter`) were decoding Gemini image responses with `part.as_image()`, which returns a `google.genai.types.Image` (a pydantic model), not a `PIL.Image.Image`, on `google-genai>=2.x` -- broke `.size`/`.mode` access and anything expecting a real PIL Image downstream (CLI/MCP output saving, notebooks, etc.). Now decodes `part.inline_data.data` directly via `PIL.Image.open()`

## [0.0.2] - 27 December 2025

### Added

#### 🎨 Image Generation
- **OpenAI GPT-Image Integration**: Added support for OpenAI's GPT-Image models
  - GPT-Image-1: High-quality image generation and editing
  - GPT-Image-1.5: Enhanced version with improved quality, better prompt understanding, and improved consistency
  - Support for text-to-image, image-to-image editing, multi-image composition, and mask-based editing
  - Background control, quality settings, and multiple output images
  - Full documentation and examples

#### 🎬 Video Generation
- **OpenAI Sora Video Generation**: Added support for OpenAI's Sora video models
  - Sora 2: Fast, high-quality video generation
  - Sora 2 Pro: Enhanced quality with superior temporal consistency
  - Text-to-video and image-to-video generation
  - Support for 4, 8, and 12-second videos with multiple resolutions (720p to Full HD)
  - Synchronous (blocking) and asynchronous (callback-based) wait modes
  - Progress tracking and status monitoring
  - Comprehensive documentation

- **Google Veo 3 Video Generation**: Added support for Google's Veo 3 video generation model
  - Generate high-quality, cinematic videos from text or images
  - Realistic motion and temporal consistency
  - Fine-grained control over style and camera dynamics
  - Full API integration with detailed documentation

#### 🤖 AI Agents
- **Virtual Try-On Agent (VTOnAgent)**: New LangChain-based AI agent for intelligent virtual try-on operations
  - Intelligent agent that can analyze prompts and automatically select appropriate models
  - Support for multiple virtual try-on providers (Kling AI, Segmind, Nova Canvas)
  - Tool-based architecture for flexible model selection
  - Comprehensive documentation and usage examples

- **Model Swap Agent (ModelSwapAgent)**: New AI agent for replacing models while preserving outfits
  - Automatically swaps models in images while maintaining outfit consistency
  - Support for multiple image generation models (Nano Banana, Nano Banana Pro, FLUX 2 Pro, FLUX 2 Flex)
  - Intelligent prompt engineering for model swapping
  - Full documentation with examples

#### 📚 Documentation & Infrastructure
- Added comprehensive documentation for all new features
- Created issue and PR templates for better contribution workflow
- Added security policy (SECURITY.md)
- Enhanced documentation with detailed API references
- Added quickstart guides for new features

### Changed
- Updated README.md with information about new features
- Enhanced project structure to accommodate new modules
- Improved code organization with new API adapters and agents

### Fixed
- Fixed broken link in fashion-prompt-builder documentation

## [0.0.1] - 16 December 2025

### Added
- Initial release of OpenTryOn
- Virtual Try-On support (Amazon Nova Canvas, Kling AI, Segmind)
- Image Generation (Nano Banana, FLUX.2, Luma AI)
- Video Generation (Luma AI Dream Machine)
- Datasets module (Fashion-MNIST, VITON-HD)
- Garment preprocessing and segmentation
- Pose estimation
- Interactive demos
- Complete documentation

[0.0.8]: https://github.com/tryonlabs/opentryon/releases/tag/v0.0.8
[0.0.7]: https://github.com/tryonlabs/opentryon/releases/tag/v0.0.7
[0.0.6]: https://github.com/tryonlabs/opentryon/releases/tag/v0.0.6
[0.0.5]: https://github.com/tryonlabs/opentryon/releases/tag/v0.0.5
[0.0.4]: https://github.com/tryonlabs/opentryon/releases/tag/v0.0.4
[0.0.3]: https://github.com/tryonlabs/opentryon/releases/tag/v0.0.3
[0.0.2]: https://github.com/tryonlabs/opentryon/releases/tag/v0.0.2
[0.0.1]: https://github.com/tryonlabs/opentryon/releases/tag/v0.0.1

