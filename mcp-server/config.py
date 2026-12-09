"""Environment configuration for the OpenTryOn MCP server.

Loads the parent repo's ``.env`` (same file the ``opentryon`` CLI and the
adapters themselves read via ``python-dotenv``/``os.getenv``) and derives a
readiness report straight from :data:`tryon.cli.registry.SERVICES`, so this
never drifts out of sync with which models actually need which keys.
"""

from __future__ import annotations

import os
import re
import stat
from collections import defaultdict
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

from dotenv import load_dotenv

_PARENT_DIR = Path(__file__).resolve().parent.parent
_DEFAULT_ENV_PATH = _PARENT_DIR / ".env"
_ENV_NAME_RE = re.compile(r"^[A-Z][A-Z0-9_]*$")

# Aliases documented in env.template plus planner-only secrets that are not
# always present as a registry ``env_hint``.
_EXTRA_ENV_NAMES = (
    "OPENTRYON_AGENT_LLM_API_KEY",
    "ANTHROPIC_API_KEY",
    "GOOGLE_API_KEY",
    "GOOGLE_CLOUD_LOCATION",
    "GOOGLE_APPLICATION_CREDENTIALS",
    "BYTEPLUS_ARK_API_KEY",
    "TENCENT_TOKENHUB_API_KEY",
    "WAN_API_KEY",
    "RUNWAY_API_KEY",
    "META_MODEL_API_KEY",
    "MUSE_API_KEY",
    "FAL_API_KEY",
    "OPENROUTER_API_KEY",
    "FLINT_BASE_URL",
    "SAGE_A15_BASE_URL",
    "NEMOTRON_EMBED_BASE_URL",
    "NEMOTRON_PARSE_BASE_URL",
    "TINKER_API_KEY",
    "TINKER_BASE_URL",
    "INKLING_BASE_URL",
    "LIGHTONOCR_BASE_URL",
    "LIGHTONOCR_MODEL",
    "LIGHTONOCR_API_KEY",
    "LIGHTONOCR_MODEL_ID",
    "RIPPLE_BASE_URL",
    "RIPPLE_MODEL",
    "PERPLEXITY_BASE_URL",
    "KEV_BASE_URL",
    "KEV_API_KEY",
    "CLEF_BASE_URL",
    "PPLX_DECIDER_BASE_URL",
    "AUTOTRUST_JEV_BASE_URL",
    "AUTOTRUST_JEV_API_KEY",
    "ARCEEAI_API_KEY",
    "ARCEE_BASE_URL",
    "POOLSIDE_BASE_URL",
    "TRINITY_BASE_URL",
    "TRINITY_API_KEY",
    "RECRAFT_API_KEY",
    "RECRAFT_BASE_URL",
)

# Registry env_hint name -> names that also count as configured (adapter aliases).
_VAR_ALIASES: Dict[str, Tuple[str, ...]] = {
    "MODEL_API_KEY": ("MODEL_API_KEY", "META_MODEL_API_KEY", "MUSE_API_KEY"),
    "TOKENHUB_API_KEY": ("TOKENHUB_API_KEY", "TENCENT_TOKENHUB_API_KEY"),
    "FAL_KEY": ("FAL_KEY", "FAL_API_KEY"),
    "ARCEE_API_KEY": ("ARCEE_API_KEY", "ARCEEAI_API_KEY"),
    "RECRAFT_API_TOKEN": ("RECRAFT_API_TOKEN", "RECRAFT_API_KEY"),
}

