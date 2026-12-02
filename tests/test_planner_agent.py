"""Offline tests for the planner agent (no live LLM / image APIs).

Run:
    conda run -n opentryon python tests/test_planner_agent.py
"""
from __future__ import annotations

import os
import sys

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO_ROOT)

from tryon.agents.planner.plan import (
    Plan,
    clarify_message,
    is_capability_question,
    is_unsupported_request,
    parse_plan_json,
    required_inputs,
)
from tryon.agents.planner.agent import PlannerAgent
from tryon.agents.planner.media import encode_images, encode_one_image


def check_parse_plan_json_raw_and_fenced():
    plan = parse_plan_json('{"intent":"vton","reason":"try on","task":"try the shirt"}')
    assert plan.intent == "vton" and plan.task == "try the shirt"

    plan = parse_plan_json(
        'Sure.\n```json\n{"intent":"model_swap","reason":"swap","task":"asian model 30s"}\n```'
    )
    assert plan.intent == "model_swap"

    plan = parse_plan_json('{"intent":"try_on","task":"x"}')
    assert plan.intent == "vton"
    plan = parse_plan_json('{"intent":"capabilities","task":"what can you do"}')
    assert plan.intent == "help"
    print("\u2713 parse_plan_json handles raw, fenced, and alias intents")


def check_parse_rejects_unknown_intent():
    try:
        parse_plan_json('{"intent":"weather"}')
    except ValueError as exc:
        assert "Unknown intent" in str(exc)
    else:
        raise AssertionError("expected ValueError")
    print("\u2713 unknown intent is rejected")


def check_vton_without_images_clarifies():
    agent = PlannerAgent(
        classifier=lambda **kwargs: Plan(intent="vton", task=kwargs["prompt"], reason="try-on")
    )
    result = agent.run("Try this shirt on the model", dry_run=True)
    assert result["intent"] == "clarify"
    assert "person_image" in result["missing_inputs"]
    assert "garment_image" in result["missing_inputs"]
    assert result["success"] is True
    print("\u2713 vton without images asks to clarify")


def check_vton_dry_run_routes():
    agent = PlannerAgent(
        classifier=lambda **kwargs: Plan(intent="vton", task=kwargs["prompt"], reason="try-on")
    )
    result = agent.run(
        "Try the garment on the person",
        person_image="person.jpg",
        garment_image="shirt.jpg",
        dry_run=True,
    )
    assert result["intent"] == "vton"
    assert result["agent"] == "vton"
    assert result["dry_run"] is True
    assert result["service"] == "vton"
    assert result["model"] == "kling-ai"
    assert "invoke_model" in result["message"]
    assert "KlingAIVTONAdapter" in (result.get("call") or "")
    print("\u2713 vton with both images dry-runs kling-ai via invoke_model")


def check_model_swap_and_fashion_dry_run():
    swap = PlannerAgent(
        classifier=lambda **kwargs: Plan(intent="model_swap", task=kwargs["prompt"])
    ).run("Replace with a 30s athletic model", image="outfit.jpg", dry_run=True)
    assert swap["intent"] == "model_swap" and swap["agent"] == "model_swap"
    assert swap["service"] == "edit" and swap["model"] == "nano-banana-pro"
    assert "exact same outfit" in (swap.get("call") or "").lower() or swap.get("recipe") == "swap"

    fashion = PlannerAgent(
        classifier=lambda **kwargs: Plan(intent="fashion", task=kwargs["prompt"])
    ).run("Generate a red evening gown on a runway", dry_run=True)
    assert fashion["intent"] == "fashion" and fashion["agent"] == "fashion"
    assert fashion["service"] == "generate" and fashion["model"] == "nano-banana-pro"
    print("\u2713 model_swap and fashion dry-run via invoke_model recipes")


def check_named_model_wan_30_dry_run():
    agent = PlannerAgent(
        classifier=lambda **kwargs: Plan(intent="fashion", task=kwargs["prompt"])
    )
    result = agent.run("Generate a clip using wan-3.0", dry_run=True)
    assert result["success"] is True
    assert result["dry_run"] is True
    assert result["service"] == "video-generate"
    assert result["model"] == "wan-3.0"
    assert "WanVideoAdapter" in (result.get("call") or "")
    print("\u2713 named-model chat dry-runs wan-3.0 via invoke_model")


def check_named_model_nvidia_nim_dry_run():
    agent = PlannerAgent(
        classifier=lambda **kwargs: Plan(intent="video", task=kwargs["prompt"])
    )
    result = agent.run("Generate a clip using cosmos3", dry_run=True)
    assert result["success"] is True
    assert result["service"] == "video-generate"
    assert result["model"] == "cosmos3"
    assert "Cosmos3VideoAdapter" in (result.get("call") or "")

    from tryon.agents.planner.bind import match_named_model, slice_for_intent

    fashion = slice_for_intent("fashion")
    pinned = match_named_model("describe this with cosmos3-reasoner", fashion)
    assert pinned is not None and pinned.model == "cosmos3-reasoner"
    omni = match_named_model("use nemotron-omni on this photo", fashion)
    assert omni is not None and omni.model == "nemotron-omni"
    local = match_named_model("make a clip with cosmos3-local", fashion)
    assert local is not None and local.model == "cosmos3-local"
    local2 = match_named_model("use cosmos 3 local weights", fashion)
    assert local2 is not None and local2.model == "cosmos3-local"
    hosted = match_named_model("make a clip with cosmos3", fashion)
    assert hosted is not None and hosted.model == "cosmos3"
    nano_still = match_named_model("use cosmos3-nano-t2i for a still", fashion)
    assert nano_still is not None and nano_still.model == "cosmos3-nano-t2i" and nano_still.service == "generate"
    moon_q = match_named_model("caption this with moondream", fashion)
    assert moon_q is not None and moon_q.model == "moondream-3.1" and moon_q.service == "understand"
    moon_box = match_named_model("moondream detect the dress", fashion)
    assert moon_box is not None and moon_box.service == "detect" and moon_box.model == "moondream-3.1"
    print("\u2713 named-model chat dry-runs cosmos3 and pins cosmos3-reasoner / nemotron-omni / cosmos3-local / moondream")


