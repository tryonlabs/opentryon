#!/usr/bin/env python3
"""Lightweight, offline sanity checks for the OpenTryOn MCP server.

Mirrors the structure of ``../tests/test_cli.py``: plain functions (no
pytest dependency), run top to bottom, each asserting one thing and
printing a checkmark. Everything here is a dry-run / in-process check --
no network calls, no API keys required.

Run with the same interpreter that has ``fastmcp`` and ``opentryon``
installed:

    python test_server.py
"""

from __future__ import annotations

import asyncio
import importlib.util
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import server
from tryon.cli.registry import SERVICES

_HAS_TORCH = importlib.util.find_spec("torch") is not None


def _count_registry_models() -> int:
    return sum(len(models) for models in SERVICES.values())


async def check_tool_count_matches_registry() -> None:
    tools = await server.mcp._list_tools()
    expected = _count_registry_models() + 5  # + list, status, planner, list_api_keys, set_api_keys
    assert len(tools) == expected, f"expected {expected} tools, got {len(tools)}"
    print(
        f"\u2713 {len(tools)} MCP tools registered "
        f"({_count_registry_models()} models + 2 discovery + 2 key tools + planner_agent)"
    )


async def check_every_model_has_a_tool() -> None:
    tools = await server.mcp._list_tools()
    names = {t.name for t in tools}
    missing = []
    for service, models in SERVICES.items():
        for model_id in models:
            name = server._tool_name(service, model_id)
            if name not in names:
                missing.append(name)
    assert not missing, f"missing MCP tools for: {missing}"
    print("\u2713 every registry (service, model) has a matching MCP tool")


async def check_required_args_are_required() -> None:
    tool = await server.mcp.get_tool("vton_flux_vto")
    schema = tool.parameters
    assert schema["required"] == ["person", "garment"], schema["required"]
    assert "output_dir" in schema["properties"] and "dry_run" in schema["properties"]
    print("\u2713 vton_flux_vto schema has the right required/optional fields")


async def check_choices_become_enum() -> None:
    tool = await server.mcp.get_tool("vton_flux_vto")
    prop = tool.parameters["properties"]["output_format"]
    # optional field with choices -> {"anyOf": [{"enum": [...]}, {"type": "null"}]}
    enums = [b["enum"] for b in prop.get("anyOf", [prop]) if "enum" in b]
    assert enums and set(enums[0]) == {"jpeg", "png", "webp"}, prop

    ideogram = await server.mcp.get_tool("generate_p_image_ideogram")
    thinking = ideogram.parameters["properties"]["thinking"]
    thinking_enums = [b["enum"] for b in thinking.get("anyOf", [thinking]) if "enum" in b]
    assert thinking_enums and set(thinking_enums[0]) == {
        "very-low",
        "low",
        "medium",
        "high",
        "very-high",
    }, thinking
    assert "prompt_upsampling" in ideogram.parameters["properties"]
    print("\u2713 Arg.choices are exposed as a JSON schema enum")