# (id, label, docs_url, env var names, optional notes). Order is the Connect rail.
_PROVIDER_CATALOG: Tuple[Tuple[str, str, str, Tuple[str, ...], str], ...] = (
    (
        "agent",
        "Studio chat (planner)",
        "https://tryonlabs.github.io/opentryon/docs/agents/planner-agent",
        ("OPENTRYON_AGENT_LLM_API_KEY",),
        "Optional override. Chat uses OPENAI_API_KEY, ANTHROPIC_API_KEY, or "
        "GEMINI_API_KEY based on OPENTRYON_AGENT_LLM_PROVIDER.",
    ),
    (
        "openai",
        "OpenAI",
        "https://platform.openai.com/api-keys",
        ("OPENAI_API_KEY",),
        "Also used by Studio chat when OPENTRYON_AGENT_LLM_PROVIDER=openai.",
    ),
    (
        "anthropic",
        "Anthropic",
        "https://console.anthropic.com/settings/keys",
        ("ANTHROPIC_API_KEY",),
        "Used by Studio chat when OPENTRYON_AGENT_LLM_PROVIDER=anthropic.",
    ),
    (
        "gemini",
        "Google Gemini",
        "https://aistudio.google.com/app/apikey",
        ("GEMINI_API_KEY",),
        "Also used by Studio chat when OPENTRYON_AGENT_LLM_PROVIDER=google. "
        "Unlocks understand gemini-3.8-flash, gemini-4-argon (+ cyber-permissive when allowlisted), "
        "TTS, embeddings, Nano Banana (incl. video-to-image on 2/2.1/2-lite), Veo, Omni. "
        "Does not unlock Vertex Virtual Try-On (google-vton).",
    ),
    (
        "photoroom",
        "Photoroom",
        "https://app.photoroom.com/api",
        ("PHOTOROOM_API_KEY",),
        "Image Editing API Plus. Unlocks photoroom-vton (shopper try-on) and "
        "photoroom-virtual-model (flat-lay → on-model). Prefix the key with "
        "sandbox_ for watermarked tests.",
    ),
    (
        "pixelcut",
        "Pixelcut",
        "https://www.pixelcut.ai/developer-settings",
        ("PIXELCUT_API_KEY",),
        "Developer API (beta try-on, bg remove, upscale). Unlocks pixelcut-vton. "
        "No open try-on weights from Pixelcut — use leffa/catvton locally.",
    ),
    (
        "vertex",
        "Google Vertex Virtual Try-On",
        "https://docs.cloud.google.com/vertex-ai/generative-ai/docs/models/imagen/virtual-try-on-001",
        ("GOOGLE_CLOUD_PROJECT",),
        "GCP project id, not GEMINI_API_KEY. Also run "
        "`gcloud auth application-default login` (or set "
        "GOOGLE_APPLICATION_CREDENTIALS). Optional GOOGLE_CLOUD_LOCATION "
        "(default global).",
    ),
    (
        "meta",
        "Muse Image (Meta)",
        "https://dev.meta.ai/docs/authentication",
        ("MODEL_API_KEY",),
        "Official env name for Muse Image (generate, edit, composition VTON). "
        "META_MODEL_API_KEY / MUSE_API_KEY also work. Muse Video has no API yet.",
    ),
    (
        "sandai",
        "Sand.ai Magi-2",
        "https://platform.sand.ai/docs/get-started/",
        ("SAND_API_KEY",),
        "Hosted 1080p audio-video (video-generate --model magi-2-preview). "
        "Open MAGI-2 Preview weights are not registered locally.",
    ),
    (
        "minimax",
        "MiniMax (Hailuo 2.3 / H3 / H3 Max)",
        "https://platform.minimax.io/user-center/basic-information/interface-key",
        ("MINIMAX_API_KEY",),
        "One key for Hailuo 2.3, MiniMax H3, and H3 Max video. Local H3 needs no key. "
        "Fal-hosted H3 Max is a separate key (FAL_KEY / fal-h3-max).",
    ),
    (
        "fal",
        "Fal (H3 Max)",
        "https://fal.ai/dashboard/keys",
        ("FAL_KEY",),
        "First third-party hoster in OpenTryOn. Unlocks fal-h3-max (T2V / I2V / R2V) and "
        "fal-h3-max-lipsync (image + audio dubbing). Official MiniMax H3 Max remains "
        "MINIMAX_API_KEY. FAL_API_KEY is an alias.",
    ),
    (
        "openrouter",
        "OpenRouter",
        "https://openrouter.ai/keys",
        ("OPENROUTER_API_KEY",),
        "Optional hosted path for Recursive Flint, Ricursive Ripple-65B and Jared Palmer's Kev "
        "(understand flint-openrouter / ripple-65b-openrouter, decide kev-openrouter). "
        "Not used for fashion media generation.",
    ),
    (
        "moondream",
        "Moondream",
        "https://moondream.ai",
        ("MOONDREAM_API_KEY",),
        "Unlocks understand and detect for moondream-3.1 and moondream-3-preview "
        "(query, caption, boxes, points, SVG segment). Optional MOONDREAM_BASE_URL. "
        "moondream-3.1-local uses Photon (pip install moondream) and does not need this key.",
    ),
    (
        "moonshot",
        "Moonshot (Kimi)",
        "https://platform.kimi.ai/console/api-keys",
        ("MOONSHOT_API_KEY",),
        "",
    ),
    (
        "nvidia",
        "NVIDIA NIM (Nemotron / Cosmos)",
        "https://build.nvidia.com",
        ("NVIDIA_API_KEY",),
        "One key for Nemotron Omni / Nemotron 3.5 Super VL understand, Nemotron 3.5 Embed, "
        "Nemotron Parse, Cosmos 3 Reasoner understand, Cosmos 3 Generator video, and TRELLIS "
        "generate-3d (hosted infer). Optional NEMOTRON_EMBED_BASE_URL / NEMOTRON_PARSE_BASE_URL "
        "for local NIM twins. Optional "
        "COSMOS3_INFER_URL / TRELLIS_INFER_URL for self-hosted NIMs. LipSync "
        "(audio-to-video nvidia-lipsync) is self-hosted gRPC — set LIPSYNC_GRPC_TARGET "
        "and LIPSYNC_CLIENT_SCRIPT; key is for NGC when pulling the NIM image.",
    ),
    (
        "bfl",
        "Black Forest Labs",
        "https://docs.bfl.ai/",
        ("BFL_API_KEY",),
        "FLUX.2, FLUX 3 Image (flux3-image), FLUX 3 Image Klein (flux3-image-klein), "
        "FLUX 3 Video (flux3-video), FLUX 3 Max (flux3-max), and FLUX VTO.",
    ),
    (
        "clad",
        "Clad (body model API)",
        "https://clad.you/developers",
        ("CLAD_API_KEY",),
        "Unlocks measure clad-body-photo and clad-body-questionnaire (ISO 8559-1 sizing). "
        "Optional CLAD_API_BASE_URL (default https://api.clad.you).",
    ),
    (
        "kling",
        "Kling AI",
        "https://kling.ai/document-api/guides/get-started/overview",
        ("KLING_AI_API_KEY", "KLING_AI_SECRET_KEY"),
        "Both values are required.",
    ),
    (
        "dashscope",
        "Alibaba DashScope",
        "https://www.alibabacloud.com/help/en/model-studio/get-api-key",
        ("DASHSCOPE_API_KEY",),
        "Same key for Qwen3.8-Max, Qwen3.8-Omni-Flash, Qwen-Image, and Wan. OutfitAnyone-Plus "
        "(outfitanyone-plus / aitryon-plus) needs a China Beijing-region key.",
    ),
    (
        "zai",
        "Z.ai (Zhipu GLM)",
        "https://docs.z.ai/api-reference/introduction",
        ("ZAI_API_KEY",),
        "Unlocks understand glm-5.3-flashx (text/image/video, 200 tok/s serving tier).",
    ),
    (
        "reflection",
        "Reflection (Beam)",
        "https://developers.reflection.ai/models",
        ("REFLECTION_API_KEY",),
        "Unlocks understand beam (Beam-1.0-501B-A23B). Text chat only; reasoning always on. "
        "Optional REFLECTION_BASE_URL (default https://api.reflection.ai/openai/v1).",
    ),
    (
        "poolside",
        "Poolside (Laguna)",
        "https://docs.poolside.ai/",
        ("POOLSIDE_API_KEY",),
        "Unlocks understand laguna-xs.2, laguna-xs.2.1, and laguna-m.1. Text chat only; "
        "thinking on by default. Optional POOLSIDE_BASE_URL "
        "(default https://inference.poolside.ai/v1).",
    ),
    (
        "arcee",
        "Arcee (Trinity)",
        "https://docs.arcee.ai/",
        ("ARCEE_API_KEY",),
        "Unlocks understand trinity-large (400B Preview), trinity-large-thinking, and "
        "trinity-mini. trinity-nano is a local vLLM/SGLang client (TRINITY_BASE_URL), "
        "not this key. Optional ARCEE_BASE_URL (default https://api.arcee.ai/api/v1). "
        "ARCEEAI_API_KEY is an alias.",
    ),
    (
        "recraft",
        "Recraft",
        "https://www.recraft.ai/docs",
        ("RECRAFT_API_TOKEN",),
        "Unlocks generate / edit / bg-remove recraft-v3. Optional RECRAFT_BASE_URL "
        "(default https://external.api.recraft.ai/v1). RECRAFT_API_KEY is an alias.",
    ),
    (
        "deepseek",
        "DeepSeek",
        "https://api-docs.deepseek.com/quick_start/pricing/",
        ("DEEPSEEK_API_KEY",),
        "Unlocks understand deepseek-flash (text/image, no video). Cheapest frontier-class VLM available.",
    ),
    (
        "inception",
        "Inception Labs (Mercury)",
        "https://docs.inceptionlabs.ai/get-started/models",
        ("INCEPTION_API_KEY",),
        "Unlocks understand mercury-3 (diffusion LLM chat) and decide mercury-decide "
        "(POST /v1/decisions; text/JSON + base64 images). "
        "Optional INCEPTION_BASE_URL (default https://api.inceptionlabs.ai/v1).",
    ),
    (
        "elevenlabs",
        "ElevenLabs",
        "https://elevenlabs.io/app/settings/api-keys",
        ("ELEVENLABS_API_KEY",),
        "Unlocks tts eleven-v4 / eleven-v4-turbo (text-to-speech). OpenTryOn's first tts service model.",
    ),
    (
        "typesafe",
        "Typesafe AI (Jev)",
        "https://console.typesafe.ai",
        ("TYPESAFE_API_KEY",),
        "Unlocks decide jev (hosted System One decision model, text/JSON). Early access -- new "
        "sign-ups were paused on 2026-09-22. Optional TYPESAFE_BASE_URL for an OpenRouter/Vercel/"
        "DigitalOcean-compatible gateway.",
    ),
    (
        "perplexity",
        "Perplexity (Decider)",
        "https://www.perplexity.ai/account/api/keys",
        ("PERPLEXITY_API_KEY",),
        "Unlocks decide pplx-decider (hosted Perplexity Decisions API: pplx-decider-v1.2 / "
        "pplx-decider-flash-v1.2, text + images, optional web grounding).",
    ),
    (
        "cloudflare",
        "Cloudflare Workers AI (Clef)",
        "https://dash.cloudflare.com/profile/api-tokens",
        ("CLOUDFLARE_API_TOKEN", "CLOUDFLARE_ACCOUNT_ID"),
        "Unlocks decide clef (Clef / Clef-flash decision models on Workers AI, text + images). Needs a "
        "Workers AI API token and your account id.",
    ),
    (
        "halx",
        "HAL-X (THX-01)",
        "https://api.hal-x.ai/docs/thx-01/",
        ("HALX_API_KEY",),
        "Unlocks decide thx-01 (hosted 322M decision model; TypeSafe System One compatible). "
        "Open weights: decide thx-01-local (pip install thx01).",
    ),
    (
        "dreamlabs",
        "Dream Labs (Dream-1 robot policy)",
        "https://dreamlabs.ai/research/dream-1/",
        ("DREAM_API_KEY",),
        "Unlocks robot-act dream-1 and dream-1-flash (World Action Model via dreamlabs-client). "
        "Optional DREAM_GATEWAY_URL / DREAM_API_URL / DREAM_DATA_URL or ~/.dreamlabs/credentials.",
    ),
    (
        "vllm-sr",
        "vLLM Semantic Router (Decision 3.0)",
        "https://decision.vllm-sr.ai/",
        ("DECISION_API_KEY",),
        "Unlocks decide d3-turbo / d3-flash / d3-mini / d3-nano / d3-lite / d3-edge on the free "
        "hosted API (multimodal System One: text, images, video, box, track). Optional "
        "DECISION_BASE_URL (default https://decision.vllm-sr.ai). Local twins: d3-*-local.",
    ),
    (
        "aws",
        "Amazon Bedrock",
        "https://console.aws.amazon.com/bedrock/",
        ("AWS_ACCESS_KEY_ID", "AWS_SECRET_ACCESS_KEY"),
        "Both values are required.",
    ),
    (
        "fashn",
        "FASHN AI",
        "https://app.fashn.ai/api",
        ("FASHN_API_KEY",),
        "Unlocks vton fashn-tryon-max / fashn-tryon-v1.6 plus the catalogue endpoints: fashn-product-to-model, "
        "fashn-model-create, fashn-model-swap, fashn-face-to-model, fashn-reframe, fashn-edit, "
        "fashn-image-to-video and fashn-bg-remove.",
    ),
    (
        "pruna",
        "Pruna AI",
        "https://dashboard.pruna.ai/login",
        ("PRUNA_API_KEY",),
        "P-Image, P-Image-Ideogram, P-Image-Edit, try-on, and P-Video family "
        "(p-video, p-video-2-pro, p-video-replace, p-video-avatar, p-video-animate).",
    ),
    (
        "segmind",
        "Segmind",
        "https://www.segmind.com/",
        ("SEGMIND_API_KEY",),
        "",
    ),
    (
        "luma",
        "Luma AI",
        "https://lumalabs.ai/dream-machine/api",
        ("LUMA_AI_API_KEY",),
        "",
    ),
    (
        "luma-agents",
        "Luma Agents",
        "https://platform.lumalabs.ai/",
        ("LUMA_AGENTS_API_KEY",),
        "Preferred for Ray 3.2.",
    ),
    (
        "ark",
        "BytePlus ModelArk",
        "https://console.byteplus.com/",
        ("ARK_API_KEY",),
        "",
    ),
    (
        "tinker",
        "Thinking Machines (Tinker / Inkling)",
        "https://tinker-docs.thinkingmachines.ai/inference/openai/overview/",
        ("TINKER_API_KEY",),
        "Unlocks understand inkling-2-mini. Optional TINKER_BASE_URL. "
        "Local weights: inkling-2-mini-local (INKLING_BASE_URL).",
    ),
    (
        "tokenhub",
        "Tencent TokenHub (Hy4 preview)",
        "https://www.tencentcloud.com/document/product/1300/80695",
        ("TOKENHUB_API_KEY",),
        "OpenAI-compatible Chat Completions. Unlocks understand hy4-preview. "
        "Optional TOKENHUB_BASE_URL (default tokenhub-intl). TENCENT_TOKENHUB_API_KEY also works. "
        "hy4-preview-local needs a local vLLM/SGLang server, not this key.",
    ),
    (
        "xai",
        "xAI",
        "https://console.x.ai/",
        ("XAI_API_KEY",),
        "",
    ),
    (
        "ideogram",
        "Ideogram",
        "https://developer.ideogram.ai/",
        ("IDEOGRAM_API_KEY",),
        "",
    ),
    (
        "ltx",
        "LTX (Lightricks)",
        "https://console.ltx.io",
        ("LTX_API_KEY",),
        "",
    ),
    (
        "runway",
        "Runway",
        "https://dev.runwayml.com/",
        ("RUNWAYML_API_SECRET",),
        "",
    ),
)