def check_named_model_pins_for_wave3_models():
    from tryon.agents.planner.bind import match_named_model, slice_for_intent

    fashion = slice_for_intent("fashion")
    cases = {
        "make it with nano banana 2.1": "nano-banana-2.1",
        "try it on with fashn vton 1.5": "fashn-vton-1.5",
        "use fashn-vton-1.5 locally": "fashn-vton-1.5",
        "describe this with gemini 3.8 flash": "gemini-3.8-flash",
        "read it aloud with gemini tts": "gemini-3.8-flash-tts",
        "voice it using gemini 3.8 flash lite tts": "gemini-3.8-flash-lite-tts",
        "make a model photo with fashn product to model": "fashn-product-to-model",
        "swap the model using fashn-model-swap": "fashn-model-swap",
        "turn this selfie into an avatar with fashn face to model": "fashn-face-to-model",
        "index the catalogue with marqo fashionsiglip": "marqo-fashionsiglip",
        "search using moda pro lite": "moda-pro-lite",
        "embed with zooclaw": "zooclaw-fashionsiglip2",
        "tag this garment with fashion florence": "fashion-florence",
        "extract outfit from this photo": "qie-2511-extract-outfit",
        "use qie-2511-extract-outfit": "qie-2511-extract-outfit",
        "try it on with klein 4b tryon": "klein-4b-tryon",
        "use klein-4b-tryon": "klein-4b-tryon",
        "gate it with the tryon safety classifier": "tryon-safety-classifier",
        "describe this with claude haiku 5.5": "claude-haiku-5-5",
        "use claude-haiku-5-5 to read the care label": "claude-haiku-5-5",
        "relight the clip with h3 max relight": "fal-h3-max-relight",
        "classify with liquid d1-omni-600m": "d1-omni-600m",
        "classify with d1-3b": "d1-3b",
        "ask typesafe jev whether this is formal": "jev",
        "use videojev on this clip": "videojev-4b",
        "videojev-35b-a3b grounding": "videojev-35b-a3b",
        "embed the catalogue with gemini embedding 2": "gemini-embedding-2",
        "describe this with kimi k3.1 pro": "kimi-k3.1-pro",
        "refactor this with ripple 65b": "ripple-65b-openrouter",
        "use ripple-65b-local to review the diff": "ripple-65b-local",
        "use kimi-k3.1-pro-highspeed on the lookbook": "kimi-k3.1-pro",
        "use kimi k3 on the lookbook": "kimi-k3",
        "classify the ticket with perplexity decider": "pplx-decider",
        "make a magi 2 preview video with dialogue": "magi-2-preview",
        "sand magi audio video for the lookbook": "magi-2-preview",
        "parse the tech pack with granite docling v2": "granite-docling-v2-local",
        "run granite-docling-v2-vllm on the invoice pdf": "granite-docling-v2-vllm",
        "read this size chart with lightonocr": "lightonocr-3-local",
        "run lightonocr-3-vllm on the spec sheet": "lightonocr-3-vllm",
        "run pplx-decider-local on these": "pplx-decider-local",
        "score it with cloudflare clef": "clef",
        "use clef-local for the gate": "clef-local",
        "route it with jared palmer kev": "kev-openrouter",
        "use kev-local for routing": "kev-local",
        "decide with autotrust jev": "autotrust-jev-local",
        "embed these with embeddinggemma 2": "embeddinggemma-2",
        "index the lookbook with pplx-embed-v2-late-9b": "pplx-embed-v2-late-9b",
        "index the lookbook with pplx-embed-v2-late": "pplx-embed-v2-late-0.6b",
    }
    for prompt, expected in cases.items():
        hit = match_named_model(prompt, fashion)
        assert hit is not None and hit.model == expected, (prompt, hit and hit.model)
    # the new services are named-model-only: no intent routes to them and defaults are unchanged
    from tryon.agents.planner.bind import DEFAULT_MODEL, INTENT_SERVICES

    assert not any(s in ("decide", "embed") for svcs in INTENT_SERVICES.values() for s in svcs)
    assert DEFAULT_MODEL["understand"] == ("understand", "kimi-k2.6")
    print("\u2713 planner pins claude-haiku-5-5 / fal-h3-max-relight / d1 / jev / embed models; defaults unchanged")


def check_named_model_google_vton_dry_run():
    agent = PlannerAgent(
        classifier=lambda **kwargs: Plan(intent="vton", task=kwargs["prompt"], reason="try-on")
    )
    result = agent.run(
        "Try the garment using google-vton",
        person_image="person.jpg",
        garment_image="shirt.jpg",
        dry_run=True,
    )
    assert result["success"] is True
    assert result["service"] == "vton"
    assert result["model"] == "google-vton"
    assert "GoogleVTONAdapter" in (result.get("call") or "")

    from tryon.agents.planner.bind import match_named_model, slice_for_intent

    vton = slice_for_intent("vton")
    pinned = match_named_model("use virtual-try-on-001 on this look", vton)
    assert pinned is not None and pinned.model == "google-vton"
    print("\u2713 named-model chat dry-runs google-vton and pins virtual-try-on-001")