async def check_dry_run_calls() -> None:
    # (tool_name, args, needs_local_extra)
    cases = [
        ("vton_flux_vto", {"person": "p.jpg", "garment": "g.jpg", "dry_run": True}, False),
        ("vton_p_image_tryon", {"person_image": "p.jpg", "garment_images": ["g1.jpg", "g2.jpg"], "dry_run": True}, False),
        ("vton_nano_banana_2_lite", {"person": "p.jpg", "garment": "g.jpg", "dry_run": True}, False),
        ("vton_fashn_tryon_max", {"model_image": "p.jpg", "product_image": "g.jpg", "dry_run": True}, False),
        ("vton_fashn_tryon_v1_6", {"model_image": "p.jpg", "product_image": "g.jpg", "dry_run": True}, False),
        ("vton_outfitanyone_plus", {"person": "p.jpg", "garment": "g.jpg", "dry_run": True}, False),
        ("vton_pixelcut_vton", {"person": "p.jpg", "garment": "g.jpg", "dry_run": True}, False),
        ("vton_photoroom_vton", {"person": "p.jpg", "garment": "g.jpg", "dry_run": True}, False),
        ("vton_photoroom_virtual_model", {"garment": "g.jpg", "dry_run": True}, False),
        ("generate_nano_banana", {"prompt": "a red dress", "dry_run": True}, False),
        ("generate_nano_banana_2_lite", {"prompt": "a red dress", "dry_run": True}, False),
        ("edit_nano_banana_2_lite", {"image": "p.jpg", "prompt": "make it blue", "dry_run": True}, False),
        ("edit_gpt_image", {"images": ["a.jpg", "b.jpg"], "prompt": "make it blue", "dry_run": True}, False),
        ("generate_gpt_image_2_5", {"prompt": "editorial still", "dry_run": True}, False),
        ("edit_gpt_image_2_5", {"images": ["a.jpg"], "prompt": "make it blue", "dry_run": True}, False),
        ("generate_gpt_image_2_5_sunburst", {"prompt": "editorial still", "dry_run": True}, False),
        ("edit_gpt_image_2_5_sunburst", {"images": ["a.jpg"], "prompt": "make it blue", "dry_run": True}, False),
        ("generate_gpt_image_2_6", {"prompt": "editorial still", "complexity": "high", "dry_run": True}, False),
        ("edit_gpt_image_2_6_sunburst", {"images": ["a.jpg"], "prompt": "make it blue", "dry_run": True}, False),
        ("understand_kimi_k2_6", {"image": "i.jpg", "dry_run": True}, False),
        ("understand_kimi_k2_7_code", {"image": "i.jpg", "dry_run": True}, False),
        ("understand_kimi_k3", {"image": "i.jpg", "dry_run": True}, False),
        ("understand_ripple_65b_openrouter", {"prompt": "refactor", "dry_run": True}, False),
        ("understand_ripple_65b_local", {"prompt": "refactor", "dry_run": True}, False),
        ("understand_kimi_k3_1_pro", {"image": "i.jpg", "dry_run": True}, False),
        ("understand_qwen3_8_max", {"image": "i.jpg", "dry_run": True}, False),
        ("understand_beam", {"prompt": "describe a linen trench", "dry_run": True}, False),
        ("understand_laguna_xs_2", {"prompt": "describe a linen trench", "dry_run": True}, False),
        ("understand_laguna_xs_2_1", {"prompt": "describe a linen trench", "dry_run": True}, False),
        ("understand_laguna_m_1", {"prompt": "describe a linen trench", "dry_run": True}, False),
        ("understand_trinity_large", {"prompt": "describe a linen trench", "dry_run": True}, False),
        ("understand_trinity_large_thinking", {"prompt": "describe a linen trench", "dry_run": True}, False),
        ("understand_trinity_mini", {"prompt": "describe a linen trench", "dry_run": True}, False),
        ("understand_trinity_nano", {"prompt": "describe a linen trench", "dry_run": True}, False),
        ("generate_recraft_v3", {"prompt": "linen trench", "dry_run": True}, False),
        ("edit_recraft_v3", {"image": "look.jpg", "prompt": "winter", "dry_run": True}, False),
        ("bg_remove_recraft_v3", {"image": "look.jpg", "dry_run": True}, False),
        ("understand_hy4_preview", {"prompt": "describe a linen trench", "dry_run": True}, False),
        ("understand_hy4_preview_local", {"prompt": "hello", "dry_run": True}, False),
        ("understand_inkling_2_mini", {"image": "page.png", "prompt": "describe", "dry_run": True}, False),
        ("understand_inkling_2_mini_local", {"image": "page.png", "prompt": "describe", "dry_run": True}, False),
        ("measure_clad_body_photo", {"photo": "p.jpg", "height_cm": 170, "dry_run": True}, False),
        (
            "measure_clad_body_questionnaire",
            {
                "height_cm": 168,
                "mass_kg": 62,
                "gender": "female",
                "body_shape": "hourglass",
                "belly": 2,
                "build": 2,
                "dry_run": True,
            },
            False,
        ),
        ("measure_clad_body_local", {"params": "params.json", "preset": "core", "dry_run": True}, True),
        ("understand_nemotron_omni", {"image": "i.jpg", "dry_run": True}, False),
        ("understand_moondream_3_1", {"image": "look.jpg", "prompt": "What fabric?", "dry_run": True}, False),
        ("detect_moondream_3_1", {"image": "look.jpg", "object": "dress", "dry_run": True}, False),
        ("detect_moondream_3_1_local", {"image": "look.jpg", "object": "button", "skill": "point", "dry_run": True}, False),
        ("generate_cosmos3_nano_t2i", {"prompt": "linen shirt", "dry_run": True}, False),
        ("video_generate_cosmos3_nano_v2v", {"video": "clip.mp4", "prompt": "slower", "dry_run": True}, False),
        (
            "understand_nemotron_3_5_super_vl",
            {"image": "i.jpg", "prompt": "Describe", "dry_run": True},
            False,
        ),
        ("understand_cosmos3_reasoner", {"video": "clip.mp4", "prompt": "what happens?", "dry_run": True}, False),
        ("generate_qwen_image", {"prompt": "editorial still", "dry_run": True}, False),
        ("generate_muse_image", {"prompt": "editorial still", "dry_run": True}, False),
        ("generate_p_image_ideogram", {"prompt": "atelier noir poster", "dry_run": True}, False),
        ("edit_muse_image", {"image": ["p.jpg"], "prompt": "make it blue", "dry_run": True}, False),
        ("vton_muse_image", {"person": "p.jpg", "garment": "g.jpg", "dry_run": True}, False),
        ("edit_qwen_image", {"image": ["p.jpg"], "prompt": "make it blue", "dry_run": True}, False),
        ("vton_qwen_image", {"person": "p.jpg", "garment": "g.jpg", "dry_run": True}, False),
        ("generate_qwen_image_local", {"prompt": "editorial still", "dry_run": True}, True),
        ("edit_qwen_image_local", {"image": ["p.jpg"], "prompt": "make it blue", "dry_run": True}, True),
        ("vton_qwen_image_local", {"person": "p.jpg", "garment": "g.jpg", "dry_run": True}, True),
        ("vton_leffa", {"person": "p.jpg", "garment": "g.jpg", "dry_run": True}, True),
        ("vton_catvton", {"person": "p.jpg", "garment": "g.jpg", "dry_run": True}, True),
        ("video_generate_veo", {"prompt": "a cat", "image": "cat.jpg", "dry_run": True}, False),
        ("video_generate_gemini_omni", {"prompt": "a cat walking", "dry_run": True}, False),
        ("video_generate_wan_3_0", {"prompt": "runway walk", "dry_run": True}, False),
        ("video_generate_happywan", {"prompt": "runway walk", "duration": 5, "dry_run": True}, False),
        ("video_generate_minimax_h3", {"prompt": "runway walk", "dry_run": True}, False),
        ("video_generate_minimax_h3_max", {"prompt": "runway walk", "dry_run": True}, False),
        ("video_generate_fal_recast_pro", {
            "video": "clip.mp4",
            "reference_images": ["a.jpg", "b.jpg"],
            "prompt": "Replace with @Image1",
            "dry_run": True,
        }, False),
        ("video_generate_fal_h3_max", {"prompt": "runway walk", "dry_run": True}, False),
        ("video_generate_fal_h3_max_lipsync", {"image": "p.jpg", "audio": "line.wav", "dry_run": True}, False),
        ("video_generate_p_video_2_pro", {"prompt": "runway walk", "dry_run": True}, False),
        ("understand_qwen3_8_omni_flash", {"audio": "line.wav", "prompt": "what is said?", "dry_run": True}, False),
        ("understand_glm_5_4", {"image": "p.jpg", "prompt": "describe this", "dry_run": True}, False),
        ("understand_glm_5_3_flashx", {"image": "p.jpg", "prompt": "describe this", "dry_run": True}, False),
        ("understand_deepseek_flash", {"image": "p.jpg", "prompt": "describe this", "dry_run": True}, False),
        ("understand_deepseek_vl2", {"image": "p.jpg", "prompt": "describe this", "dry_run": True}, True),
        ("understand_deepseek_ocr", {"image": "p.jpg", "dry_run": True}, True),
        ("understand_limite_1b_violetto", {"prompt": "If x + 3 = 8, what is x?", "dry_run": True}, True),
        ("understand_ternary_bonsai_2_27b", {"prompt": "hi", "dry_run": True}, False),
        ("video_generate_cosmos3", {"prompt": "runway walk", "dry_run": True}, False),
        ("video_generate_cosmos3_local", {"prompt": "runway walk", "dry_run": True}, True),
        ("video_generate_veo", {"prompt": "runway walk", "resolution": "4k", "duration_seconds": "8", "dry_run": True}, False),
        ("video_generate_gemini_omni", {"prompt": "runway walk", "resolution": "1080p", "dry_run": True}, False),
        ("video_generate_minimax_h3_local", {"prompt": "runway walk", "dry_run": True}, True),
        ("video_generate_seedance", {"prompt": "runway walk", "dry_run": True}, False),
        ("video_generate_magi_2_preview", {"prompt": "studio walk", "duration": 5, "dry_run": True}, False),
        ("video_generate_luma_ray_3_2", {"prompt": "dolly shot", "dry_run": True}, False),
        ("video_generate_kling_v3", {"prompt": "fashion pan", "dry_run": True}, False),
        ("video_generate_kling_v3_omni", {"prompt": "lookbook", "dry_run": True}, False),
        ("video_generate_kling_v2_5_turbo", {"prompt": "quick clip", "dry_run": True}, False),
        ("video_generate_grok_imagine_video", {"prompt": "cinematic", "dry_run": True}, False),
        ("generate_seedream", {"prompt": "editorial still", "dry_run": True}, False),
        ("generate_minimax_h3_image", {"prompt": "editorial still", "dry_run": True}, False),
        ("edit_minimax_h3_image", {"prompt": "swap outfit", "images": ["a.jpg"], "dry_run": True}, False),
        ("generate_minimax_h3_image_local", {"prompt": "editorial still", "dry_run": True}, True),
        ("edit_minimax_h3_image_local", {"prompt": "swap outfit", "images": ["a.jpg"], "dry_run": True}, True),
        ("generate_ideogram", {"prompt": "poster type", "dry_run": True}, False),
        ("generate_grok_imagine_image", {"prompt": "product shot", "dry_run": True}, False),
        ("generate_flux3_image", {"prompt": "editorial still", "resolution": "2k", "dry_run": True}, False),
        ("edit_flux3_image", {"input_image": "p.jpg", "prompt": "make it blue", "dry_run": True}, False),
        (
            "generate_flux3_image_klein",
            {"prompt": "editorial still", "resolution": "1k", "seed": 0, "dry_run": True},
            False,
        ),
        (
            "edit_flux3_image_klein",
            {"input_image": "p.jpg", "prompt": "make it blue", "steps": 12, "dry_run": True},
            False,
        ),
        (
            "generate_flux3_image_klein_local",
            {"prompt": "editorial still", "seed": 0, "dry_run": True},
            False,
        ),
        (
            "edit_flux3_image_klein_local",
            {"input_image": "p.jpg", "prompt": "make it blue", "dry_run": True},
            False,
        ),
        ("video_generate_flux3_video", {"prompt": "runway walk", "duration": "8", "dry_run": True}, False),
        ("generate_3d_trellis", {"prompt": "red handbag", "output_format": "glb", "dry_run": True}, False),
        ("generate_sana_sprint", {"prompt": "editorial still", "dry_run": True}, True),
        ("audio_to_video_nvidia_lipsync", {"video": "v.mp4", "audio": "a.wav", "dry_run": True}, False),
        ("bg_remove_ben2", {"image": "i.jpg", "dry_run": True}, True),
        ("tts_eleven_v4", {"text": "Welcome to the spring collection.", "dry_run": True}, False),
        ("generate_nano_banana_3", {"prompt": "hero", "resolution": "8K", "aspect_ratio": "16:9", "dry_run": True}, False),
        ("generate_nano_banana_2_1", {"prompt": "banner", "aspect_ratio": "4:1", "dry_run": True}, False),
        ("edit_nano_banana_2_1", {"image": "p.jpg", "prompt": "make it blue", "aspect_ratio": "1:8", "dry_run": True}, False),
        ("vton_fashn_vton_1_5", {"person": "p.jpg", "garment": "g.jpg", "category": "bottoms", "dry_run": True}, True),
        ("understand_gemini_3_8_flash", {"image": ["i.jpg"], "video": ["v.mp4"], "prompt": "describe", "thinking_level": "low", "dry_run": True}, False),
        ("tts_gemini_3_8_flash_tts", {"text": "Welcome.", "voice": "Puck", "style": "warm", "dry_run": True}, False),
        ("tts_gemini_3_8_flash_lite_tts", {"dialogue": "turns.json", "speakers": ["Joe=Puck", "Jane=Kore"], "dry_run": True}, False),
        ("edit_fashn_product_to_model", {"product_image": "p.jpg", "prompt": "studio", "resolution": "2k", "dry_run": True}, False),
        ("generate_fashn_model_create", {"prompt": "full body linen set", "dry_run": True}, False),
        ("edit_fashn_model_swap", {"model_image": "m.jpg", "dry_run": True}, False),
        ("edit_fashn_face_to_model", {"face_image": "h.jpg", "dry_run": True}, False),
        ("edit_fashn_reframe", {"image": "a.jpg", "aspect_ratio": "16:9", "dry_run": True}, False),
        ("edit_fashn_edit", {"image": "a.jpg", "prompt": "side view", "dry_run": True}, False),
        ("video_generate_fashn_image_to_video", {"image": "a.jpg", "duration": 5, "dry_run": True}, False),
        ("bg_remove_fashn_bg_remove", {"image": "a.jpg", "dry_run": True}, False),
        ("embed_marqo_fashionsiglip", {"image": ["a.jpg"], "query": "black boots", "dry_run": True}, True),
        ("embed_moda_fashion_distilled", {"image": ["a.jpg"], "query_image": "b.jpg", "dry_run": True}, True),
        ("embed_moda_pro_lite", {"text": ["boots"], "dry_run": True}, True),
        ("embed_zooclaw_fashionsiglip2", {"text": ["boots"], "image": ["a.jpg"], "dry_run": True}, True),
        ("understand_fashion_florence", {"image": ["dress.jpg"], "dry_run": True}, True),
        ("edit_qie_2511_extract_outfit", {"image": "look.jpg", "dry_run": True}, True),
        ("vton_klein_4b_tryon", {"person": "p.png", "top": "t.png", "bottom": "b.png", "dry_run": True}, True),
        ("classify_tryon_safety_classifier", {"image": ["a.jpg", "b.jpg"], "dry_run": True}, True),
        ("understand_gpt_6_3_astra", {"image": "i.jpg", "prompt": "fabric?", "reasoning_effort": "high", "dry_run": True}, False),
        ("understand_claude_opus_5_6", {"image": "i.jpg", "prompt": "fabric?", "effort": "high", "dry_run": True}, False),
        ("understand_claude_haiku_5_5", {"image": "i.jpg", "prompt": "fabric?", "effort": "low", "dry_run": True}, False),
        ("video_generate_fal_h3_max_relight", {"video": "clip.mp4", "reference_image": "sphere.png", "dry_run": True}, False),
        ("decide_jev", {"questions": "q.json", "state": "red satin gown", "dry_run": True}, False),
        ("parse_lightonocr_3_vllm", {"image": "page.png", "grounding": True, "dry_run": True}, False),
        ("parse_lightonocr_3_local", {"image": "size_chart.pdf", "pages": "1", "dry_run": True}, True),
        ("parse_granite_docling_v2_vllm", {"image": "page.png", "export_format": "markdown", "dry_run": True}, False),
        ("parse_granite_docling_v2_local", {"image": "size_chart.pdf", "pages": "1", "dry_run": True}, True),
        ("decide_pplx_decider", {"questions": "q.json", "state": "x", "web_grounding": True, "dry_run": True}, False),
        ("decide_pplx_decider_local", {"questions": "q.json", "state": "x", "dry_run": True}, False),
        ("decide_clef", {"questions": "q.json", "state": "x", "image": ["a.jpg"], "dry_run": True}, False),
        ("decide_clef_local", {"questions": "q.json", "state": "x", "dry_run": True}, False),
        ("decide_kev_openrouter", {"questions": "q.json", "state": "x", "dry_run": True}, False),
        ("decide_kev_local", {"questions": "q.json", "state": "x", "dry_run": True}, False),
        ("decide_autotrust_jev_local", {"questions": "q.json", "state": "x", "dry_run": True}, False),
        ("decide_videojev_4b", {"questions": "vj.json", "video": "clip.mp4", "dry_run": True}, True),
        ("decide_thx_01", {"questions": "q.json", "state": "billing issue", "dry_run": True}, False),
        ("decide_thx_01_local", {"questions": "q.json", "state": "billing issue", "dry_run": True}, True),
        ("generate_qwen_image_2_1_pro", {"prompt": "editorial still", "dry_run": True}, False),
        ("generate_qwen_image_2_1_turbo_local", {"prompt": "editorial still", "dry_run": True}, True),
        ("decide_d1_3b", {"questions": "q.json", "state": "x", "image": ["a.jpg"], "dry_run": True}, True),
        ("decide_d1_omni_600m", {"questions": "q.json", "audio": "clip.wav", "dry_run": True}, True),
        ("embed_gemini_embedding_2", {"text": ["red gown"], "image": ["a.jpg"], "aggregate": True, "dry_run": True}, False),
        ("embed_embeddinggemma_2", {"text": ["red gown"], "query": "formal dress", "dry_run": True}, True),
        ("embed_pplx_embed_v2_late_0_6b", {"image": ["p1.png"], "query": "wool coat", "dry_run": True}, True),
        ("embed_pplx_embed_v2_late_9b", {"text": ["passage"], "dry_run": True}, True),
        ("tts_eleven_v4_turbo", {"text": "[whispers] Hello.", "dry_run": True}, False),
    ]
    checked = 0
    for name, args, needs_local in cases:
        if needs_local and not _HAS_TORCH and not args.get("dry_run"):
            tool = await server.mcp.get_tool(name)
            result = await tool.run(args)
            data = result.structured_content
            assert data["success"] is False and "opentryon[local]" in data["error"], f"{name}: {data}"
            checked += 1
            continue
        tool = await server.mcp.get_tool(name)
        result = await tool.run(args)
        data = result.structured_content
        assert data["success"] is True, f"{name}: {data}"
        assert data["dry_run"] is True, f"{name}: {data}"
        checked += 1
    print(f"\u2713 {checked} representative tools resolve dry-run calls correctly")