if _DEFAULT_ENV_PATH.exists():
    load_dotenv(_DEFAULT_ENV_PATH)


def env_file_path() -> Path:
    """``.env`` written by ``set_api_keys``. Override with ``OPENTRYON_ENV_PATH``."""
    override = (os.getenv("OPENTRYON_ENV_PATH") or "").strip()
    if override:
        return Path(override).expanduser().resolve()
    return _DEFAULT_ENV_PATH


def env_names_from_hint(env_hint: Optional[str]) -> List[str]:
    if not env_hint:
        return []
    return [part.strip() for part in env_hint.split("/") if part.strip()]


def is_configured(env_hint: Optional[str]) -> Optional[bool]:
    """Return True/False for whether the env var(s) in ``env_hint`` (e.g.
    ``"AWS_ACCESS_KEY_ID / AWS_SECRET_ACCESS_KEY"``) are all set, or None if
    the model needs no API key at all (local/open-weight models)."""
    names = env_names_from_hint(env_hint)
    if not names:
        return None
    return all(_is_var_configured(name) for name in names)


def _is_var_configured(name: str) -> bool:
    aliases = _VAR_ALIASES.get(name, (name,))
    return any(bool(os.getenv(alias)) for alias in aliases)


def allowed_env_names() -> frozenset[str]:
    """Env vars ``set_api_keys`` may write. Registry hints plus documented aliases."""
    names = set(_EXTRA_ENV_NAMES)
    from tryon.cli.registry import SERVICES

    for models in SERVICES.values():
        for spec in models.values():
            names.update(env_names_from_hint(spec.env_hint))
    return frozenset(names)