def check_named_model_outfitanyone_and_photoroom_dry_run():
    agent = PlannerAgent(
        classifier=lambda **kwargs: Plan(intent="vton", task=kwargs["prompt"], reason="try-on")
    )
    result = agent.run(
        "Try the garment using aitryon-plus",
        person_image="person.jpg",
        garment_image="shirt.jpg",
        dry_run=True,
    )
    assert result["success"] is True
    assert result["service"] == "vton"
    assert result["model"] == "outfitanyone-plus"
    assert "OutfitAnyonePlusAdapter" in (result.get("call") or "")

    result = agent.run(
        "Dress this SKU with photoroom-vton",
        person_image="person.jpg",
        garment_image="shirt.jpg",
        dry_run=True,
    )
    assert result["success"] is True
    assert result["model"] == "photoroom-vton"
    assert "PhotoroomVTONAdapter" in (result.get("call") or "")

    from tryon.agents.planner.bind import match_named_model, slice_for_intent

    vton = slice_for_intent("vton")
    plus = match_named_model("use outfitanyone-plus on this look", vton)
    assert plus is not None and plus.model == "outfitanyone-plus"
    vm = match_named_model("use photoroom virtual model for this flat lay", vton)
    assert vm is not None and vm.model == "photoroom-virtual-model"
    bare = match_named_model("use photoroom on this look", vton)
    assert bare is not None and bare.model == "photoroom-vton"
    print("\u2713 named-model chat dry-runs outfitanyone-plus / photoroom and pins virtual-model")


def check_named_model_leffa_and_catvton_dry_run():
    agent = PlannerAgent(
        classifier=lambda **kwargs: Plan(intent="vton", task=kwargs["prompt"], reason="try-on")
    )
    result = agent.run(
        "Try this on with leffa",
        person_image="person.jpg",
        garment_image="shirt.jpg",
        dry_run=True,
    )
    assert result["success"] is True
    assert result["model"] == "leffa"
    assert "LeffaAdapter" in (result.get("call") or "")

    result = agent.run(
        "Use catvton on this look",
        person_image="person.jpg",
        garment_image="shirt.jpg",
        dry_run=True,
    )
    assert result["success"] is True
    assert result["model"] == "catvton"
    assert "CatVTONAdapter" in (result.get("call") or "")

    from tryon.agents.planner.bind import match_named_model, slice_for_intent

    vton = slice_for_intent("vton")
    leffa = match_named_model("use leffa on this look", vton)
    assert leffa is not None and leffa.model == "leffa"
    cat = match_named_model("use cat vton please", vton)
    assert cat is not None and cat.model == "catvton"
    print("\u2713 named-model chat dry-runs leffa / catvton")


def check_named_model_hy4_dry_run():
    agent = PlannerAgent(
        classifier=lambda **kwargs: Plan(intent="understand", task=kwargs["prompt"], reason="caption")
    )
    result = agent.run(
        "Caption this look with hy4-preview",
        image="garment.jpg",
        dry_run=True,
    )
    assert result["success"] is True
    assert result["model"] == "hy4-preview"
    assert "Hy4Adapter" in (result.get("call") or "")

    result = agent.run(
        "Use hy4-preview-local on this photo",
        image="garment.jpg",
        dry_run=True,
    )
    assert result["success"] is True
    assert result["model"] == "hy4-preview-local"
    assert "Hy4Adapter" in (result.get("call") or "")

    from tryon.agents.planner.bind import match_named_model, slice_for_intent

    understand = slice_for_intent("understand")
    api = match_named_model("use hy4-preview please", understand)
    assert api is not None and api.model == "hy4-preview"
    local = match_named_model("use hy4 local on this", understand)
    assert local is not None and local.model == "hy4-preview-local"
    print("\u2713 named-model chat dry-runs hy4-preview / hy4-preview-local")


def check_named_model_minimax_h3_max_dry_run():
    agent = PlannerAgent(
        classifier=lambda **kwargs: Plan(intent="video", task=kwargs["prompt"])
    )
    result = agent.run("Generate a clip using h3 max", dry_run=True)
    assert result["success"] is True
    assert result["dry_run"] is True
    assert result["service"] == "video-generate"
    assert result["model"] == "minimax-h3-max"
    assert "MiniMaxH3Adapter" in (result.get("call") or "")

    from tryon.agents.planner.bind import match_named_model, slice_for_intent

    video = slice_for_intent("video")
    pinned = match_named_model("use minimax-h3-max please", video)
    assert pinned is not None and pinned.model == "minimax-h3-max"
    h3 = match_named_model("use minimax-h3 please", video)
    assert h3 is not None and h3.model == "minimax-h3"
    print("\u2713 named-model chat dry-runs minimax-h3-max and does not steal minimax-h3")


def check_named_model_fal_h3_max_dry_run():
    agent = PlannerAgent(
        classifier=lambda **kwargs: Plan(intent="video", task=kwargs["prompt"])
    )
    result = agent.run("Generate a clip using fal h3 max", dry_run=True)
    assert result["success"] is True
    assert result["dry_run"] is True
    assert result["service"] == "video-generate"
    assert result["model"] == "fal-h3-max"
    assert "FalH3MaxAdapter" in (result.get("call") or "")

    from tryon.agents.planner.bind import match_named_model, slice_for_intent

    video = slice_for_intent("video")
    fal = match_named_model("use fal-h3-max please", video)
    assert fal is not None and fal.model == "fal-h3-max"
    first_party = match_named_model("use h3 max please", video)
    assert first_party is not None and first_party.model == "minimax-h3-max"
    print("\u2713 named-model chat dry-runs fal-h3-max; bare h3 max stays MiniMax first-party")


def check_named_model_fal_h3_max_lipsync_pin():
    from tryon.agents.planner.bind import match_named_model, slice_for_intent

    video = slice_for_intent("video")
    lipsync = match_named_model("dub this with h3 max lip sync", video)
    assert lipsync is not None and lipsync.model == "fal-h3-max-lipsync"
    lipsync2 = match_named_model("use fal-h3-max-lipsync", video)
    assert lipsync2 is not None and lipsync2.model == "fal-h3-max-lipsync"
    # Bare "h3 max" / "fal h3 max" still bind to the T2V/I2V/R2V models, not lipsync.
    bare = match_named_model("use h3 max please", video)
    assert bare is not None and bare.model == "minimax-h3-max"
    fal_bare = match_named_model("use fal h3 max please", video)
    assert fal_bare is not None and fal_bare.model == "fal-h3-max"
    print("\u2713 'h3 max lip sync' pins fal-h3-max-lipsync, not minimax-h3-max/fal-h3-max")