async def check_alt_method_on_image_switches_method() -> None:
    tool = await server.mcp.get_tool("video_generate_veo")
    text_to_video = await tool.run({"prompt": "a cat", "dry_run": True})
    image_to_video = await tool.run({"prompt": "a cat", "image": "cat.jpg", "dry_run": True})
    assert "generate_text_to_video" in text_to_video.structured_content["call"]
    assert "generate_image_to_video" in image_to_video.structured_content["call"]
    print("\u2713 veo switches to generate_image_to_video only when --image is set")


async def check_unknown_service_and_model_errors() -> None:
    from tryon.cli.runner import invoke_model

    r1 = invoke_model("not-a-service", "x", dry_run=True)
    assert r1["success"] is False and "Unknown service" in r1["error"], r1

    r2 = invoke_model("vton", "not-a-model", dry_run=True)
    assert r2["success"] is False and "Unknown model" in r2["error"], r2
    print("\u2713 invoke_model returns structured errors for unknown service/model")


async def check_list_opentryon_tools() -> None:
    tool = await server.mcp.get_tool("list_opentryon_tools")
    result = await tool.run({"service": "understand"})
    data = result.structured_content
    assert "kimi-k2.6" in data["services"]["understand"]["models"]
    assert "kimi-k3" in data["services"]["understand"]["models"]
    assert "kimi-k3.1-pro" in data["services"]["understand"]["models"]
    assert "kimi-vl" in data["services"]["understand"]["models"]
    assert "qwen3.8-max" in data["services"]["understand"]["models"]

    bad = await tool.run({"service": "not-a-service"})
    assert bad.structured_content["success"] is False
    print("\u2713 list_opentryon_tools lists models and rejects unknown services")