def _unlocks_by_var() -> Dict[str, List[Dict[str, str]]]:
    from tryon.cli.registry import SERVICES

    unlocks: Dict[str, List[Dict[str, str]]] = defaultdict(list)
    for service, models in SERVICES.items():
        for model_id, spec in models.items():
            for name in env_names_from_hint(spec.env_hint):
                unlocks[name].append({"service": service, "model": model_id})
    unlocks["OPENAI_API_KEY"].append({"service": "agent", "model": "planner_agent"})
    unlocks["ANTHROPIC_API_KEY"].append({"service": "agent", "model": "planner_agent"})
    unlocks["GEMINI_API_KEY"].append({"service": "agent", "model": "planner_agent"})
    unlocks["OPENTRYON_AGENT_LLM_API_KEY"].append({"service": "agent", "model": "planner_agent"})
    return unlocks


def _dedupe_unlocks(items: Sequence[Mapping[str, str]]) -> List[Dict[str, str]]:
    seen = set()
    out: List[Dict[str, str]] = []
    for item in items:
        key = (item.get("service", ""), item.get("model", ""))
        if key in seen:
            continue
        seen.add(key)
        out.append({"service": key[0], "model": key[1]})
    return out


def _provider_payload(
    provider_id: str,
    label: str,
    docs: str,
    var_names: Sequence[str],
    notes: str,
    unlocks_by_var: Mapping[str, Sequence[Mapping[str, str]]],
) -> Dict[str, Any]:
    vars_payload = [
        {"name": name, "configured": _is_var_configured(name)} for name in var_names
    ]
    unlocks: List[Mapping[str, str]] = []
    for name in var_names:
        unlocks.extend(unlocks_by_var.get(name, ()))
    return {
        "id": provider_id,
        "label": label,
        "docs": docs,
        "notes": notes or None,
        "configured": all(item["configured"] for item in vars_payload) if vars_payload else False,
        "vars": vars_payload,
        "unlocks": _dedupe_unlocks(unlocks),
    }