def check_named_model_h3_image_pin():
    from tryon.agents.planner.bind import match_named_model, slice_for_intent

    gen = slice_for_intent("generate")
    img = match_named_model("use minimax h3 image please", gen)
    assert img is not None and img.model == "minimax-h3-image"
    video = slice_for_intent("video")
    h3_video = match_named_model("use minimax h3 please", video)
    assert h3_video is not None and h3_video.model == "minimax-h3"
    longer = match_named_model("minimax h3 image local", gen)
    assert longer is not None and longer.model == "minimax-h3-image-local"
    print("\u2713 'minimax h3 image' pins minimax-h3-image, not minimax-h3 video")


def check_named_model_p_video_2_pro_pin():
    from tryon.agents.planner.bind import match_named_model, slice_for_intent

    video = slice_for_intent("video")
    pinned = match_named_model("generate with p-video-2-pro", video)
    assert pinned is not None and pinned.model == "p-video-2-pro"
    base = match_named_model("generate with p-video please", video)
    assert base is not None and base.model == "p-video"
    print("\u2713 'p-video-2-pro' pins the Pro sibling, not bare p-video")


def check_named_model_qwen_omni_flash_and_glm_and_bonsai_pin():
    from tryon.agents.planner.bind import match_named_model, slice_for_intent

    understand = slice_for_intent("understand")
    omni = match_named_model("use qwen3.8-omni-flash to listen to this", understand)
    assert omni is not None and omni.model == "qwen3.8-omni-flash"
    qwen_max = match_named_model("use qwen3.8-max please", understand)
    assert qwen_max is not None and qwen_max.model == "qwen3.8-max"
    glm = match_named_model("use glm-5.3-flashx", understand)
    assert glm is not None and glm.model == "glm-5.3-flashx"
    bonsai = match_named_model("use ternary bonsai 2 27b", understand)
    assert bonsai is not None and bonsai.model == "ternary-bonsai-2-27b"
    deepseek = match_named_model("use deepseek flash", understand)
    assert deepseek is not None and deepseek.model == "deepseek-flash"
    vl2 = match_named_model("use deepseek vl2 to caption this", understand)
    assert vl2 is not None and vl2.model == "deepseek-vl2"
    ocr = match_named_model("use deepseek ocr on this label", understand)
    assert ocr is not None and ocr.model == "deepseek-ocr"
    # Bare "deepseek" (no more specific match) still falls back to deepseek-flash.
    bare = match_named_model("just use deepseek for this", understand)
    assert bare is not None and bare.model == "deepseek-flash"
    print(
        "\u2713 named-model chat pins qwen3.8-omni-flash / glm-5.3-flashx / "
        "deepseek-flash / deepseek-vl2 / deepseek-ocr / ternary-bonsai-2-27b"
    )


def check_named_model_tts_dry_run():
    agent = PlannerAgent(
        classifier=lambda **kwargs: Plan(intent="tts", task=kwargs["prompt"])
    )
    result = agent.run("Say welcome to the spring collection", dry_run=True)
    assert result["success"] is True
    assert result["dry_run"] is True
    assert result["service"] == "tts"
    assert result["model"] == "eleven-v4"
    assert "ElevenLabsAdapter" in (result.get("call") or "")

    from tryon.agents.planner.bind import match_named_model, slice_for_intent

    tts = slice_for_intent("tts")
    turbo = match_named_model("use eleven-v4-turbo to say this", tts)
    assert turbo is not None and turbo.model == "eleven-v4-turbo"
    v4 = match_named_model("use eleven-v4 please", tts)
    assert v4 is not None and v4.model == "eleven-v4"
    labs = match_named_model("use elevenlabs for the voiceover", tts)
    assert labs is not None and labs.model == "eleven-v4"
    print("\u2713 named-model chat dry-runs tts eleven-v4 and pins eleven-v4-turbo")