async def check_planner_agent_schema() -> None:
    tools = await server.mcp._list_tools()
    names = {t.name for t in tools}
    assert "planner_agent" in names
    tool = await server.mcp.get_tool("planner_agent")
    schema = tool.parameters
    assert "prompt" in schema["required"]
    for field in ("person_image", "garment_image", "image", "images", "dry_run"):
        assert field in schema["properties"], field
    print("\u2713 planner_agent is registered with prompt + optional image args")


async def check_status_message_mentions_every_service() -> None:
    msg = server.config.status_message()
    for service in SERVICES:
        assert f"[{service}]" in msg, f"missing section for {service}"
    print("\u2713 opentryon_status covers every service")


async def check_list_and_set_api_keys() -> None:
    import json
    import os
    import stat
    import tempfile
    from pathlib import Path

    secret = "test-secret-do-not-echo-xyz"
    names = {t.name for t in await server.mcp._list_tools()}
    assert "list_api_keys" in names and "set_api_keys" in names

    list_tool = await server.mcp.get_tool("list_api_keys")
    listed = (await list_tool.run({})).structured_content
    assert listed["success"] is True
    providers = listed["providers"]
    ids = [p["id"] for p in providers]
    assert ids[:4] == ["agent", "openai", "anthropic", "gemini"], ids[:4]
    by_id = {p["id"]: p for p in providers}
    assert "meta" in by_id and "minimax" in by_id, ids
    assert by_id["meta"]["vars"][0]["name"] == "MODEL_API_KEY"
    assert by_id["minimax"]["vars"][0]["name"] == "MINIMAX_API_KEY"
    assert any(
        u["service"] == "generate" and u["model"] == "muse-image"
        for u in by_id["meta"]["unlocks"]
    )
    assert any(
        u["service"] == "video-generate" and u["model"] == "minimax-h3"
        for u in by_id["minimax"]["unlocks"]
    )
    assert any(
        u["service"] == "video-generate" and u["model"] == "minimax-h3-max"
        for u in by_id["minimax"]["unlocks"]
    )
    assert "fal" in by_id
    assert by_id["fal"]["vars"][0]["name"] == "FAL_KEY"
    assert any(
        u["service"] == "video-generate" and u["model"] == "fal-h3-max"
        for u in by_id["fal"]["unlocks"]
    )
    assert any(
        u["service"] == "video-generate" and u["model"] == "fal-recast-pro"
        for u in by_id["fal"]["unlocks"]
    )
    assert "pruna" in by_id
    assert any(
        u["service"] == "generate" and u["model"] == "p-image-ideogram"
        for u in by_id["pruna"]["unlocks"]
    )
    assert "nvidia" in by_id
    assert by_id["nvidia"]["vars"][0]["name"] == "NVIDIA_API_KEY"
    assert "vertex" in by_id
    assert by_id["vertex"]["vars"][0]["name"] == "GOOGLE_CLOUD_PROJECT"
    assert any(
        u["service"] == "vton" and u["model"] == "google-vton"
        for u in by_id["vertex"]["unlocks"]
    )
    assert "pixelcut" in by_id
    assert by_id["pixelcut"]["vars"][0]["name"] == "PIXELCUT_API_KEY"
    assert any(
        u["service"] == "vton" and u["model"] == "pixelcut-vton"
        for u in by_id["pixelcut"]["unlocks"]
    )
    assert "photoroom" in by_id
    assert by_id["photoroom"]["vars"][0]["name"] == "PHOTOROOM_API_KEY"
    assert any(
        u["service"] == "vton" and u["model"] == "photoroom-vton"
        for u in by_id["photoroom"]["unlocks"]
    )
    assert any(
        u["service"] == "vton" and u["model"] == "photoroom-virtual-model"
        for u in by_id["photoroom"]["unlocks"]
    )
    assert any(
        u["service"] == "vton" and u["model"] == "outfitanyone-plus"
        for u in by_id["dashscope"]["unlocks"]
    )
    assert any(
        u["service"] == "video-generate" and u["model"] == "happywan"
        for u in by_id["dashscope"]["unlocks"]
    )
    assert any(
        u["service"] == "understand" and u["model"] == "nemotron-omni"
        for u in by_id["nvidia"]["unlocks"]
    )
    assert any(
        u["service"] == "video-generate" and u["model"] == "cosmos3"
        for u in by_id["nvidia"]["unlocks"]
    )
    assert "typesafe" in by_id
    assert by_id["typesafe"]["vars"][0]["name"] == "TYPESAFE_API_KEY"
    assert any(
        u["service"] == "decide" and u["model"] == "jev" for u in by_id["typesafe"]["unlocks"]
    )
    assert any(
        u["service"] == "understand" and u["model"] == "claude-haiku-5-5"
        for u in by_id["anthropic"]["unlocks"]
    )
    assert "tokenhub" in by_id
    assert by_id["tokenhub"]["vars"][0]["name"] == "TOKENHUB_API_KEY"
    assert any(
        u["service"] == "understand" and u["model"] == "hy4-preview"
        for u in by_id["tokenhub"]["unlocks"]
    )
    allowed = server.config.allowed_env_names()
    assert "MODEL_API_KEY" in allowed and "MINIMAX_API_KEY" in allowed
    assert "NVIDIA_API_KEY" in allowed
    assert "GOOGLE_CLOUD_PROJECT" in allowed
    assert "GOOGLE_CLOUD_LOCATION" in allowed
    assert "PHOTOROOM_API_KEY" in allowed
    assert "PIXELCUT_API_KEY" in allowed
    assert "TOKENHUB_API_KEY" in allowed
    assert "TENCENT_TOKENHUB_API_KEY" in allowed
    assert "poolside" in by_id
    assert by_id["poolside"]["vars"][0]["name"] == "POOLSIDE_API_KEY"
    assert any(
        u["service"] == "understand" and u["model"] == "laguna-m.1"
        for u in by_id["poolside"]["unlocks"]
    )
    assert "arcee" in by_id
    assert by_id["arcee"]["vars"][0]["name"] == "ARCEE_API_KEY"
    assert any(
        u["service"] == "understand" and u["model"] == "trinity-large"
        for u in by_id["arcee"]["unlocks"]
    )
    assert "recraft" in by_id
    assert by_id["recraft"]["vars"][0]["name"] == "RECRAFT_API_TOKEN"
    assert any(
        u["service"] == "generate" and u["model"] == "recraft-v3"
        for u in by_id["recraft"]["unlocks"]
    )
    assert "POOLSIDE_API_KEY" in allowed
    assert "ARCEE_API_KEY" in allowed
    assert "ARCEEAI_API_KEY" in allowed
    assert "RECRAFT_API_TOKEN" in allowed
    assert "META_MODEL_API_KEY" in allowed and "MUSE_API_KEY" in allowed
    gemini = next(p for p in providers if p["id"] == "gemini")
    assert gemini["vars"][0]["name"] == "GEMINI_API_KEY"
    assert any(u["service"] == "generate" for u in gemini["unlocks"])
    dump = json.dumps(listed)
    assert secret not in dump
    assert not any("value" in var for p in providers for var in p["vars"])

    set_tool = await server.mcp.get_tool("set_api_keys")
    schema = set_tool.parameters
    assert "keys" in schema["properties"] or "keys" in schema.get("required", []), schema

    previous_path = os.environ.get("OPENTRYON_ENV_PATH")
    previous_gemini = os.environ.get("GEMINI_API_KEY")
    previous_model = os.environ.get("MODEL_API_KEY")
    previous_meta_alias = os.environ.get("META_MODEL_API_KEY")
    previous_muse_alias = os.environ.get("MUSE_API_KEY")
    previous_minimax = os.environ.get("MINIMAX_API_KEY")
    with tempfile.TemporaryDirectory() as tmp:
        env_path = Path(tmp) / ".env"
        os.environ["OPENTRYON_ENV_PATH"] = str(env_path)
        os.environ.pop("GEMINI_API_KEY", None)
        os.environ.pop("MODEL_API_KEY", None)
        os.environ.pop("META_MODEL_API_KEY", None)
        os.environ.pop("MUSE_API_KEY", None)
        os.environ.pop("MINIMAX_API_KEY", None)
        try:
            before = (await list_tool.run({})).structured_content
            gemini_before = next(p for p in before["providers"] if p["id"] == "gemini")
            assert gemini_before["configured"] is False

            rejected = (await set_tool.run({"keys": {"PATH": "/tmp"}})).structured_content
            assert rejected["success"] is False
            assert "Unknown" in rejected["error"]
            assert secret not in json.dumps(rejected)

            newline = (
                await set_tool.run({"keys": {"GEMINI_API_KEY": "line1\nline2"}})
            ).structured_content
            assert newline["success"] is False

            saved = (
                await set_tool.run({"keys": {"GEMINI_API_KEY": secret}})
            ).structured_content
            assert saved["success"] is True, saved
            assert saved["updated"] == ["GEMINI_API_KEY"]
            assert secret not in json.dumps(saved)
            assert os.environ.get("GEMINI_API_KEY") == secret
            assert env_path.exists()
            mode = stat.S_IMODE(env_path.stat().st_mode)
            assert mode == 0o600, oct(mode)
            text = env_path.read_text(encoding="utf-8")
            assert "GEMINI_API_KEY=" in text
            gemini_after = next(p for p in saved["providers"] if p["id"] == "gemini")
            assert gemini_after["configured"] is True
            assert server.config.is_configured("GEMINI_API_KEY") is True

            muse_minimax = (
                await set_tool.run(
                    {"keys": {"MODEL_API_KEY": secret + "-muse", "MINIMAX_API_KEY": secret + "-h3"}}
                )
            ).structured_content
            assert muse_minimax["success"] is True, muse_minimax
            assert set(muse_minimax["updated"]) == {"MODEL_API_KEY", "MINIMAX_API_KEY"}
            assert secret not in json.dumps(muse_minimax)
            text = env_path.read_text(encoding="utf-8")
            assert "MODEL_API_KEY=" in text and "MINIMAX_API_KEY=" in text
            after_ids = {p["id"]: p for p in muse_minimax["providers"]}
            assert after_ids["meta"]["configured"] is True
            assert after_ids["minimax"]["configured"] is True
            assert server.config.is_configured("MODEL_API_KEY") is True
            assert server.config.is_configured("MINIMAX_API_KEY") is True
        finally:
            if previous_path is None:
                os.environ.pop("OPENTRYON_ENV_PATH", None)
            else:
                os.environ["OPENTRYON_ENV_PATH"] = previous_path
            if previous_gemini is None:
                os.environ.pop("GEMINI_API_KEY", None)
            else:
                os.environ["GEMINI_API_KEY"] = previous_gemini
            if previous_model is None:
                os.environ.pop("MODEL_API_KEY", None)
            else:
                os.environ["MODEL_API_KEY"] = previous_model
            if previous_meta_alias is None:
                os.environ.pop("META_MODEL_API_KEY", None)
            else:
                os.environ["META_MODEL_API_KEY"] = previous_meta_alias
            if previous_muse_alias is None:
                os.environ.pop("MUSE_API_KEY", None)
            else:
                os.environ["MUSE_API_KEY"] = previous_muse_alias
            if previous_minimax is None:
                os.environ.pop("MINIMAX_API_KEY", None)
            else:
                os.environ["MINIMAX_API_KEY"] = previous_minimax
    print("\u2713 list_api_keys / set_api_keys upsert host .env without echoing secrets")


async def main() -> None:
    checks = [
        check_tool_count_matches_registry,
        check_every_model_has_a_tool,
        check_required_args_are_required,
        check_choices_become_enum,
        check_dry_run_calls,
        check_alt_method_on_image_switches_method,
        check_unknown_service_and_model_errors,
        check_list_opentryon_tools,
        check_planner_agent_schema,
        check_status_message_mentions_every_service,
        check_list_and_set_api_keys,
    ]
    for check in checks:
        await check()
    print("\nAll MCP server checks passed.")


if __name__ == "__main__":
    asyncio.run(main())