def list_api_keys() -> Dict[str, Any]:
    """Provider-grouped key status. Never includes secret values."""
    unlocks_by_var = _unlocks_by_var()
    catalog_vars = {name for row in _PROVIDER_CATALOG for name in row[3]}
    providers = [
        _provider_payload(pid, label, docs, names, notes, unlocks_by_var)
        for pid, label, docs, names, notes in _PROVIDER_CATALOG
    ]

    leftovers: List[str] = []
    for name in sorted(allowed_env_names()):
        if name in catalog_vars:
            continue
        if name not in unlocks_by_var:
            continue
        leftovers.append(name)
    for name in leftovers:
        providers.append(
            _provider_payload(
                name.lower().replace("_", "-"),
                name,
                "",
                (name,),
                "",
                unlocks_by_var,
            )
        )

    return {
        "success": True,
        "env_path": str(env_file_path()),
        "providers": providers,
    }


def _env_escape(value: str) -> str:
    if any(ch in value for ch in ' \t#\'"\\') or value != value.strip():
        escaped = value.replace("\\", "\\\\").replace('"', '\\"')
        return f'"{escaped}"'
    return value


def _parse_env_assignment(line: str) -> Optional[Tuple[str, bool]]:
    """Return ``(key, used_export)`` if this line is a KEY=value assignment."""
    stripped = line.strip()
    if not stripped or stripped.startswith("#") or "=" not in stripped:
        return None
    used_export = stripped.startswith("export ")
    body = stripped[7:] if used_export else stripped
    key = body.split("=", 1)[0].strip()
    if not _ENV_NAME_RE.match(key):
        return None
    return key, used_export