def check_named_model_limite_dry_run():
    # limite-1b-violetto is named-model-only: no capability default changed,
    # no new intent. It only resolves when the user names it explicitly.
    # required_inputs("understand") == ("image",) is a blanket per-intent
    # gate (not per-model, same pre-existing behavior hy4-preview's test
    # below works around) -- Limite has no image capability at all, but a
    # dummy image still has to be attached to clear the gate via full chat.
    agent = PlannerAgent(
        classifier=lambda **kwargs: Plan(intent="understand", task=kwargs["prompt"], model="limite-1b-violetto")
    )
    result = agent.run(
        "use limite-1b-violetto to solve for x given x + 3 = 8",
        image="garment.jpg",
        dry_run=True,
    )
    assert result["success"] is True
    assert result["dry_run"] is True
    assert result["service"] == "understand"
    assert result["model"] == "limite-1b-violetto"
    assert "LimiteAdapter" in (result.get("call") or "")

    from tryon.agents.planner.bind import match_named_model, slice_for_intent

    understand = slice_for_intent("understand")
    hit = match_named_model("use limite 1b violetto for this", understand)
    assert hit is not None and hit.model == "limite-1b-violetto"
    # Bare "understand" default (kimi-k2.6) is unaffected.
    default_hit = match_named_model("describe this photo", understand)
    assert default_hit is None or default_hit.model != "limite-1b-violetto"
    print("\u2713 named-model chat dry-runs limite-1b-violetto without changing the understand default")

    beam_agent = PlannerAgent(
        classifier=lambda **kwargs: Plan(intent="understand", task=kwargs["prompt"], model="beam")
    )
    beam = beam_agent.run(
        "use beam to write a lookbook caption for a linen trench",
        image="garment.jpg",
        dry_run=True,
    )
    assert beam["success"] is True and beam["model"] == "beam"
    assert "BeamAdapter" in (beam.get("call") or "")
    named = match_named_model("use reflection beam for the caption", understand)
    assert named is not None and named.model == "beam"
    photo = match_named_model("describe this photo", understand)
    assert photo is None or photo.model != "beam"
    print("\u2713 named-model chat dry-runs beam without changing the understand default")

    laguna = PlannerAgent(
        classifier=lambda **kwargs: Plan(intent="understand", task=kwargs["prompt"], model="laguna-m.1")
    ).run("use laguna m.1 to write a lookbook caption", image="garment.jpg", dry_run=True)
    assert laguna["success"] is True and laguna["model"] == "laguna-m.1"
    assert "LagunaAdapter" in (laguna.get("call") or "")
    named_laguna = match_named_model("use laguna xs 2.1 for the caption", understand)
    assert named_laguna is not None and named_laguna.model == "laguna-xs.2.1"
    named_xs = match_named_model("use laguna-xs.2 for the caption", understand)
    assert named_xs is not None and named_xs.model == "laguna-xs.2"
    print("\u2713 named-model chat dry-runs laguna without changing the understand default")

    trinity = PlannerAgent(
        classifier=lambda **kwargs: Plan(intent="understand", task=kwargs["prompt"], model="trinity-large")
    ).run("use trinity large to write a lookbook caption", image="garment.jpg", dry_run=True)
    assert trinity["success"] is True and trinity["model"] == "trinity-large"
    assert "TrinityAdapter" in (trinity.get("call") or "")
    named_think = match_named_model("use trinity-large-thinking for the caption", understand)
    assert named_think is not None and named_think.model == "trinity-large-thinking"
    named_preview = match_named_model("use trinity large preview for the caption", understand)
    assert named_preview is not None and named_preview.model == "trinity-large"
    print("\u2713 named-model chat dry-runs trinity-large without changing the understand default")


def check_named_model_question_is_help():
    from tryon.agents.planner.catalog import (
        is_named_model_question,
        named_model_help_message,
    )

    question = "Hi, What is Hy4 preview?"
    assert is_named_model_question(question)
    assert is_named_model_question("do you support hy4-preview?")
    assert not is_named_model_question("Caption this with hy4-preview")
    assert not is_named_model_question("What do you see in this photo?")

    msg = named_model_help_message(question)
    assert "hy4-preview" in msg
    assert "Understand" in msg
    assert "TOKENHUB_API_KEY" in msg
    assert "770B" in msg or "TokenHub" in msg

    agent = PlannerAgent(
        classifier=lambda **kwargs: Plan(
            intent="out_of_scope", reason="unknown product", task=kwargs["prompt"]
        )
    )
    result = agent.run(question)
    assert result["success"] is True
    assert result["intent"] == "help"
    assert result["agent"] == "planner"
    assert "hy4-preview" in result["message"]
    assert "TOKENHUB_API_KEY" in result["message"]
    assert "do not have information" not in result["message"].lower()

    agent = PlannerAgent(
        classifier=lambda **kwargs: Plan(
            intent="understand", task=kwargs["prompt"], reason="caption"
        )
    )
    result = agent.run(question)
    assert result["intent"] == "help"
    assert "hy4-preview" in result["message"]
    print("\u2713 'what is Hy4 preview?' is catalog help, not out-of-scope or understand")


def check_named_model_gpt_image_25_dry_run():
    agent = PlannerAgent(
        classifier=lambda **kwargs: Plan(intent="generate", task=kwargs["prompt"], reason="gen")
    )
    result = agent.run("Generate an editorial still using chatgpt images 2.5", dry_run=True)
    assert result["success"] is True
    assert result["model"] == "gpt-image-2.5"
    assert result["service"] == "generate"
    assert "GPTImageAdapter" in (result.get("call") or "")

    edit_agent = PlannerAgent(
        classifier=lambda **kwargs: Plan(intent="edit", task=kwargs["prompt"], reason="edit")
    )
    result = edit_agent.run(
        "Edit this photo using gpt-image-2.5-sunburst",
        image="photo.jpg",
        dry_run=True,
    )
    assert result["success"] is True
    assert result["model"] == "gpt-image-2.5-sunburst"
    assert result["service"] == "edit"

    from tryon.agents.planner.bind import match_named_model, pick_model, slice_for_intent

    fashion = slice_for_intent("fashion")
    flare = match_named_model("poster with chatgpt images 2.5", fashion)
    assert flare is not None and flare.model == "gpt-image-2.5"
    official = match_named_model("use gpt-image-2.5-flare please", fashion)
    assert official is not None and official.model == "gpt-image-2.5"
    sun = match_named_model("edit with gpt-image-2.5-sunburst", fashion)
    assert sun is not None and sun.model == "gpt-image-2.5-sunburst"
    legacy = pick_model("edit", "edit this image using gpt-image.")
    assert legacy is not None and legacy.model == "gpt-image"
    print("\u2713 named-model chat dry-runs gpt-image-2.5 Flare / Sunburst without stealing gpt-image")


def check_out_of_scope_does_not_delegate():
    agent = PlannerAgent(
        classifier=lambda **kwargs: Plan(intent="out_of_scope", reason="not fashion")
    )
    called = {"n": 0}

    def boom(*_a, **_k):
        called["n"] += 1
        raise AssertionError("registry tool should not run")

    agent._execute = boom  # type: ignore[method-assign]
    result = agent.run("What's the weather in Paris?")
    assert result["intent"] == "out_of_scope"
    assert called["n"] == 0
    assert "virtual try-on" in result["message"].lower() or "fashion" in result["message"].lower()
    assert "no fashion-related inputs" not in result["message"].lower()
    print("\u2713 out_of_scope never calls invoke_model")


def check_help_answers_without_specialist():
    from tryon.agents.planner.catalog import FALLBACK_HELP, capabilities_brief

    brief = capabilities_brief()
    assert "vton" in brief and "generate" in brief and "video-generate" in brief
    assert "hy4-preview" in brief

    agent = PlannerAgent(
        classifier=lambda **kwargs: Plan(intent="help", reason="capability question", task=kwargs["prompt"])
    )
    called = {"n": 0}

    def boom(*_a, **_k):
        called["n"] += 1
        raise AssertionError("registry tool should not run")

    agent._execute = boom  # type: ignore[method-assign]
    result = agent.run("What all tasks can you complete?")
    assert result["success"] is True
    assert result["intent"] == "help"
    assert result["agent"] == "planner"
    assert called["n"] == 0
    assert "virtual try-on" in result["message"].lower() or "try-on" in result["message"].lower()
    dry = agent.run("Hi", dry_run=True)
    assert dry["intent"] == "help" and dry["dry_run"] is True
    assert FALLBACK_HELP.startswith("Hi")
    print("\u2713 help answers from the catalog and never calls invoke_model")


def check_normalize_help_markdown():
    from tryon.agents.planner.catalog import normalize_help_markdown

    messy = (
        "Hello! Here are a few things I can help you with:\n"
        "\n"
        "-\n"
        "**Virtual Try-On**\n"
        ": Compose a garment onto a person image.\n"
        "-\n"
        "**Image Generation**\n"
        ": Create images from text prompts.\n"
        "-\n"
        "Let me know what you'd like to do!\n"
    )
    out = normalize_help_markdown(messy)
    assert "- **Virtual Try-On**: Compose a garment onto a person image." in out
    assert "- **Image Generation**: Create images from text prompts." in out
    assert "\n-\n" not in f"\n{out}\n"
    assert not any(line.strip() == "-" for line in out.splitlines())
    assert "- Let me know" not in out
    print("\u2713 help markdown collapses hyphen / label / description onto one line")


def check_strip_emojis():
    from tryon.agents.planner.catalog import normalize_help_markdown, strip_emojis

    assert strip_emojis("Yes, I can generate an image! 🎨 To get started:") == (
        "Yes, I can generate an image! To get started:"
    )
    cleaned = normalize_help_markdown(
        "Absolutely! Here's what I can do: 😊\n- **Virtual Try-On** — compose a garment."
    )
    assert "😊" not in cleaned and "🎨" not in cleaned
    assert "Here's what I can do:" in cleaned
    print("\u2713 emoji are stripped from planner replies")


def check_required_inputs():
    assert required_inputs("vton") == ("person_image", "garment_image")
    assert required_inputs("model_swap") == ("image",)
    assert required_inputs("edit") == ("image",)
    assert required_inputs("bg_remove") == ("image",)
    assert required_inputs("understand") == ("image",)
    assert required_inputs("fashion") == ()
    assert required_inputs("video") == ()
    assert required_inputs("tts") == ()
    assert required_inputs("help") == ()
    print("\u2713 required_inputs per intent")


def check_understand_without_image_clarifies():
    agent = PlannerAgent(
        classifier=lambda **kwargs: Plan(intent="understand", task=kwargs["prompt"])
    )
    result = agent.run("What do you see in this photo?", dry_run=True)
    assert result["intent"] == "clarify"
    assert result["success"] is True
    assert "image" in result["missing_inputs"]
    assert "attach" in result["message"].lower()
    assert "missing inputs" not in result["message"].lower()
    print("\u2713 understand without an image asks to attach one")


def check_capability_questions_are_help():
    assert is_capability_question("Can you perform image understanding?")
    assert is_capability_question("Can you edit an image?")
    assert is_capability_question("Current request: Can you edit an image?\nQuick action: edit")
    assert not is_capability_question("Edit this photo to make the sky blue")

    agent = PlannerAgent(
        classifier=lambda **kwargs: Plan(intent="understand", task=kwargs["prompt"], reason="run understand")
    )
    called = {"n": 0}

    def boom(*_a, **_k):
        called["n"] += 1
        raise AssertionError("registry tool should not run")

    agent._execute = boom  # type: ignore[method-assign]
    result = agent.run("Can you perform image understanding?")
    assert result["intent"] == "help"
    assert result["success"] is True
    assert called["n"] == 0

    edit = PlannerAgent(
        classifier=lambda **kwargs: Plan(intent="edit", task=kwargs["prompt"], reason="missing inputs")
    )
    edit._execute = boom  # type: ignore[method-assign]
    asked = edit.run("Can you edit an image?")
    assert asked["intent"] == "help"
    assert called["n"] == 0
    print("\u2713 capability questions become help, not invoke or 'missing inputs'")


def check_unsupported_generate_is_help():
    from tryon.agents.planner.catalog import FALLBACK_UNSUPPORTED

    assert is_unsupported_request("Can you generate a 3d World?")
    assert is_unsupported_request("Current request: generate a 3D scene\nPrevious turns: hi")
    assert not is_unsupported_request("Generate a red evening gown on a runway")

    agent = PlannerAgent(
        classifier=lambda **kwargs: Plan(intent="generate", task=kwargs["prompt"])
    )
    called = {"n": 0}

    def boom(*_a, **_k):
        called["n"] += 1
        raise AssertionError("registry tool should not run")

    agent._execute = boom  # type: ignore[method-assign]
    result = agent.run("Can you generate a 3d World?")
    assert result["intent"] == "help"
    assert result["success"] is True
    assert called["n"] == 0
    lowered = result["message"].lower()
    assert "sorry" in lowered
    assert "image generate" in lowered or "generate" in lowered
    assert FALLBACK_UNSUPPORTED.startswith("Sorry")
    print("\u2713 unsupported generate asks apologize and list related tasks")