def upsert_env_file(path: Path, updates: Mapping[str, str]) -> None:
    """Replace or append ``KEY=value`` lines. File mode is ``0600``."""
    remaining = dict(updates)
    existing = path.read_text(encoding="utf-8") if path.exists() else ""
    lines = existing.splitlines()
    out: List[str] = []
    for line in lines:
        parsed = _parse_env_assignment(line)
        if parsed is None or parsed[0] not in remaining:
            out.append(line)
            continue
        key, used_export = parsed
        prefix = "export " if used_export else ""
        out.append(f"{prefix}{key}={_env_escape(remaining.pop(key))}")
    if remaining:
        if out and out[-1].strip():
            out.append("")
        out.append("# Set from TryOn Studio Connect")
        for key, value in remaining.items():
            out.append(f"{key}={_env_escape(value)}")
    text = "\n".join(out)
    if text and not text.endswith("\n"):
        text += "\n"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    os.chmod(path, stat.S_IRUSR | stat.S_IWUSR)


def _normalize_keys(keys: Any) -> Dict[str, str]:
    if keys is None:
        raise ValueError("keys is required")
    if isinstance(keys, str):
        import json

        keys = json.loads(keys)
    pairs: List[Tuple[Any, Any]] = []
    if isinstance(keys, Mapping):
        pairs = list(keys.items())
    elif isinstance(keys, list):
        for entry in keys:
            if not isinstance(entry, Mapping):
                raise ValueError("each key entry must be an object with name and value")
            pairs.append((entry.get("name"), entry.get("value")))
    else:
        raise ValueError("keys must be an object mapping env names to values")

    normalized: Dict[str, str] = {}
    for name, value in pairs:
        if not isinstance(name, str) or not _ENV_NAME_RE.match(name):
            raise ValueError(f"Invalid env var name: {name!r}")
        if value is None:
            raise ValueError(f"{name} is empty")
        if not isinstance(value, str):
            value = str(value)
        if "\n" in value or "\r" in value:
            raise ValueError(f"{name} must not contain newlines")
        stripped = value.strip()
        if not stripped:
            raise ValueError(f"{name} is empty")
        normalized[name] = stripped
    if not normalized:
        raise ValueError("No keys provided")
    return normalized