def check_clarify_message_is_human():
    assert "garment" in clarify_message("vton", ["person_image", "garment_image"]).lower()
    assert "attach" in clarify_message("edit", ["image"]).lower()
    assert clarify_message("edit", ["image"]).lower() != "missing inputs"
    print("\u2713 clarify copy asks for the file instead of 'missing inputs'")


def check_llm_clarify_junk_reason_is_rewritten():
    agent = PlannerAgent(
        classifier=lambda **kwargs: Plan(intent="clarify", reason="missing inputs", missing_inputs=[])
    )
    result = agent.run("Can you edit an image?")
    assert result["intent"] == "help"
    result2 = PlannerAgent(
        classifier=lambda **kwargs: Plan(intent="clarify", reason="missing inputs", missing_inputs=["image"])
    ).run("Edit this photo")
    assert result2["intent"] == "clarify"
    assert "attach" in result2["message"].lower()
    assert "missing inputs" not in result2["message"].lower()
    print("\u2713 classifier 'missing inputs' is rewritten")


def check_bind_filters_registry_slice():
    from tryon.agents.planner.bind import (
        NamedModelUnknown,
        match_named_model,
        pick_model,
        slice_for_intent,
    )

    vton = slice_for_intent("vton")
    assert all(item.service == "vton" for item in vton)
    assert any(item.model == "kling-ai" for item in vton)
    assert not any(item.model == "wan-3.0" for item in vton)

    fashion = slice_for_intent("fashion")
    services = {item.service for item in fashion}
    assert services == {"generate", "edit", "video-generate"}
    named = match_named_model("use wan-3.0 please", fashion)
    assert named is not None and named.model == "wan-3.0" and named.service == "video-generate"

    pii = pick_model("generate", "poster with p-image-ideogram")
    assert pii is not None and pii.model == "p-image-ideogram" and pii.service == "generate"
    ideo = pick_model("generate", "poster with ideogram")
    assert ideo is not None and ideo.model == "ideogram"
    recraft = pick_model("generate", "poster with recraft v3")
    assert recraft is not None and recraft.model == "recraft-v3" and recraft.service == "generate"
    recraft_edit = pick_model("edit", "restyle this with recraft")
    assert recraft_edit is not None and recraft_edit.model == "recraft-v3" and recraft_edit.service == "edit"
    recraft_bg = pick_model("bg_remove", "remove the background with recraft")
    assert recraft_bg is not None and recraft_bg.model == "recraft-v3" and recraft_bg.service == "bg-remove"

    picked = pick_model("video", "runway gen 4.5 clip")
    assert picked is not None and picked.model == "runway-gen4.5"
    default_vton = pick_model("vton", "try this on")
    assert default_vton is not None and default_vton.model == "kling-ai"
    print("\u2713 bind filters slices and pins named models")

    assert pick_model("generate", "a red evening gown").model == "nano-banana-pro"
    assert pick_model("edit", "make the sky blue").model == "nano-banana-pro"
    assert pick_model("understand", "what is in this photo").model == "kimi-k2.6"
    assert pick_model("video", "runway walk clip").model == "veo"
    assert pick_model("bg_remove", "remove the background").model == "ben2"
    named_gen = pick_model("generate", "Generate a clip using wan-3.0")
    assert named_gen is not None and named_gen.model == "wan-3.0"
    leaked = pick_model("generate", "a red evening gown", hinted="wan-3.0")
    assert leaked is not None and leaked.model == "nano-banana-pro"
    try:
        pick_model("generate", "use foobar-9000 please", hinted="foobar-9000")
    except NamedModelUnknown as exc:
        assert exc.name == "foobar-9000"
    else:
        raise AssertionError("expected NamedModelUnknown")
    gpt = pick_model(
        "edit",
        "edit this image using gpt-image. Change male to female in this image.",
        hinted="nano-banana-pro",
    )
    assert gpt is not None and gpt.model == "gpt-image" and gpt.service == "edit"

    polluted = pick_model(
        "edit",
        "Current request: edit this image using gpt-image. Change male to female.\n"
        "Previous turns (context only; classify the Current request):\n"
        "Assistant: Completed via generate/nano-banana-pro.",
        hinted="nano-banana-pro",
    )
    assert polluted is not None and polluted.model == "gpt-image"

    from tryon.agents.planner.recipes import prepare_call

    prepared = prepare_call(
        "edit",
        "Change male to female",
        image="photo.jpg",
        mention_text="edit this image using gpt-image.",
        hinted_model="nano-banana-pro",
    )
    assert prepared.model == "gpt-image" and prepared.service == "edit"
    assert prepared.kwargs.get("images") == ["photo.jpg"]

    flux = prepare_call(
        "edit",
        "Change the garment to a saree",
        image="photo.jpg",
        mention_text="Edit this image using flux 2 pro model.",
    )
    assert flux.model == "flux2-pro" and flux.service == "edit"
    assert flux.kwargs.get("input_image") == "photo.jpg"
    print("\u2713 unnamed tasks use capability defaults; named model is exclusive")


def check_capability_defaults_via_planner():
    generate = PlannerAgent(
        classifier=lambda **kwargs: Plan(intent="generate", task=kwargs["prompt"], model="wan-3.0")
    ).run("Generate a red evening gown", dry_run=True)
    assert generate["model"] == "nano-banana-pro"
    assert generate["service"] == "generate"

    video = PlannerAgent(
        classifier=lambda **kwargs: Plan(intent="video", task=kwargs["prompt"])
    ).run("Make a short runway clip", dry_run=True)
    assert video["model"] == "veo" and video["service"] == "video-generate"

    understand = PlannerAgent(
        classifier=lambda **kwargs: Plan(intent="understand", task=kwargs["prompt"])
    ).run("What is in this photo?", image="photo.jpg", dry_run=True)
    assert understand["model"] == "kimi-k2.6" and understand["service"] == "understand"

    edit = PlannerAgent(
        classifier=lambda **kwargs: Plan(intent="edit", task=kwargs["prompt"])
    ).run("Make the sky blue", image="photo.jpg", dry_run=True)
    assert edit["model"] == "nano-banana-pro" and edit["service"] == "edit"

    named = PlannerAgent(
        classifier=lambda **kwargs: Plan(intent="generate", task=kwargs["prompt"], model="wan-3.0")
    ).run("Generate a clip using wan-3.0", dry_run=True)
    assert named["model"] == "wan-3.0" and named["service"] == "video-generate"

    gpt_edit = PlannerAgent(
        classifier=lambda **kwargs: Plan(
            intent="edit", task="Change male to female", model="nano-banana-pro"
        )
    ).run(
        "edit this image using gpt-image. Change male to female in this image.",
        image="photo.jpg",
        dry_run=True,
    )
    assert gpt_edit["model"] == "gpt-image" and gpt_edit["service"] == "edit"

    unknown = PlannerAgent(
        classifier=lambda **kwargs: Plan(intent="generate", task=kwargs["prompt"], model="foobar-9000")
    ).run("Generate a look using foobar-9000", dry_run=True)
    assert unknown["intent"] == "clarify"
    assert unknown["success"] is True
    assert "foobar-9000" in unknown["message"]
    assert unknown.get("model") in (None, "")
    print("\u2713 planner defaults vs named vs unknown model")


def check_encode_images_png_bytes():
    png = (
        b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01"
        b"\x00\x00\x00\x01\x08\x02\x00\x00\x00\x90wS\xde\x00\x00\x00"
        b"\x0cIDATx\x9cc\xf8\x0f\x00\x00\x01\x01\x00\x05\x18\xd8N\x00"
        b"\x00\x00\x00IEND\xaeB`\x82"
    )
    encoded = encode_images([png])
    assert len(encoded) == 1 and encode_one_image(encoded[0]) == encoded[0]
    print("\u2713 encode_images round-trips PNG bytes to base64")


def check_materialize_image_downscales_base64():
    import base64
    import io
    from PIL import Image
    from tryon.agents.planner.media import (
        cleanup_materialized,
        materialize_image,
        specialist_error_message,
    )

    assert materialize_image(None) is None
    assert materialize_image("person.jpg") == "person.jpg"
    assert materialize_image("https://cdn.example/a.jpg") == "https://cdn.example/a.jpg"

    tiny = io.BytesIO()
    Image.new("RGB", (8, 8), (255, 0, 0)).save(tiny, format="PNG")
    temps: list[str] = []
    encoded = base64.b64encode(tiny.getvalue()).decode()
    path = materialize_image(encoded, temps)
    assert path and os.path.isfile(path) and path != encoded
    cleanup_materialized(temps)
    assert not os.path.isfile(path)

    buf = io.BytesIO()
    Image.new("RGB", (3000, 1200), (10, 20, 30)).save(buf, format="JPEG")
    temps = []
    path = materialize_image(base64.b64encode(buf.getvalue()).decode(), temps)
    with Image.open(path) as img:
        assert max(img.size) <= 2048
        assert img.size[0] == 2048
    cleanup_materialized(temps)

    err = (
        "Error code: 429 - {'error': {'message': 'Request too large for gpt-4o "
        "on tokens per min (TPM): Limit 30000, Requested 139669.', "
        "'code': 'rate_limit_exceeded'}}"
    )
    assert "2048" in specialist_error_message(err)
    moon = specialist_error_message(
        "ValueError: Moonshot API key must be provided either as a parameter "
        "or through the MOONSHOT_API_KEY environment variable."
    )
    assert "MOONSHOT_API_KEY" in moon
    assert "opentryon/.env" in moon
    assert "ValueError" not in moon
    quota = specialist_error_message(
        "ClientError: 429 RESOURCE_EXHAUSTED. {'error': {'code': 429, "
        "'message': 'You exceeded your current quota.\\n* Quota exceeded', "
        "'status': 'RESOURCE_EXHAUSTED'}}"
    )
    assert "\n" in quota
    assert '"code": 429' in quota
    print("\u2713 chat base64 uploads become downscaled temp files, not LLM tokens")


def main():
    check_parse_plan_json_raw_and_fenced()
    check_parse_rejects_unknown_intent()
    check_vton_without_images_clarifies()
    check_vton_dry_run_routes()
    check_model_swap_and_fashion_dry_run()
    check_named_model_wan_30_dry_run()
    check_named_model_nvidia_nim_dry_run()
    check_named_model_pins_for_wave3_models()
    check_named_model_google_vton_dry_run()
    check_named_model_outfitanyone_and_photoroom_dry_run()
    check_named_model_leffa_and_catvton_dry_run()
    check_named_model_hy4_dry_run()
    check_named_model_minimax_h3_max_dry_run()
    check_named_model_fal_h3_max_dry_run()
    check_named_model_fal_h3_max_lipsync_pin()
    check_named_model_h3_image_pin()
    check_named_model_p_video_2_pro_pin()
    check_named_model_qwen_omni_flash_and_glm_and_bonsai_pin()
    check_named_model_tts_dry_run()
    check_named_model_limite_dry_run()
    check_named_model_question_is_help()
    check_named_model_gpt_image_25_dry_run()
    check_out_of_scope_does_not_delegate()
    check_help_answers_without_specialist()
    check_normalize_help_markdown()
    check_strip_emojis()
    check_required_inputs()
    check_understand_without_image_clarifies()
    check_capability_questions_are_help()
    check_unsupported_generate_is_help()
    check_clarify_message_is_human()
    check_llm_clarify_junk_reason_is_rewritten()
    check_bind_filters_registry_slice()
    check_capability_defaults_via_planner()
    check_encode_images_png_bytes()
    check_materialize_image_downscales_base64()
    print("\nAll planner agent checks passed.")


if __name__ == "__main__":
    main()