def set_api_keys(keys: Any) -> Dict[str, Any]:
    """Upsert allowed env vars into ``.env`` and ``os.environ``. Never echoes values."""
    try:
        updates = _normalize_keys(keys)
    except (ValueError, TypeError) as err:
        return {"success": False, "error": str(err)}

    allowed = allowed_env_names()
    unknown = sorted(name for name in updates if name not in allowed)
    if unknown:
        return {
            "success": False,
            "error": f"Unknown env var(s): {', '.join(unknown)}. Only registry and planner keys can be set.",
        }

    path = env_file_path()
    try:
        upsert_env_file(path, updates)
    except OSError as err:
        return {"success": False, "error": f"Could not write {path}: {err}"}

    for name, value in updates.items():
        os.environ[name] = value

    listed = list_api_keys()
    return {
        "success": True,
        "updated": sorted(updates),
        "env_path": listed["env_path"],
        "providers": listed["providers"],
    }


def status_report() -> Dict[str, Any]:
    """Build a ``{service: {model: {...}}}`` readiness map straight from the
    registry."""
    from tryon.cli.registry import SERVICES

    report: Dict[str, Any] = {}
    for service, models in SERVICES.items():
        report[service] = {}
        for model_id, spec in models.items():
            report[service][model_id] = {
                "label": spec.label,
                "requires_env": spec.env_hint,
                "configured": is_configured(spec.env_hint),
                "runs_locally": spec.extra == "local",
            }
    return report


def status_message() -> str:
    """Human-readable configuration summary, printed to stderr on server
    startup and returned by the ``opentryon_status`` MCP tool."""
    report = status_report()

    lines = ["OpenTryOn MCP Server Configuration Status:", ""]
    ready = 0
    total_api = 0
    local_count = 0

    for service, models in report.items():
        lines.append(f"[{service}]")
        for model_id, info in models.items():
            if info["runs_locally"]:
                local_count += 1
                lines.append(f"  {model_id:<20} local (no API key needed)")
                continue
            if info["configured"] is None:
                lines.append(f"  {model_id:<20} self-hosted (no API key)")
                continue
            total_api += 1
            if info["configured"]:
                ready += 1
                mark = "\u2713 configured"
            else:
                mark = f"\u2717 missing {info['requires_env']}"
            lines.append(f"  {model_id:<20} {mark}")
        lines.append("")

    lines.append(f"API-backed models ready: {ready}/{total_api}")
    lines.append(f"Local models available (need `pip install opentryon[local]` + GPU): {local_count}")
    if ready == 0:
        lines.append("")
        lines.append("\u26a0\ufe0f  No API keys configured yet.")
        lines.append("   Copy env.template to .env in the repo root and add your API keys.")
    return "\n".join(lines)
