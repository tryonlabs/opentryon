"""
Tests for the `opentryon` CLI.

Fast/offline checks (registry integrity, argument parsing for every
registered model, dry-run resolution) always run. A real end-to-end API call
for `vton --model flux-vto` also runs if BFL_API_KEY is set in the
environment.

Run:
    python3.10 tests/test_cli.py
"""
import base64
import contextlib
import io
import json
import os
import sys
import tempfile
from pathlib import Path

from dotenv import load_dotenv

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO_ROOT)
load_dotenv(os.path.join(REPO_ROOT, ".env"))

from tryon.cli.registry import SERVICES, validate_registry  # noqa: E402
from tryon.cli.runner import build_model_parser  # noqa: E402
from tryon.cli.main import main as cli_main  # noqa: E402


def check_registry_has_no_flag_collisions():
    validate_registry()
    print("\u2713 registry: no reserved/duplicate flag collisions")


def check_wan3_model_aliases():
    from tryon.api.wan.adapter import WanVideoAdapter

    assert WanVideoAdapter._resolve_model("wan3.0") == "wan3.0-video"
    assert WanVideoAdapter._resolve_model("wan-3.0") == "wan3.0-video"
    assert WanVideoAdapter._is_wan3_model("wan3.0-video")
    assert WanVideoAdapter._is_wan3_model("wan3")
    assert not WanVideoAdapter._is_wan3_model("wan2.6-t2v")
    print("\u2713 Wan 3.0 aliases resolve to wan3.0-video")


def check_seedance_25_model_id():
    from tryon.api.byteplus.seedance import SeedanceAdapter

    assert SeedanceAdapter._resolve_model("seedance-2-5") == "dreamina-seedance-2-5-260628"
    assert SeedanceAdapter._resolve_model("seedance-2.5") == "dreamina-seedance-2-5-260628"
    assert SeedanceAdapter._resolve_model("dreamina-seedance-2-5-260628") == "dreamina-seedance-2-5-260628"
    print("\u2713 Seedance 2.5 aliases resolve to dreamina-seedance-2-5-260628")


def check_p_image_ideogram_thinking_aliases():
    from tryon.api.pruna.p_image_ideogram import _normalize_thinking

    assert _normalize_thinking("high") == "high"
    assert _normalize_thinking("very-low") == "very low"
    assert _normalize_thinking("VERY_HIGH") == "very high"
    assert _normalize_thinking("very low") == "very low"
    try:
        _normalize_thinking("ultra")
    except ValueError:
        pass
    else:
        raise AssertionError("expected invalid thinking to raise")
    print("\u2713 P-Image-Ideogram thinking aliases map to Pruna strings")


def check_every_model_parser_builds():
    count = 0
    for service, models in SERVICES.items():
        for model_id, spec in models.items():
            build_model_parser(service, model_id, spec)
            count += 1
    print(f"\u2713 built argument parsers for all {count} service/model combinations")


def check_flux_vto_dry_run():
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = cli_main([
            "vton", "--model", "flux-vto",
            "--person-image", "data/model-1.jpg",
            "--garment-image", "data/garment.png",
            "--dry-run",
        ])
    printed = buf.getvalue()
    print(printed, end="")
    assert code == 0 and "FluxVTONAdapter" in printed
    print("\u2713 vton flux-vto --dry-run resolves the expected call")


def check_flux_vto_real_call():
    if not os.getenv("BFL_API_KEY"):
        print("\u26a0 skipping real API test: BFL_API_KEY not set")
        return

    with tempfile.TemporaryDirectory() as tmp:
        output_dir = os.path.join(tmp, "cli_out")
        code = cli_main([
            "vton", "--model", "flux-vto",
            "--person-image", os.path.join(REPO_ROOT, "data", "model-1.jpg"),
            "--garment-image", os.path.join(REPO_ROOT, "data", "garment.png"),
            "--garment-description", "black leather biker jacket",
            "-o", output_dir,
        ])
        assert code == 0
        saved = [f for f in os.listdir(output_dir) if f.endswith(".png")]
        assert saved, "expected at least one saved image"
        print(f"\u2713 real BFL API call via CLI succeeded, saved {saved[0]}")


def check_p_image_tryon_dry_run():
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = cli_main([
            "vton", "--model", "p-image-tryon",
            "--person-image", "data/model-1.jpg",
            "--garment-image", "data/garment.png", "data/garment2.png",
            "--turbo",
            "--dry-run",
        ])
    printed = buf.getvalue()
    print(printed, end="")
    assert code == 0
    assert "PImageTryOnAdapter" in printed and "generate_and_decode" in printed, printed
    assert "'turbo': True" in printed, printed
    print("\u2713 vton p-image-tryon --dry-run resolves the expected call")


def check_nano_banana_2_lite_dry_runs():
    cases = [
        (
            ["vton", "--model", "nano-banana-2-lite",
             "--model-image", "data/model-1.jpg",
             "--garment-image", "data/garment.png",
             "--garment-description", "olive green bomber jacket"],
            "generate_virtual_tryon",
        ),
        (
            ["generate", "--model", "nano-banana-2-lite",
             "--prompt", "A fashion model wearing a summer collection",
             "--aspect-ratio", "16:9"],
            "generate_text_to_image",
        ),
        (
            ["edit", "--model", "nano-banana-2-lite",
             "--image", "data/model-1.jpg",
             "--prompt", "Change the outfit to a formal business suit"],
            "generate_image_edit",
        ),
    ]
    for argv, expect_method in cases:
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = cli_main([*argv, "--dry-run"])
        printed = buf.getvalue()
        assert code == 0, printed
        assert "NanoBanana2LiteAdapter" in printed and f".{expect_method}(" in printed, printed
    print("\u2713 vton/generate/edit nano-banana-2-lite --dry-run resolve the expected calls")


def check_gpt_image_25_dry_runs():
    from tryon.api.openAI.image_adapter import GPTImageAdapter

    flare = GPTImageAdapter(api_key="sk-test", model_version="gpt-image-2.5")
    assert flare.model_version == "gpt-image-2.5-flare"
    sun = GPTImageAdapter(api_key="sk-test", model_version="gpt-image-2.5-sunburst")
    assert sun.model_version == "gpt-image-2.5-sunburst"
    legacy = GPTImageAdapter(api_key="sk-test")
    assert legacy.model_version == "gpt-image-1.5"

    cases = [
        (
            ["generate", "--model", "gpt-image-2.5", "--prompt", "editorial still"],
            "generate_text_to_image",
            "gpt-image-2.5-flare",
        ),
        (
            ["generate", "--model", "gpt-image-2.5-sunburst", "--prompt", "editorial still"],
            "generate_text_to_image",
            "gpt-image-2.5-sunburst",
        ),
        (
            ["edit", "--model", "gpt-image-2.5",
             "--images", "data/model-1.jpg", "--prompt", "make it blue"],
            "generate_image_edit",
            "gpt-image-2.5-flare",
        ),
        (
            ["edit", "--model", "gpt-image-2.5-sunburst",
             "--images", "data/model-1.jpg", "--prompt", "make it blue"],
            "generate_image_edit",
            "gpt-image-2.5-sunburst",
        ),
        (
            ["generate", "--model", "gpt-image", "--prompt", "editorial still"],
            "generate_text_to_image",
            "gpt-image-1.5",
        ),
    ]
    for argv, expect_method, expect_version in cases:
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = cli_main([*argv, "--dry-run"])
        printed = buf.getvalue()
        assert code == 0, printed
        assert "GPTImageAdapter" in printed and f".{expect_method}(" in printed, printed
        assert f"'model_version': '{expect_version}'" in printed, printed
    print("\u2713 generate/edit gpt-image-2.5 / sunburst --dry-run pin Flare vs 1.5")


def check_gpt_image_26_dry_runs():
    from unittest import mock

    from tryon.api.openAI.image_adapter import GPTImageAdapter

    flare = GPTImageAdapter(api_key="sk-test", model_version="gpt-image-2.6")
    assert flare.model_version == "gpt-image-2.6-flare"

    cases = [
        (
            ["generate", "--model", "gpt-image-2.6", "--prompt", "editorial still",
             "--complexity", "high", "--output-format", "webp"],
            "generate_text_to_image",
            "gpt-image-2.6-flare",
        ),
        (
            ["edit", "--model", "gpt-image-2.6-sunburst", "--images", "a.jpg",
             "--prompt", "make it blue", "--complexity", "medium"],
            "generate_image_edit",
            "gpt-image-2.6-sunburst",
        ),
    ]
    for argv, expect_method, expect_version in cases:
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = cli_main([*argv, "--dry-run"])
        printed = buf.getvalue()
        assert code == 0, printed
        assert "GPTImageAdapter" in printed and f".{expect_method}(" in printed, printed
        assert f"'model_version': '{expect_version}'" in printed, printed

    from PIL import Image

    adapter = GPTImageAdapter(api_key="sk-test", model_version="gpt-image-2.6-flare")
    with mock.patch.object(adapter.client.images, "edit") as edit:
        edit.return_value = type("R", (), {"data": [type("D", (), {"b64_json": "aGk="})()]})()
        adapter.generate_image_edit(
            [Image.new("RGB", (4, 4))], prompt="hi", complexity="low"
        )
    kwargs = edit.call_args.kwargs
    assert "input_fidelity" not in kwargs and kwargs.get("complexity") == "low"

    _25 = GPTImageAdapter(api_key="sk-test", model_version="gpt-image-2.5-flare")
    try:
        _25.generate_text_to_image("x", complexity="high")
    except ValueError:
        pass
    else:
        raise AssertionError("complexity must be rejected on 2.5")

    print("\u2713 generate/edit gpt-image-2.6 Flare/Sunburst dry-run and edit kwargs")


def check_fashn_dry_runs():
    for model_id, expect_model_name in [
        ("fashn-tryon-max", "tryon-max"),
        ("fashn-tryon-v1.6", "tryon-v1.6"),
    ]:
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = cli_main([
                "vton", "--model", model_id,
                "--person-image", "data/model-1.jpg",
                "--garment-image", "data/garment.png",
                "--dry-run",
            ])
        printed = buf.getvalue()
        print(printed, end="")
        assert code == 0, printed
        assert "FashnVTONAdapter" in printed and "generate_and_decode" in printed, printed
        assert f"'model_name': '{expect_model_name}'" in printed, printed
    print("\u2713 vton fashn-tryon-max / fashn-tryon-v1.6 --dry-run resolve the expected calls")


def check_google_vton_dry_run():
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = cli_main([
            "vton", "--model", "google-vton",
            "--person-image", "data/model-1.jpg",
            "--garment-image", "data/garment.png",
            "--num-images", "2",
            "--dry-run",
        ])
    printed = buf.getvalue()
    print(printed, end="")
    assert code == 0, printed
    assert "GoogleVTONAdapter" in printed and "generate_and_decode" in printed, printed
    assert "'number_of_images': 2" in printed, printed
    print("\u2713 vton google-vton --dry-run resolves the expected call")


def check_outfitanyone_plus_dry_run():
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = cli_main([
            "vton", "--model", "outfitanyone-plus",
            "--person-image", "data/model-1.jpg",
            "--garment-image", "data/garment.png",
            "--resolution", "1024",
            "--dry-run",
        ])
    printed = buf.getvalue()
    print(printed, end="")
    assert code == 0, printed
    assert "OutfitAnyonePlusAdapter" in printed and "generate_and_decode" in printed, printed
    assert "'resolution': 1024" in printed, printed
    print("\u2713 vton outfitanyone-plus --dry-run resolves the expected call")


def check_pixelcut_vton_dry_run():
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = cli_main([
            "vton", "--model", "pixelcut-vton",
            "--person-image", "data/model-1.jpg",
            "--garment-image", "data/garment.png",
            "--dry-run",
        ])
    printed = buf.getvalue()
    print(printed, end="")
    assert code == 0, printed
    assert "PixelcutVTONAdapter" in printed and "generate_and_decode" in printed, printed
    print("\u2713 vton pixelcut-vton --dry-run resolves the expected call")


def check_photoroom_dry_runs():
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = cli_main([
            "vton", "--model", "photoroom-vton",
            "--person-image", "data/model-1.jpg",
            "--garment-image", "data/garment.png",
            "--pose", "standing",
            "--dry-run",
        ])
    printed = buf.getvalue()
    print(printed, end="")
    assert code == 0, printed
    assert "PhotoroomVTONAdapter" in printed and "generate_and_decode" in printed, printed
    assert "'mode': 'try-on'" in printed, printed

    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = cli_main([
            "vton", "--model", "photoroom-virtual-model",
            "--garment-image", "data/garment.png",
            "--preset-model", "avery",
            "--dry-run",
        ])
    printed = buf.getvalue()
    print(printed, end="")
    assert code == 0, printed
    assert "PhotoroomVTONAdapter" in printed and "generate_virtual_model" in printed, printed
    assert "'preset_model': 'avery'" in printed, printed
    print("\u2713 vton photoroom-vton / photoroom-virtual-model --dry-run resolve the expected calls")


def check_gemini_omni_dry_runs():
    cases = [
        (
            ["video-generate", "--model", "gemini-omni",
             "--prompt", "A fashion model walking a runway",
             "--aspect-ratio", "9:16"],
            "generate_text_to_video",
        ),
        (
            ["video-generate", "--model", "gemini-omni",
             "--prompt", "Animate a slow walk",
             "--image", "data/model-1.jpg"],
            "generate_image_to_video",
        ),
        (
            ["video-generate", "--model", "gemini-omni",
             "--prompt", "Dim the lights",
             "--previous-interaction-id", "v1_fake_interaction"],
            "generate_text_to_video",
        ),
    ]
    for argv, expect_method in cases:
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = cli_main([*argv, "--dry-run"])
        printed = buf.getvalue()
        assert code == 0, printed
        assert "GeminiOmniAdapter" in printed and f".{expect_method}(" in printed, printed
    print("\u2713 video-generate gemini-omni --dry-run resolves text / image / edit paths")


def check_video_wave_dry_runs():
    """Omni 1.1 Flash resolution/extend, Veo 3.1 frames/refs/4k, Seedance refs, Cosmos 3 local."""
    cases = [
        (["video-generate", "--model", "gemini-omni", "--prompt", "continue",
          "--video", "clip.mp4", "--resolution", "1080p"],
         "GeminiOmniAdapter", "generate_text_to_video", ["'video': 'clip.mp4'", "'resolution': '1080p'"]),
        (["video-generate", "--model", "veo", "--prompt", "x", "--image", "a.png",
          "--last-image", "b.png", "--duration", "8", "--resolution", "4k",
          "--model-version", "veo-3.1-fast-generate-preview"],
         "VeoAdapter", "generate_image_to_video", ["'last_image': 'b.png'", "'resolution': '4k'"]),
        (["video-generate", "--model", "veo", "--prompt", "x",
          "--reference-image", "a.png", "b.png", "--duration", "8"],
         "VeoAdapter", "generate_text_to_video", ["'reference_images': ['a.png', 'b.png']"]),
        (["video-generate", "--model", "seedance", "--prompt", "x", "--reference-image", "a.png",
          "--reference-video", "v.mp4", "--reference-audio", "s.mp3", "--duration", "12"],
         "SeedanceAdapter", "generate_text_to_video", ["'reference_videos': ['v.mp4']", "'reference_audios': ['s.mp3']"]),
        (["video-generate", "--model", "cosmos3-local", "--prompt", "runway walk", "--cpu-offload"],
         "Cosmos3LocalAdapter", "generate_text_to_video", ["'cpu_offload': True"]),
        (["video-generate", "--model", "cosmos3-local", "--prompt", "animate", "--image", "a.png"],
         "Cosmos3LocalAdapter", "generate_image_to_video", ["'image': 'a.png'"]),
    ]
    for argv, cls, method, needles in cases:
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = cli_main([*argv, "--dry-run"])
        printed = buf.getvalue()
        assert code == 0, printed
        assert cls in printed and f".{method}(" in printed, printed
        for needle in needles:
            assert needle in printed, (needle, printed)
    print("\u2713 Omni 1.1 / Veo 3.1 / Seedance refs / cosmos3-local --dry-run resolve")


def check_veo_seedance_validation():
    from tryon.api.veo import _validate_model, _validate_resolution
    _validate_resolution("veo-3.1-generate-preview", "4k", "8")
    for model, res, dur in [
        ("veo-3.1-lite-generate-preview", "4k", "8"),
        ("veo-3.1-generate-preview", "1080p", "4"),
    ]:
        try:
            _validate_resolution(model, res, dur)
        except ValueError:
            pass
        else:
            raise AssertionError((model, res, dur))
    try:
        _validate_model("veo-3.0-generate-001")
    except ValueError as exc:
        assert "shut down" in str(exc)
    else:
        raise AssertionError("Veo 3.0 should be rejected")

    from tryon.api.byteplus.seedance import SeedanceAdapter
    adapter = SeedanceAdapter(api_key="test")
    payload = adapter._build_payload(
        "p",
        reference_images=["https://e.com/a.png"],
        reference_videos=["https://e.com/v.mp4"],
        reference_audios=["https://e.com/a.mp3"],
        duration=12,
    )
    roles = [c.get("role") for c in payload["content"]]
    assert roles == [None, "reference_image", "reference_video", "reference_audio"], roles
    try:
        adapter._build_payload("p", image="https://e.com/a.png", reference_images=["https://e.com/b.png"])
    except ValueError:
        pass
    else:
        raise AssertionError("refs + first-frame must be rejected")

    from tryon.api.omni import GeminiOmniAdapter
    try:
        GeminiOmniAdapter(api_key="test", model="gemini-omni-flash-preview")
    except ValueError as exc:
        assert "deprecated" in str(exc)
    except ImportError:
        pass
    else:
        raise AssertionError("old Omni preview id must be rejected")
    print("\u2713 Veo 3.1 / Seedance reference / Omni model-id validation")


def check_lightonocr():
    from unittest import mock

    from PIL import Image

    from tryon.api.lighton import LightOnOCRServerAdapter
    from tryon.models.lightonocr import LightOnOCRLocalAdapter
    from tryon.ocr import blocks_to_markdown, load_pages, package_pages, parse_grounding, parse_page_spec

    # --- CLI wiring ---
    for argv, cls in (
        (["parse", "--model", "lightonocr-3-local", "--image", "size_chart.pdf", "--pages", "1-2", "--grounding",
          "--variant", "4b"], "LightOnOCRLocalAdapter"),
        (["parse", "--model", "lightonocr-3-vllm", "--image", "page.png", "--served-model", "ocr"], "LightOnOCRServerAdapter"),
    ):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = cli_main([*argv, "--dry-run"])
        printed = buf.getvalue()
        assert code == 0 and cls in printed and ".parse_document(" in printed, printed

    # --- Grounding parser: the model card's example output, plus a continuation block ---
    raw = (
        "![image](309,90,691,516) Model architecture diagram\n"
        "![caption](400,555,591,566) Figure 1: Model architecture.\n"
        "![title](113,608,263,623) ## 2.2 LightOnOCR-1\n"
        "![text](112,640,882,698) The first version of LightOnOCR established\n"
        "![text+]( 500 , 100 , 900 , 200 ) the core architecture.\n"
        "![page_number](491,935,505,950) 3"
    )
    blocks = parse_grounding(raw)
    assert [b["label"] for b in blocks] == ["image", "caption", "title", "text", "text", "page_number"]
    assert blocks[0]["bbox"] == [309, 90, 691, 516] and blocks[2]["text"] == "## 2.2 LightOnOCR-1"
    assert blocks[4]["continues"] and blocks[4]["bbox"] == [500, 100, 900, 200] and not blocks[3]["continues"]
    md = blocks_to_markdown(blocks, drop=("page_number",))
    assert "established the core architecture." in md and not md.rstrip().endswith("3")
    assert parse_grounding("plain markdown, no markers") == [
        {"label": None, "bbox": None, "text": "plain markdown, no markers", "continues": False}]
    multi = "![table](80,70,920,140)\n<table><tr><td>S</td><td>36</td></tr>\n</table>\n![text](1,2,3,4) end"
    assert parse_grounding(multi)[0]["text"].startswith("<table>") and parse_grounding(multi)[0]["text"].endswith("</table>")

    # --- Page ranges ---
    assert parse_page_spec("1-3,5", 6) == [0, 1, 2, 4] and parse_page_spec(None, 3) == [0, 1, 2]
    assert parse_page_spec("2,2,1", 3) == [1, 0]
    for bad in ("0", "4", "3-1", "1-9"):
        try:
            parse_page_spec(bad, 3)
        except ValueError:
            pass
        else:
            raise AssertionError(f"page spec {bad!r} must be rejected")

    # --- Inputs ---
    img = Image.new("RGB", (40, 30), "white")
    assert len(load_pages(img)) == 1
    try:
        load_pages(img, pages="2")
    except ValueError:
        pass
    else:
        raise AssertionError("pages only applies to PDFs")
    try:
        import pypdfium2  # noqa: F401
    except ImportError:
        try:
            load_pages(b"%PDF-1.4\n%fake")
        except ImportError as exc:
            assert "pypdfium2" in str(exc)
        else:
            raise AssertionError("PDF input without pypdfium2 must explain the missing dependency")

    # --- Result packaging ---
    out = package_pages("m", "server", True, [raw, "![text](0,0,10,10) page two"])
    assert out["page_count"] == 2 and out["blocks"][-1]["page"] == 2 and "page two" in out["markdown"]
    plain = package_pages("m", "server", False, ["# Size chart"])
    assert plain["markdown"] == "# Size chart" and plain["blocks"] == []

    # --- Server client: request shape ---
    adapter = LightOnOCRServerAdapter(base_url="http://gpu:8000/v1")
    assert adapter.model == "lightonai/LightOnOCR-3-0.8B" and adapter.base_url == "http://gpu:8000/v1"
    message = mock.Mock(content=raw)
    with mock.patch.object(adapter.client.chat.completions, "create",
                           return_value=mock.Mock(choices=[mock.Mock(message=message)])) as create:
        result = adapter.parse_document(img, grounding=True, max_tokens=512)
    kwargs = create.call_args.kwargs
    parts = kwargs["messages"][0]["content"]
    assert parts[0]["type"] == "image_url" and parts[0]["image_url"]["url"].startswith("data:image/png;base64,")
    assert parts[1] == {"type": "text", "text": "grounding"}
    assert kwargs["temperature"] == 0.2 and kwargs["top_p"] == 0.9 and kwargs["max_tokens"] == 512
    assert result["endpoint"] == "server" and len(result["blocks"]) == 6
    with mock.patch.object(adapter.client.chat.completions, "create",
                           return_value=mock.Mock(choices=[mock.Mock(message=mock.Mock(content="# Spec sheet"))])) as create:
        result = adapter.parse_document(img)
    assert create.call_args.kwargs["messages"][0]["content"][1]["text"] == "" and result["markdown"] == "# Spec sheet"

    # --- Local adapter: validation and a clear error without the Qwen3.5 classes ---
    try:
        LightOnOCRLocalAdapter(variant="1b")
    except ValueError:
        pass
    else:
        raise AssertionError("unsupported variant must be rejected")
    local = LightOnOCRLocalAdapter(variant="4b")
    assert local.model_id == "lightonai/LightOnOCR-3-4B"
    try:
        from transformers import Qwen3_5ForConditionalGeneration  # noqa: F401
    except ImportError:
        try:
            local.parse_document(img)
        except ImportError as exc:
            assert "transformers>=5.2" in str(exc)
        else:
            raise AssertionError("missing Qwen3.5 classes must give a clear install hint")
    print("✓ parse: lightonocr-3 local + vllm (grounding parser, page ranges, request shape)")


def check_magi_2_preview():
    from unittest import mock

    from tryon.api.sandai import Magi2PreviewAdapter

    adapter = Magi2PreviewAdapter(api_key="test-key")
    assert adapter.model == "magi-2"
    adapter_alias = Magi2PreviewAdapter(api_key="test-key", model="magi-2-preview")
    assert adapter_alias.model == "magi-2"

    try:
        Magi2PreviewAdapter()
    except ValueError as exc:
        assert "SAND_API_KEY" in str(exc)
    else:
        raise AssertionError("missing SAND_API_KEY must be rejected")

    try:
        adapter.generate_text_to_video("", duration=3)
    except ValueError as exc:
        assert "duration" in str(exc)
    else:
        raise AssertionError("duration below 4 must be rejected")

    with mock.patch.object(adapter, "_create", return_value="99") as create, mock.patch.object(
        adapter, "_poll", return_value="https://cdn.example/v.mp4"
    ), mock.patch.object(adapter, "_download", return_value=b"mp4bytes"):
        out = adapter.generate_text_to_video(
            "A model walks the runway", duration=6, aspect_ratio="9:16", enhance_prompt=True
        )
    payload = create.call_args.args[0]
    assert payload["model"] == "magi-2" and payload["duration"] == 6
    assert payload["aspectRatio"] == "9:16" and payload["generateAudio"] is True
    assert payload["enhancePrompt"] is True and payload["parts"][0]["text"].startswith("A model")
    assert out == b"mp4bytes"

    with mock.patch.object(adapter, "_upload_image", return_value="101"), mock.patch.object(
        adapter, "_create", return_value="100"
    ) as create, mock.patch.object(adapter, "_poll", return_value="https://cdn.example/v2.mp4"), mock.patch.object(
        adapter, "_download", return_value=b"x"
    ):
        adapter.generate_image_to_video("frame.png", prompt="subtle camera move", duration=10, generate_audio=False)
    parts = create.call_args.args[0]["parts"]
    assert parts[1] == {"type": "reference_image", "image": {"assetId": "101"}}
    assert create.call_args.args[0]["generateAudio"] is False

    print("✓ video-generate: magi-2-preview Sand API (payload, I2V asset, validation)")


def check_granite_docling():
    from unittest import mock

    from PIL import Image

    from tryon.api.granite import GraniteDoclingV2ServerAdapter
    from tryon.docling_util import export_doclang, package_docling_pages
    from tryon.models.granite_docling import GraniteDoclingV2LocalAdapter

    minimal_doclang = "<doc><p x0='1' y0='2' x1='3' y1='4'>Size chart</p></doc>"
    for argv, cls in (
        (["parse", "--model", "granite-docling-v2-local", "--image", "tech_pack.pdf", "--pages", "1",
          "--variant", "500m", "--fine-route", "coarse", "--export-format", "doclang"], "GraniteDoclingV2LocalAdapter"),
        (["parse", "--model", "granite-docling-v2-vllm", "--image", "page.png", "--served-model", "docling"],
         "GraniteDoclingV2ServerAdapter"),
    ):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = cli_main([*argv, "--dry-run"])
        printed = buf.getvalue()
        assert code == 0 and cls in printed and ".parse_document(" in printed, printed

    try:
        GraniteDoclingV2LocalAdapter(variant="8b")
    except ValueError:
        pass
    else:
        raise AssertionError("unsupported variant must be rejected")

    local = GraniteDoclingV2LocalAdapter(variant="2b")
    assert local.model_id == "ibm-granite/granite-docling-v2-2b"
    try:
        local.parse_document(Image.new("RGB", (8, 8)), fine_route="fine")
    except ValueError as exc:
        assert "500m" in str(exc)
    else:
        raise AssertionError("fine_route on 2b must be rejected")

    try:
        from transformers import AutoModelForImageTextToText  # noqa: F401
    except ImportError:
        try:
            local.parse_document(Image.new("RGB", (8, 8)))
        except ImportError as exc:
            assert "transformers>=5.23" in str(exc)
        else:
            raise AssertionError("missing transformers must give a clear install hint")

    server = GraniteDoclingV2ServerAdapter(base_url="http://gpu:8000/v1")
    assert server.model == "ibm-granite/granite-docling-v2-2b"
    img = Image.new("RGB", (20, 20), "white")
    with mock.patch.object(server.client.chat.completions, "create",
                           return_value=mock.Mock(choices=[mock.Mock(message=mock.Mock(content=minimal_doclang))])) as create:
        out = server.parse_document(img, export_format="doclang")
    parts = create.call_args.kwargs["messages"][0]["content"]
    assert parts[1]["text"] == "<doclang>" and parts[0]["type"] == "image_url"
    assert out["doclang"] == minimal_doclang and out["endpoint"] == "server"

    packed = package_docling_pages("m", "local", "<doclang>", "doclang",
                                   [{"doclang": minimal_doclang, "markdown": "", "html": "", "json": ""}])
    assert packed["page_count"] == 1 and packed["markdown"] == ""
    assert export_doclang(minimal_doclang, "doclang")["doclang"] == minimal_doclang
    print("✓ parse: granite-docling-v2 local + vllm (dry-run, export, routing guards)")


def check_seedream_model_ids():
    from unittest import mock

    from tryon.api.byteplus import SEEDREAM_MODELS, SeedreamAdapter

    expected = {
        "seedream-5-0-pro": "dola-seedream-5-0-pro-260628",
        "seedream-5-0-flash": "dola-seedream-5-0-flash-260915",
        "seedream-5-0-lite": "seedream-5-0-lite-260128",
        "seedream-4-5": "seedream-4-5-251128",
        "seedream-4-0": "seedream-4-0-250828",
    }
    for short, full in expected.items():
        assert SEEDREAM_MODELS[short] == full, (short, SEEDREAM_MODELS[short])
        assert SeedreamAdapter(api_key="k", model=short).model == full
    assert SeedreamAdapter(api_key="k").model == "dola-seedream-5-0-pro-260628"
    for service, extra in (("generate", []), ("edit", ["--images", "a.jpg"])):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = cli_main([service, "--model", "seedream", "--prompt", "linen shirt flatlay", *extra,
                             "--model-version", "seedream-5-0-flash", "--size", "1.5K", "--dry-run"])
        printed = buf.getvalue()
        assert code == 0 and "'model': 'seedream-5-0-flash'" in printed and "'size': '1.5K'" in printed, printed

    adapter = SeedreamAdapter(api_key="k", model="seedream-5-0-flash")
    resp = mock.Mock(status_code=200)
    resp.json.return_value = {"data": [{"b64_json": base64.b64encode(_tiny_png()).decode()}]}
    with mock.patch("tryon.api.byteplus.seedream.requests.post", return_value=resp) as post:
        images = adapter.generate_text_to_image("linen shirt flatlay", size="1.5K")
    body = post.call_args.kwargs["json"]
    assert post.call_args.args[0].endswith("/images/generations") and body["model"] == "dola-seedream-5-0-flash-260915"
    assert body["size"] == "1.5K" and len(images) == 1
    print("\u2713 seedream: ModelArk ids (5.0 Pro/Flash dola-, Lite, 4.x) and 5.0 Flash request")


def check_minimax_h3_image():
    from unittest import mock

    from tryon.api.minimax.h3_image_adapter import MODEL_ALIASES, MiniMaxH3ImageAdapter

    assert MODEL_ALIASES["h3-image-highspeed"] == "MiniMax-H3-Image-Highspeed"
    assert MiniMaxH3ImageAdapter(api_key="k", model="h3-image-highspeed").model == "MiniMax-H3-Image-Highspeed"

    adapter = MiniMaxH3ImageAdapter(api_key="k")
    resp = mock.Mock(status_code=200)
    resp.json.return_value = {"data": [{"url": "https://example.com/out.png"}]}
    img_bytes = _tiny_png()
    with mock.patch("tryon.api.minimax.h3_image_adapter.requests.get", return_value=mock.Mock(
        content=img_bytes, raise_for_status=lambda: None
    )):
        with mock.patch("tryon.api.minimax.h3_image_adapter.requests.post", return_value=resp) as post:
            images = adapter.generate_text_to_image("linen flatlay", aspect_ratio="3:4", area="2K")
    body = post.call_args.kwargs["json"]
    assert post.call_args.args[0].endswith("/v1/images/generations")
    assert body["model"] == "MiniMax-H3-Image" and body["area"] == "2K"
    assert post.call_args.kwargs["timeout"] == 600
    assert len(images) == 1

    resp2 = mock.Mock(status_code=200)
    resp2.json.return_value = {"data": [{"url": "https://example.com/edit.png"}]}
    with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as fa, tempfile.NamedTemporaryFile(
        suffix=".png", delete=False
    ) as fb:
        fa.write(img_bytes)
        fb.write(img_bytes)
        path_a, path_b = fa.name, fb.name
    try:
        with mock.patch("tryon.api.minimax.h3_image_adapter.requests.get", return_value=mock.Mock(
            content=img_bytes, raise_for_status=lambda: None
        )):
            with mock.patch("tryon.api.minimax.h3_image_adapter.requests.post", return_value=resp2) as post_edit:
                adapter.generate_image_edit("swap outfits", [path_a, path_b])
    finally:
        os.unlink(path_a)
        os.unlink(path_b)
    edit_body = post_edit.call_args.kwargs["json"]
    assert post_edit.call_args.args[0].endswith("/v1/images/edits")
    assert len(edit_body["images"]) == 2 and edit_body["images"][0]["image_url"].startswith("data:image")
    print("\u2713 minimax-h3-image: model aliases, 600s timeout, T2I + edit payload shape")


def _tiny_png() -> bytes:
    from PIL import Image

    buf = io.BytesIO()
    Image.new("RGB", (2, 2), "white").save(buf, format="PNG")
    return buf.getvalue()


def check_decision_models_wave():
    from unittest import mock

    from PIL import Image

    from tryon.api.autotrust import AutoTrustJevAdapter
    from tryon.api.cloudflare import ClefAdapter
    from tryon.api.perplexity import PerplexityDeciderAdapter
    from tryon.api.systemone import SystemOneAdapter

    questions = {
        "formal": {"type": "noul", "instructions": "Is this formal wear?"},
        "category": {"type": "choice", "instructions": "Garment category?",
                     "criteria": {"dress": "one-piece", "top": "shirts"}},
        "fit": {"type": "score", "instructions": "How fitted?", "criteria": ["loose", "regular", "slim"]},
    }
    answers = {"formal": {"type": "noul", "noul": 0.9}}
    img = Image.new("RGB", (8, 8), "red")

    def ok(body):
        resp = mock.Mock(status_code=200)
        resp.json.return_value = body
        return resp

    # --- CLI wiring for all seven ids ---
    for argv, cls in (
        (["pplx-decider", "--questions", "q.json", "--state", "x", "--web-grounding"], "PerplexityDeciderAdapter"),
        (["pplx-decider-local", "--questions", "q.json", "--state", "x"], "SystemOneAdapter"),
        (["clef", "--questions", "q.json", "--state", "x", "--clef-model", "clef-flash"], "ClefAdapter"),
        (["clef-local", "--questions", "q.json", "--state", "x"], "SystemOneAdapter"),
        (["kev-openrouter", "--questions", "q.json", "--state", "x"], "SystemOneAdapter"),
        (["kev-local", "--questions", "q.json", "--state", "x"], "SystemOneAdapter"),
        (["autotrust-jev-local", "--questions", "q.json", "--state", "x"], "AutoTrustJevAdapter"),
    ):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = cli_main(["decide", "--model", *argv, "--dry-run"])
        assert code == 0 and cls in buf.getvalue() and ".decide(" in buf.getvalue(), buf.getvalue()

    # --- Generic System One client: presets, payload, limits ---
    with mock.patch.dict(os.environ, {"OPENROUTER_API_KEY": "or-key"}):
        kev = SystemOneAdapter(preset="kev-openrouter")
    assert kev.base_url == "https://openrouter.ai/api" and kev.model == "jaredpalmer/kev-4b"
    with mock.patch("tryon.api.systemone.requests.post", return_value=ok({"model": "jaredpalmer/kev-4b", "answers": answers})) as post:
        out = kev.decide(questions, state="red satin gown")
    url, kwargs = post.call_args.args[0], post.call_args.kwargs
    assert url == "https://openrouter.ai/api/v1/systemone" and kwargs["headers"]["Authorization"] == "Bearer or-key"
    assert kwargs["json"]["model"] == "jaredpalmer/kev-4b" and kwargs["json"]["questions"] == questions
    assert out["answers"] == answers
    try:
        kev.decide(questions, state="x", image=[img])
    except ValueError as exc:
        assert "text-only" in str(exc)
    else:
        raise AssertionError("Kev is text-only")
    with mock.patch.dict(os.environ, {"OPENROUTER_API_KEY": ""}):
        try:
            SystemOneAdapter(preset="kev-openrouter")
        except ValueError as exc:
            assert "OPENROUTER_API_KEY" in str(exc)
        else:
            raise AssertionError("OpenRouter preset needs a key")
    local = SystemOneAdapter(preset="kev-local")
    with mock.patch("tryon.api.systemone.requests.post", return_value=ok({"answers": answers})) as post:
        local.decide(questions, state="x")
    assert post.call_args.args[0] == "http://127.0.0.1:8008/v1/systemone"
    assert "Authorization" not in post.call_args.kwargs["headers"]
    clef_local = SystemOneAdapter(preset="clef-local")
    with mock.patch("tryon.api.systemone.requests.post", return_value=ok({"answers": answers})) as post:
        clef_local.decide(questions, image=[img])
    body = post.call_args.kwargs["json"]
    assert body["model"] == "Cloudflare/clef" and body["images"][0].startswith("data:image/jpeg;base64,")
    try:
        clef_local.decide(questions, state="x", image=[img] * 5)
    except ValueError:
        pass
    else:
        raise AssertionError("clef-local takes at most 4 images")
    many = {"pick": {"type": "choice", "instructions": "?", "criteria": {f"o{i}": "" for i in range(256)}}}
    try:
        local.decide(many, state="x")
    except ValueError:
        pass
    else:
        raise AssertionError("more than 255 options must be rejected")
    try:
        SystemOneAdapter(preset="nope")
    except ValueError:
        pass
    else:
        raise AssertionError("unknown preset must be rejected")

    # --- Perplexity Decider (first-party /v1/decisions) ---
    pplx = PerplexityDeciderAdapter(api_key="pk", model="pplx-decider-flash-v1.2")
    with mock.patch("tryon.api.systemone.requests.post",
                    return_value=ok({"model": "pplx-decider-flash-v1.2", "answers": answers, "search_results": [1]})) as post:
        out = pplx.decide(questions, state={"title": "gown"}, image=[img], web_grounding=True, max_staleness=60)
    url, body = post.call_args.args[0], post.call_args.kwargs["json"]
    assert url == "https://api.perplexity.ai/v1/decisions" and body["mode"] == "web_grounding" and body["max_staleness"] == 60
    assert body["state"][0] == {"type": "text", "text": '{"title": "gown"}'} and body["state"][1]["type"] == "image_url"
    assert out["search_results"] == [1]
    for bad in (lambda: PerplexityDeciderAdapter(api_key="pk", model="pplx-decider-v9"),
                lambda: pplx.decide(questions, state="x", max_staleness=5),
                lambda: pplx.decide(questions, state="x", image=[img] * 9)):
        try:
            bad()
        except ValueError:
            pass
        else:
            raise AssertionError("invalid Perplexity input must be rejected")

    # --- Cloudflare Clef (Workers AI) ---
    with mock.patch.dict(os.environ, {"CLOUDFLARE_API_TOKEN": "cf", "CLOUDFLARE_ACCOUNT_ID": "acct"}):
        clef = ClefAdapter(model="clef-flash")
    with mock.patch("tryon.api.systemone.requests.post",
                    return_value=ok({"result": {"model": "clef-flash", "answers": answers}, "success": True})) as post:
        out = clef.decide(questions, state="x", image=[img])
    url, body = post.call_args.args[0], post.call_args.kwargs["json"]
    assert url == "https://api.cloudflare.com/client/v4/accounts/acct/ai/run/@cf/cloudflare/clef-flash", url
    assert body["model"] == "clef-flash" and len(body["images"]) == 1 and out["answers"] == answers
    with mock.patch.dict(os.environ, {"CLOUDFLARE_API_TOKEN": "", "CLOUDFLARE_ACCOUNT_ID": ""}):
        try:
            ClefAdapter()
        except ValueError as exc:
            assert "CLOUDFLARE_API_TOKEN" in str(exc) and "CLOUDFLARE_ACCOUNT_ID" in str(exc)
        else:
            raise AssertionError("Clef needs a token and account id")
    too_many = {f"q{i}": {"type": "noul", "instructions": "?"} for i in range(65)}
    try:
        clef.decide(too_many, state="x")
    except ValueError:
        pass
    else:
        raise AssertionError("Clef takes at most 64 questions")

    # --- AutoTrust JEV (/v1/decide, one question per request, mapped answers) ---
    jev = AutoTrustJevAdapter()
    replies = {
        "noul": {"options": ["false", "true"], "probabilities": [0.2, 0.8], "model": "autotrust/JEV-35B",
                 "usage": {"prompt_tokens": 10}},
        "choice": {"options": ["dress", "top"], "probabilities": [0.7, 0.3], "choice": "dress",
                   "model": "autotrust/JEV-35B", "usage": {"prompt_tokens": 12}},
        "score": {"options": ["loose", "regular", "slim"], "probabilities": [0.1, 0.2, 0.7],
                  "model": "autotrust/JEV-35B", "usage": {"prompt_tokens": 14}},
    }

    def route(url, headers, json, timeout):
        assert url == "http://127.0.0.1:8000/v1/decide"
        key = "score" if json.get("options") == ["loose", "regular", "slim"] else json["kind"]
        return ok(replies[key])

    with mock.patch("tryon.api.systemone.requests.post", side_effect=route) as post:
        out = jev.decide(questions, state="red satin gown", image=[img])
    sent = [c.kwargs["json"] for c in post.call_args_list]
    assert [s["kind"] for s in sent] == ["noul", "choice", "choice"], sent
    assert sent[0]["state"][0] == "red satin gown" and "image" in sent[0]["state"][1]
    assert "dress: one-piece" in sent[1]["question"] and sent[1]["options"] == ["dress", "top"]
    a = out["answers"]
    assert a["formal"] == {"type": "noul", "noul": 0.8}
    assert a["category"]["choice"] == "dress" and a["category"]["probabilities"] == {"dress": 0.7, "top": 0.3}
    assert a["fit"]["type"] == "score" and abs(a["fit"]["score"] - (0.2 + 1.4)) < 1e-9 and a["fit"]["legend"]["2"] == "slim"
    assert out["usage"] == {"input_tokens": 36, "output_tokens": 0, "requests": 3}
    print("✓ decide: pplx-decider(+local), clef(+local), kev-openrouter/local, autotrust-jev-local")


def check_omni_12_and_ripple():
    from unittest import mock

    from tryon.api.omni import GeminiOmniAdapter
    from tryon.api.ricursive import RippleAdapter

    # --- Omni 1.2: default model, duration plumbing, per-model limits ---
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = cli_main(["video-generate", "--model", "gemini-omni", "--prompt", "runway walk",
                         "--duration", "12", "--resolution", "1080p", "--dry-run"])
    printed = buf.getvalue()
    assert code == 0 and "'model': 'gemini-omni-1.2-flash'" in printed and "'duration': '12'" in printed, printed
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = cli_main(["video-generate", "--model", "gemini-omni", "--prompt", "x",
                         "--omni-model", "gemini-omni-1.1-flash", "--dry-run"])
    assert code == 0 and "'model': 'gemini-omni-1.1-flash'" in buf.getvalue()

    adapter = GeminiOmniAdapter(api_key="test")
    assert adapter.model == "gemini-omni-1.2-flash"
    interaction = mock.Mock(id="v1_x", status="completed", output_video=mock.Mock(data=b"MP4"))
    adapter.client = mock.Mock()  # older google-genai builds have no `client.interactions`
    adapter.client.interactions.create.return_value = interaction
    create = adapter.client.interactions.create
    assert adapter.generate_text_to_video("walk", duration="12s", resolution="1080p") == b"MP4"
    kwargs = create.call_args.kwargs
    assert kwargs["model"] == "gemini-omni-1.2-flash", kwargs
    assert kwargs["response_format"] == {"type": "video", "aspect_ratio": "16:9", "resolution": "1080p", "duration": "12s"}, kwargs
    for bad in (2, 16, "abc", "7.5"):
        try:
            adapter.generate_text_to_video("walk", duration=bad)
        except ValueError:
            pass
        else:
            raise AssertionError(f"duration {bad!r} must be rejected")
    legacy = GeminiOmniAdapter(api_key="test", model="gemini-omni-1.1-flash")
    legacy.client = adapter.client
    try:
        legacy.generate_text_to_video("walk", duration=12)
    except ValueError as exc:
        assert "10" in str(exc)
    else:
        raise AssertionError("1.1 caps duration at 10s")
    with mock.patch.object(adapter, "_video_to_part", return_value={"type": "video", "uri": "files/x"}):
        try:
            adapter.extend_video("clip.mp4", "continue", duration=12)
        except ValueError as exc:
            assert "extension" in str(exc)
        else:
            raise AssertionError("extension turns cap at 10s")

    # --- Ripple-65B Preview: both endpoints, request shape ---
    for model_id, expect in (("ripple-65b-openrouter", "'endpoint': 'openrouter'"), ("ripple-65b-local", "'endpoint': 'local'")):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = cli_main(["understand", "--model", model_id, "--prompt", "refactor", "--dry-run"])
        printed = buf.getvalue()
        assert code == 0 and "RippleAdapter" in printed and expect in printed, printed

    local = RippleAdapter(endpoint="local")
    assert local.base_url == "http://127.0.0.1:8000/v1" and local.model == "ricursiveAI/Ripple-65B-Preview"
    with mock.patch.dict(os.environ, {"OPENROUTER_API_KEY": ""}):
        try:
            RippleAdapter(endpoint="openrouter")
        except ValueError as exc:
            assert "OPENROUTER_API_KEY" in str(exc)
        else:
            raise AssertionError("openrouter endpoint needs a key")
    hosted = RippleAdapter(api_key="k", endpoint="openrouter")
    assert hosted.model == "ricursiveai/ripple-65b-preview" and hosted.base_url == "https://openrouter.ai/api/v1"
    message = mock.Mock(content="done", reasoning_content=None)
    completion = mock.Mock(choices=[mock.Mock(message=message)], usage=None)
    with mock.patch.object(hosted.client.chat.completions, "create", return_value=completion) as create:
        out = hosted.understand("fix the bug", system="be terse", max_tokens=64, temperature=0.2)
    kwargs = create.call_args.kwargs
    assert out["text"] == "done" and out["endpoint"] == "openrouter"
    assert kwargs["model"] == "ricursiveai/ripple-65b-preview" and kwargs["max_tokens"] == 64 and kwargs["temperature"] == 0.2
    assert [m["role"] for m in kwargs["messages"]] == ["system", "user"]
    for bad in ("", "   "):
        try:
            hosted.understand(bad)
        except ValueError:
            pass
        else:
            raise AssertionError("empty prompt must be rejected")
    try:
        RippleAdapter(endpoint="cloud")
    except ValueError:
        pass
    else:
        raise AssertionError("unknown endpoint must be rejected")
    print("\u2713 gemini-omni 1.2 (default, duration limits) + ripple-65b (openrouter/local, request shape)")


def check_kimi_dry_runs():
    for model_id, expect_kwarg in [
        ("kimi-k2.6", "'thinking': True"),
        ("kimi-k2.7-code", "'model': 'kimi-k2.7-code'"),
        ("kimi-k3", "'reasoning_effort': 'max'"),
        ("kimi-k3.1-pro", "'model': 'kimi-k3.1-pro'"),
        ("kimi-vl", "'num_frames': 8"),
    ]:
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = cli_main([
                "understand", "--model", model_id,
                "--image", "data/model-1.jpg",
                "--prompt", "Describe the outfit",
                "--dry-run",
            ])
        printed = buf.getvalue()
        assert code == 0 and expect_kwarg in printed, printed
    print("\u2713 understand kimi-k2.6 / kimi-k2.7-code / kimi-k3 / kimi-k3.1-pro / kimi-vl --dry-run resolve the expected calls")


def check_qwen_dry_runs():
    for model_id, expect_kwarg in [
        ("qwen3.8-max", "'reasoning_effort': 'xhigh'"),
        ("qwen3.8", "'enable_thinking': True"),
    ]:
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = cli_main([
                "understand", "--model", model_id,
                "--image", "data/model-1.jpg",
                "--prompt", "Describe the outfit",
                "--dry-run",
            ])
        printed = buf.getvalue()
        assert code == 0 and expect_kwarg in printed, printed
    print("\u2713 understand qwen3.8-max / qwen3.8 --dry-run resolve the expected calls")


def check_beam_dry_run_and_requires_prompt():
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = cli_main([
            "understand", "--model", "beam",
            "--prompt", "Write a lookbook caption for a linen trench.",
            "--dry-run",
        ])
    printed = buf.getvalue()
    assert code == 0 and "BeamAdapter" in printed and "'model': 'Beam-1.0-501B-A23B'" in printed, printed

    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = cli_main(["understand", "--model", "beam", "--dry-run"])
    assert code != 0, "expected beam to require --prompt"

    from tryon.api.reflection import BeamAdapter

    adapter = BeamAdapter(api_key="fake-key-for-validation-test")
    try:
        adapter.understand()
    except ValueError as e:
        assert "prompt" in str(e).lower()
    else:
        raise AssertionError("expected ValueError when Beam has no prompt")
    try:
        adapter.understand(prompt="hi", image="look.jpg")
    except ValueError as e:
        assert "text-only" in str(e).lower() or "image" in str(e).lower()
    else:
        raise AssertionError("expected ValueError when Beam is given an image")
    try:
        adapter.understand(prompt="hi", reasoning_effort="none")
    except ValueError as e:
        assert "reasoning_effort" in str(e)
    else:
        raise AssertionError("expected ValueError for reasoning_effort none")
    print("\u2713 understand beam --dry-run resolves and rejects missing prompt, images, and none")


def check_laguna_trinity_recraft_dry_runs():
    for model_id, expect_model in [
        ("laguna-xs.2", "poolside/laguna-xs.2"),
        ("laguna-xs.2.1", "poolside/laguna-xs.2.1"),
        ("laguna-m.1", "poolside/laguna-m.1"),
    ]:
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = cli_main([
                "understand", "--model", model_id,
                "--prompt", "Write a lookbook caption for a linen trench.",
                "--dry-run",
            ])
        printed = buf.getvalue()
        assert code == 0 and "LagunaAdapter" in printed, printed
        assert f"'model': '{expect_model}'" in printed, printed
        assert ".understand(" in printed, printed

    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = cli_main(["understand", "--model", "laguna-m.1", "--dry-run"])
    assert code != 0, "expected laguna-m.1 to require --prompt"

    from tryon.api.poolside import LagunaAdapter

    laguna = LagunaAdapter(api_key="fake-key-for-validation-test")
    try:
        laguna.understand()
    except ValueError as e:
        assert "prompt" in str(e).lower()
    else:
        raise AssertionError("expected ValueError when Laguna has no prompt")
    try:
        laguna.understand(prompt="hi", image="look.jpg")
    except ValueError as e:
        assert "text-only" in str(e).lower() or "image" in str(e).lower()
    else:
        raise AssertionError("expected ValueError when Laguna is given an image")

    for model_id, expect_model, expect_endpoint in [
        ("trinity-large", "Trinity-Large-Preview", "arcee"),
        ("trinity-large-thinking", "Trinity-Large-Thinking", "arcee"),
        ("trinity-mini", "trinity-mini", "arcee"),
        ("trinity-nano", "Trinity-Nano", "local"),
    ]:
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = cli_main([
                "understand", "--model", model_id,
                "--prompt", "Write a lookbook caption for a linen trench.",
                "--dry-run",
            ])
        printed = buf.getvalue()
        assert code == 0 and "TrinityAdapter" in printed, printed
        assert f"'model': '{expect_model}'" in printed, printed
        assert f"'endpoint': '{expect_endpoint}'" in printed, printed

    from tryon.api.arcee import TrinityAdapter

    trinity = TrinityAdapter(api_key="fake-key-for-validation-test")
    try:
        trinity.understand()
    except ValueError as e:
        assert "prompt" in str(e).lower()
    else:
        raise AssertionError("expected ValueError when Trinity has no prompt")
    try:
        trinity.understand(prompt="hi", image="look.jpg")
    except ValueError as e:
        assert "text-only" in str(e).lower() or "image" in str(e).lower()
    else:
        raise AssertionError("expected ValueError when Trinity is given an image")
    try:
        TrinityAdapter(api_key="fake", model="Trinity-Nano", endpoint="arcee")
    except ValueError as e:
        assert "not hosted" in str(e).lower()
    else:
        raise AssertionError("expected ValueError when Trinity Nano is used on the Arcee endpoint")

    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = cli_main([
            "generate", "--model", "recraft-v3",
            "--prompt", "linen trench on a terrace",
            "--dry-run",
        ])
    printed = buf.getvalue()
    assert code == 0 and "RecraftAdapter" in printed and "generate_text_to_image" in printed, printed
    assert "'style': 'Recraft V3 Raw'" in printed, printed

    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = cli_main([
            "edit", "--model", "recraft-v3",
            "--image", "look.jpg",
            "--prompt", "the same scene in winter",
            "--strength", "0.4",
            "--dry-run",
        ])
    printed = buf.getvalue()
    assert code == 0 and "generate_image_edit" in printed, printed
    assert "'strength': 0.4" in printed, printed

    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = cli_main([
            "bg-remove", "--model", "recraft-v3",
            "--image", "look.jpg",
            "--dry-run",
        ])
    printed = buf.getvalue()
    assert code == 0 and "remove_background" in printed, printed

    from tryon.api.recraft import RecraftAdapter

    recraft = RecraftAdapter(api_key="fake-key-for-validation-test")
    try:
        recraft.generate_text_to_image(prompt="")
    except ValueError as e:
        assert "prompt" in str(e).lower()
    else:
        raise AssertionError("expected ValueError when Recraft generate has no prompt")
    try:
        recraft.generate_image_edit(image="look.jpg", prompt="winter", strength=1.5)
    except ValueError as e:
        assert "strength" in str(e).lower()
    else:
        raise AssertionError("expected ValueError for Recraft strength outside 0-1")
    print("\u2713 laguna / trinity / recraft-v3 dry-runs resolve and reject invalid inputs")


def check_hy4_dry_runs():
    for model_id, expect_endpoint in [
        ("hy4-preview", "'endpoint': 'tokenhub'"),
        ("hy4-preview-local", "'endpoint': 'local'"),
    ]:
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = cli_main([
                "understand", "--model", model_id,
                "--prompt", "Describe a linen trench for a lookbook.",
                "--dry-run",
            ])
        printed = buf.getvalue()
        assert code == 0, printed
        assert "Hy4Adapter" in printed and ".understand(" in printed, printed
        assert expect_endpoint in printed, printed
        assert "'enable_thinking': True" in printed, printed
        assert "'reasoning_effort': 'high'" in printed, printed
    print("\u2713 understand hy4-preview / hy4-preview-local --dry-run resolve the expected calls")


def check_inkling_dry_runs():
    for model_id, expect_endpoint in [
        ("inkling-2-mini", "'endpoint': 'tinker'"),
        ("inkling-2-mini-local", "'endpoint': 'local'"),
    ]:
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = cli_main([
                "understand", "--model", model_id,
                "--image", "look.jpg",
                "--prompt", "Describe the outfit.",
                "--dry-run",
            ])
        printed = buf.getvalue()
        assert code == 0, printed
        assert "Inkling2MiniAdapter" in printed and ".understand(" in printed, printed
        assert expect_endpoint in printed, printed
    print("\u2713 understand inkling-2-mini / inkling-2-mini-local --dry-run resolve the expected calls")


def check_moondream_and_cosmos_nano_dry_runs():
    cases = [
        (["understand", "--model", "moondream-3.1", "--image", "look.jpg",
          "--prompt", "What fabric is the jacket?", "--dry-run"],
         "MoondreamAdapter", "understand"),
        (["understand", "--model", "moondream-3-preview", "--image", "look.jpg",
          "--skill", "caption", "--length", "short", "--dry-run"],
         "MoondreamAdapter", "understand"),
        (["understand", "--model", "moondream-3.1-local", "--image", "look.jpg",
          "--prompt", "Count the buttons", "--dry-run"],
         "MoondreamLocalAdapter", "understand"),
        (["detect", "--model", "moondream-3.1", "--image", "look.jpg",
          "--object", "dress", "--skill", "detect", "--dry-run"],
         "MoondreamAdapter", "detect"),
        (["detect", "--model", "moondream-3.1-local", "--image", "look.jpg",
          "--object", "collar", "--skill", "point", "--dry-run"],
         "MoondreamLocalAdapter", "detect"),
        (["generate", "--model", "cosmos3-nano-t2i", "--prompt", "linen shirt, studio", "--dry-run"],
         "Cosmos3NanoNimAdapter", "generate_text_to_image"),
        (["video-generate", "--model", "cosmos3-nano-v2v", "--video", "clip.mp4",
          "--prompt", "slower turn", "--dry-run"],
         "Cosmos3NanoNimAdapter", "generate_video_to_video"),
        (["robot-act", "--model", "cosmos3-nano-droid", "--image", "obs.jpg",
          "--prompt", "pick up the cup", "--observation", "obs.json", "--dry-run"],
         "Cosmos3NanoNimAdapter", "get_action"),
    ]
    for argv, class_name, method in cases:
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = cli_main(argv)
        printed = buf.getvalue()
        assert code == 0, printed
        assert class_name in printed and f".{method}(" in printed, printed
    from tryon.api.moondream import MoondreamAdapter
    try:
        MoondreamAdapter(api_key="test").understand(image="look.jpg")
    except ValueError as exc:
        assert "prompt" in str(exc).lower()
    else:
        raise AssertionError("query without prompt should fail")
    print("\u2713 moondream and cosmos3-nano variant --dry-run resolve")


def check_mercury3_dry_run():
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = cli_main([
            "understand", "--model", "mercury-3",
            "--prompt", "Caption a wool blazer for e-commerce.",
            "--reasoning-effort", "medium",
            "--dry-run",
        ])
    printed = buf.getvalue()
    assert code == 0, printed
    assert "InceptionUnderstandAdapter" in printed and ".understand(" in printed, printed
    assert "'reasoning_effort': 'medium'" in printed, printed
    print("\u2713 understand mercury-3 --dry-run resolves InceptionUnderstandAdapter.understand")


def check_mercury3_requires_prompt():
    from tryon.api.inception import InceptionUnderstandAdapter

    try:
        InceptionUnderstandAdapter(api_key="fake-key-for-validation-test").understand()
    except ValueError as e:
        assert "prompt" in str(e).lower()
    else:
        raise AssertionError("expected ValueError when prompt is missing")


def check_hy4_requires_prompt_or_image():
    from tryon.api.hy import Hy4Adapter

    try:
        Hy4Adapter(api_key="fake-key-for-validation-test").understand()
    except ValueError as e:
        assert "prompt" in str(e).lower()
    else:
        raise AssertionError("expected ValueError when Hy4 has no prompt or image")

    try:
        Hy4Adapter(api_key="fake-key-for-validation-test").understand(
            prompt="hi", video="clip.mp4"
        )
    except ValueError as e:
        assert "video" in str(e).lower()
    else:
        raise AssertionError("expected ValueError when Hy4 is given video")
    print("\u2713 Hy4Adapter.understand() requires prompt; rejects video")


def check_nvidia_nim_dry_runs():
    cases = [
        (
            ["understand", "--model", "nemotron-omni",
             "--image", "data/model-1.jpg", "--prompt", "Describe the outfit"],
            "NemotronOmniUnderstandAdapter",
            "understand",
            "'enable_thinking': True",
        ),
        (
            ["understand", "--model", "nemotron-3.5-super-vl",
             "--image", "data/model-1.jpg", "--prompt", "Describe the outfit"],
            "Nemotron35SuperVLUnderstandAdapter",
            "understand",
            "'enable_thinking': True",
        ),
        (
            ["understand", "--model", "cosmos3-reasoner",
             "--image", "data/model-1.jpg", "--prompt", "What is happening?"],
            "Cosmos3ReasonerAdapter",
            "understand",
            None,
        ),
        (
            ["video-generate", "--model", "cosmos3", "--prompt", "runway walk"],
            "Cosmos3VideoAdapter",
            "generate_text_to_video",
            None,
        ),
        (
            ["video-generate", "--model", "cosmos3", "--prompt", "animate",
             "--image", "data/model-1.jpg"],
            "Cosmos3VideoAdapter",
            "generate_image_to_video",
            None,
        ),
    ]
    for argv, expect_cls, expect_method, expect_kwarg in cases:
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = cli_main([*argv, "--dry-run"])
        printed = buf.getvalue()
        assert code == 0, printed
        assert expect_cls in printed and f".{expect_method}(" in printed, printed
        if expect_kwarg:
            assert expect_kwarg in printed, printed
    print("\u2713 understand nemotron-omni / cosmos3-reasoner and video-generate cosmos3 --dry-run resolve")


def check_nvidia_understand_requires_media():
    from tryon.api.nvidia import NemotronOmniUnderstandAdapter, Cosmos3ReasonerAdapter

    try:
        NemotronOmniUnderstandAdapter(api_key="fake-key-for-validation-test").understand(prompt="hi")
    except ValueError as e:
        assert "image" in str(e) and "video" in str(e) and "audio" in str(e)
    else:
        raise AssertionError("expected ValueError when Nemotron Omni has no media")

    try:
        Cosmos3ReasonerAdapter(api_key="fake-key-for-validation-test").understand(prompt="hi")
    except ValueError as e:
        assert "image" in str(e) and "video" in str(e)
        assert "audio" not in str(e)
    else:
        raise AssertionError("expected ValueError when Cosmos Reasoner has no media")
    print("\u2713 NVIDIA understand adapters reject missing media")


def check_kimi_understand_requires_image_or_video():
    from tryon.api.kimi import KimiUnderstandAdapter

    try:
        KimiUnderstandAdapter(api_key="fake-key-for-validation-test").understand(prompt="hi")
    except ValueError as e:
        assert "image" in str(e) and "video" in str(e)
        print("\u2713 KimiUnderstandAdapter.understand() rejects missing image/video")
    else:
        raise AssertionError("expected ValueError when neither image nor video is given")


def check_kimi_k3_1_pro_request_shape():
    from unittest import mock

    from PIL import Image

    from tryon.api.kimi import KimiUnderstandAdapter

    img = Image.new("RGB", (4, 4))
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = cli_main(["understand", "--model", "kimi-k3.1-pro", "--kimi-model", "kimi-k3.1-pro-highspeed",
                      "--image", "a.jpg", "--reasoning-effort", "low", "--max-tokens", "500", "--dry-run"])
    printed = buf.getvalue()
    assert code == 0 and "'model': 'kimi-k3.1-pro-highspeed'" in printed and "'reasoning_effort': 'low'" in printed, printed

    for model in ("kimi-k3.1-pro", "kimi-k3.1-pro-highspeed"):
        adapter = KimiUnderstandAdapter(api_key="test", model=model)
        message = mock.Mock(content="ok", reasoning_content=None)
        completion = mock.Mock(choices=[mock.Mock(message=message, finish_reason="stop")], usage=None, model=model)
        with mock.patch.object(adapter.client.chat.completions, "create", return_value=completion) as create:
            adapter.understand(image=img, prompt="hi", reasoning_effort="high", max_tokens=321)
        kwargs = create.call_args.kwargs
        assert kwargs["model"] == model and kwargs["reasoning_effort"] == "high", kwargs
        assert kwargs["max_completion_tokens"] == 321 and "max_tokens" not in kwargs, kwargs
        assert "extra_body" not in kwargs, "K3-family models take no thinking toggle"
        try:
            adapter.understand(image=img, thinking=False)
        except ValueError:
            pass
        else:
            raise AssertionError("thinking cannot be disabled on K3.1 Pro")
    try:
        KimiUnderstandAdapter(api_key="test", model="kimi-k2.6").understand(image=img, reasoning_effort="low")
    except ValueError:
        pass
    else:
        raise AssertionError("reasoning_effort stays K3-family only")
    print("\u2713 kimi-k3.1-pro(/-highspeed): CLI variant, request shape, thinking lock, reasoning_effort gating")


def check_qwen_understand_requires_image_or_video():
    from tryon.api.qwen import QwenUnderstandAdapter

    try:
        QwenUnderstandAdapter(api_key="fake-key-for-validation-test").understand(prompt="hi")
    except ValueError as e:
        assert "image" in str(e) and "video" in str(e)
        print("\u2713 QwenUnderstandAdapter.understand() rejects missing image/video")
    else:
        raise AssertionError("expected ValueError when neither image nor video is given")


def check_qwen_image_dry_runs():
    cases = [
        (
            ["generate", "--model", "qwen-image",
             "--prompt", "editorial lookbook, linen trench"],
            "generate_text_to_image",
            "'enable_thinking': True",
        ),
        (
            ["edit", "--model", "qwen-image",
             "--images", "data/model-1.jpg",
             "--prompt", "Change the outfit to a formal business suit"],
            "generate_image_edit",
            "'prompt_extend': True",
        ),
        (
            ["vton", "--model", "qwen-image",
             "--person-image", "data/model-1.jpg",
             "--garment-image", "data/garment.png",
             "--garment-description", "olive green bomber jacket"],
            "generate_virtual_tryon",
            "'enable_thinking': True",
        ),
    ]
    for argv, expect_method, expect_kwarg in cases:
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = cli_main([*argv, "--dry-run"])
        printed = buf.getvalue()
        assert code == 0, printed
        assert "QwenImageAdapter" in printed and f".{expect_method}(" in printed, printed
        assert expect_kwarg in printed, printed
    print("\u2713 generate/edit/vton qwen-image --dry-run resolve the expected calls")


def check_qwen_image_21_and_thx01_dry_runs():
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = cli_main([
            "generate", "--model", "qwen-image-2.1-pro",
            "--prompt", "editorial still", "--dry-run",
        ])
    printed = buf.getvalue()
    assert code == 0 and "QwenImageAdapter" in printed and "'model': 'qwen-image-2.1-pro'" in printed, printed

    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = cli_main([
            "edit", "--model", "qwen-image-2.1-pro",
            "--images", "data/model-1.jpg",
            "--prompt", "Change jacket color", "--dry-run",
        ])
    printed = buf.getvalue()
    assert code == 0 and "generate_image_edit" in printed and "'model': 'qwen-image-2.1-pro'" in printed, printed

    questions = '{"ok": {"type": "noul", "instructions": "Is this valid?"}}'
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = cli_main([
            "decide", "--model", "thx-01",
            "--state", "Refund request", "--questions", questions, "--dry-run",
        ])
    printed = buf.getvalue()
    assert code == 0 and "Thx01Adapter" in printed and "decide" in printed, printed

    print("\u2713 qwen-image-2.1-pro and thx-01 decide --dry-run resolve expected calls")


def check_qwen_image_local_helpers():
    from tryon.models.qwen_image.adapter import (
        QwenImageLocalAdapter,
        _uses_edit_plus,
    )

    assert _uses_edit_plus("Qwen/Qwen-Image-Edit-2511")
    assert _uses_edit_plus("Qwen/Qwen-Image-Edit-2509")
    assert not _uses_edit_plus("Qwen/Qwen-Image-Edit")
    assert not _uses_edit_plus("Qwen/Qwen-Image-2512")
    assert QwenImageLocalAdapter._resolve_hw(None, None, "16:9") == (1664, 928)
    assert QwenImageLocalAdapter._resolve_hw(1024, 768, "1:1") == (1024, 768)
    prompt = QwenImageLocalAdapter.build_tryon_prompt(
        garment_description="olive green bomber jacket"
    )
    assert "olive green bomber jacket" in prompt
    assert "first image" in prompt
    print("\u2713 Qwen-Image local helpers resolve Edit-Plus, aspect map, and VTON prompt")


def check_qwen_image_local_dry_runs():
    cases = [
        (
            ["generate", "--model", "qwen-image-local",
             "--prompt", "editorial lookbook, linen trench"],
            "generate_text_to_image",
            "'true_cfg_scale': 4.0",
        ),
        (
            ["edit", "--model", "qwen-image-local",
             "--images", "data/model-1.jpg",
             "--prompt", "Change the outfit to a formal business suit"],
            "generate_image_edit",
            "'num_inference_steps': 40",
        ),
        (
            ["vton", "--model", "qwen-image-local",
             "--person-image", "data/model-1.jpg",
             "--garment-image", "data/garment.png",
             "--garment-description", "olive green bomber jacket"],
            "generate_virtual_tryon",
            "'true_cfg_scale': 4.0",
        ),
    ]
    for argv, expect_method, expect_kwarg in cases:
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = cli_main([*argv, "--dry-run"])
        printed = buf.getvalue()
        assert code == 0, printed
        assert "QwenImageLocalAdapter" in printed and f".{expect_method}(" in printed, printed
        assert expect_kwarg in printed, printed
    print("\u2713 generate/edit/vton qwen-image-local --dry-run resolve the expected calls")


def check_qwen_image_requires_prompt_and_tryon_inputs():
    from tryon.api.qwen import QwenImageAdapter

    adapter = QwenImageAdapter(api_key="fake-key-for-validation-test")
    try:
        adapter.generate_text_to_image(prompt="")
    except ValueError as e:
        assert "prompt" in str(e)
    else:
        raise AssertionError("expected ValueError when prompt is empty")

    try:
        adapter.generate_virtual_tryon(person="data/model-1.jpg")
    except ValueError as e:
        assert "Garment" in str(e) or "garment" in str(e)
    else:
        raise AssertionError("expected ValueError when garment is missing")
    print("\u2713 QwenImageAdapter rejects empty prompt and missing try-on garment")


def check_minimax_h3_image_generation():
    import warnings
    from unittest.mock import Mock, patch

    from PIL import Image

    args = ["generate", "--model", "minimax-h3-image", "--prompt", "A linen jacket"]
    with contextlib.redirect_stdout(io.StringIO()) as output:
        assert cli_main([*args, "--dry-run"]) == 0
    printed = output.getvalue()
    assert "MiniMaxH3ImageAdapter" in printed
    assert "h3-image" in printed or "MiniMax-H3-Image" in printed

    image_data = io.BytesIO()
    Image.new("RGB", (3, 2), "red").save(image_data, format="PNG")
    raw = image_data.getvalue()
    generated = Mock(status_code=200)
    generated.json.return_value = {
        "data": [
            {"url": "https://example.com/output.png", "size": "3x2"},
            {"error": {"code": "1027", "message": "output image failed content safety check"}},
        ],
        "usage": {"generated_images": 1},
    }
    region = {"MINIMAX_API_KEY": "test", "MINIMAX_API_BASE_URL": "https://api.minimax.cn"}
    post_target = "tryon.api.minimax.h3_image_adapter.requests.post"
    get_target = "tryon.api.minimax.h3_image_adapter.requests.get"
    with tempfile.TemporaryDirectory() as out_dir, patch.dict(os.environ, region), patch(
        post_target, return_value=generated
    ) as post, patch(get_target, return_value=Mock(content=raw, raise_for_status=lambda: None)) as download:
        with warnings.catch_warnings(record=True) as reports:
            warnings.simplefilter("always")
            assert cli_main([*args, "--output-dir", out_dir, "--n", "2",
                             "--model-version", "MiniMax-H3-Image-Highspeed"]) == 0
        assert any("content safety" in str(w.message) for w in reports)
        post.assert_called_once()
        assert post.call_args.args[0] == "https://api.minimax.cn/v1/images/generations"
        assert post.call_args.kwargs["timeout"] == 600
        assert post.call_args.kwargs["allow_redirects"] is False
        body = post.call_args.kwargs["json"]
        assert body["model"] == "MiniMax-H3-Image-Highspeed"
        assert body["prompt"] == "A linen jacket"
        assert body["n"] == 2
        download.assert_called_once_with("https://example.com/output.png", timeout=120)
        saved = list(Path(out_dir).glob("*.png"))
        assert len(saved) == 1
        with Image.open(saved[0]) as image:
            assert image.size == (3, 2) and image.getpixel((0, 0)) == (255, 0, 0)

        generated.json.return_value = {"data": [{"b64_json": base64.b64encode(raw).decode()}]}
        with patch.dict(os.environ, {"MINIMAX_API_BASE_URL": ""}):
            assert cli_main([*args, "--output-dir", out_dir, "--response-format", "b64_json"]) == 0
        assert post.call_args.args == ("https://api.minimax.io/v1/images/generations",)
        assert post.call_args.kwargs["json"]["model"] == "MiniMax-H3-Image"
        assert download.call_count == 1

        post.reset_mock()
        generated.status_code = 422
        generated.json.return_value = {
            "error": {"type": "unprocessable_entity_error", "message": "no image generated", "code": "422"}
        }
        with contextlib.redirect_stderr(io.StringIO()) as errors:
            assert cli_main([*args, "--output-dir", out_dir]) == 1
        assert "422" in errors.getvalue() and "no image generated" in errors.getvalue()
        post.assert_called_once()
    print("MiniMax H3 image CLI dry run, URL, base64 and error handling passed")


def check_minimax_h3_requires_prompt():
    from tryon.api.minimax import MiniMaxH3Adapter
    from tryon.models.minimax_h3.adapter import snap_num_frames

    adapter = MiniMaxH3Adapter(api_key="fake-key-for-validation-test")
    try:
        adapter.generate_text_to_video(prompt="")
    except ValueError as e:
        assert "prompt" in str(e)
    else:
        raise AssertionError("expected ValueError when MiniMax H3 prompt is empty")

    assert snap_num_frames(120) == 124
    assert snap_num_frames(124) == 124
    assert snap_num_frames(400) == 362
    print("\u2713 MiniMaxH3Adapter rejects empty prompt; local frame snap stays on 17*n+5")

    fast = MiniMaxH3Adapter(api_key="fake-key-for-validation-test", model="MiniMax-H3-Max")
    try:
        fast.generate_text_to_video(prompt="ok", duration=4)
    except ValueError as e:
        assert "5" in str(e) and "MiniMax-H3-Max" in str(e)
    else:
        raise AssertionError("expected ValueError for H3 Max duration 4")
    try:
        fast.generate_text_to_video(prompt="ok", resolution="2K")
    except ValueError as e:
        assert "2K" in str(e) or "480P" in str(e)
    else:
        raise AssertionError("expected ValueError for H3 Max 2K")
    try:
        fast.generate_text_to_video(prompt="ok", reference_image="look.jpg")
    except ValueError as e:
        assert "reference" in str(e).lower()
    else:
        raise AssertionError("expected ValueError for H3 Max reference-to-video")
    print("\u2713 MiniMax H3 Max rejects 4s, 2K, and reference-to-video")


def check_fal_h3_max_requires_prompt():
    from tryon.api.fal import FalH3MaxAdapter

    adapter = FalH3MaxAdapter(api_key="fake-key-for-validation-test")
    try:
        adapter.generate_text_to_video(prompt="")
    except ValueError as e:
        assert "prompt" in str(e)
    else:
        raise AssertionError("expected ValueError when Fal H3 Max prompt is empty")
    try:
        adapter.generate_text_to_video(prompt="ok", duration=4)
    except ValueError as e:
        assert "5" in str(e)
    else:
        raise AssertionError("expected ValueError for Fal H3 Max duration 4")
    try:
        adapter.generate_text_to_video(prompt="ok", reference_audio="voice.mp3")
    except ValueError as e:
        assert "audio" in str(e).lower()
    else:
        raise AssertionError("expected ValueError for audio-only Fal R2V")
    try:
        adapter.generate_image_to_video(
            image="look.jpg", prompt="ok", reference_image="style.jpg"
        )
    except ValueError as e:
        assert "mutually exclusive" in str(e).lower() or "reference" in str(e).lower()
    else:
        raise AssertionError("expected ValueError when mixing I2V and R2V")
    print("\u2713 FalH3MaxAdapter rejects empty prompt, 4s, audio-only R2V, and mixed I2V+R2V")


def check_fal_h3_max_lipsync_requires_valid_resolution():
    from tryon.api.fal import FalH3MaxAdapter

    adapter = FalH3MaxAdapter(api_key="fake-key-for-validation-test")
    try:
        adapter.generate_lip_sync(image="face.jpg", audio="line.wav", resolution="4K")
    except ValueError as e:
        assert "resolution" in str(e).lower()
    else:
        raise AssertionError("expected ValueError for H3 Max Lip Sync resolution 4K")
    print("\u2713 FalH3MaxAdapter.generate_lip_sync rejects an invalid resolution")


def check_p_video_2_pro_requires_valid_duration():
    from tryon.api.pruna import PVideo2ProAdapter

    adapter = PVideo2ProAdapter(api_key="fake-key-for-validation-test")
    try:
        adapter.generate_text_to_video(prompt="ok", duration=20)
    except ValueError as e:
        assert "duration" in str(e).lower()
    else:
        raise AssertionError("expected ValueError for P-Video-2-Pro duration 20")
    try:
        adapter.generate_text_to_video(prompt="")
    except ValueError as e:
        assert "prompt" in str(e)
    else:
        raise AssertionError("expected ValueError for P-Video-2-Pro empty prompt")
    print("\u2713 PVideo2ProAdapter rejects empty prompt and out-of-range duration")


def check_qwen_omni_flash_audio_requires_omni_model():
    from tryon.api.qwen import QwenUnderstandAdapter

    adapter = QwenUnderstandAdapter(api_key="fake-key-for-validation-test", model="qwen3.8-max")
    try:
        adapter.understand(audio="voice.wav", prompt="What is said?")
    except ValueError as e:
        assert "omni" in str(e).lower()
    else:
        raise AssertionError("expected ValueError when qwen3.8-max is given audio")
    print("\u2713 QwenUnderstandAdapter rejects audio input on a non-omni model")


def check_glm_rejects_invalid_reasoning_effort():
    from tryon.api.zai import GLMUnderstandAdapter

    adapter = GLMUnderstandAdapter(api_key="fake-key-for-validation-test")
    try:
        adapter.understand(image="data/model-1.jpg", prompt="hi", reasoning_effort="ultra")
    except ValueError as e:
        assert "reasoning_effort" in str(e)
    else:
        raise AssertionError("expected ValueError for an invalid GLM reasoning_effort")
    print("\u2713 GLMUnderstandAdapter rejects an invalid reasoning_effort")


def check_deepseek_flash_requires_image():
    from tryon.api.deepseek import DeepSeekUnderstandAdapter

    adapter = DeepSeekUnderstandAdapter(api_key="fake-key-for-validation-test")
    try:
        adapter.understand(prompt="hi")
    except ValueError as e:
        assert "image" in str(e).lower()
    else:
        raise AssertionError("expected ValueError when deepseek-flash gets no image")
    try:
        adapter.understand_image("data/model-1.jpg", prompt="hi", reasoning_effort="ultra")
    except ValueError as e:
        assert "reasoning_effort" in str(e)
    else:
        raise AssertionError("expected ValueError for an invalid DeepSeek reasoning_effort")
    print("\u2713 DeepSeekUnderstandAdapter requires an image and rejects an invalid reasoning_effort")


def check_ternary_bonsai_reports_connection_errors_clearly():
    from tryon.models.ternary_bonsai import TernaryBonsaiAdapter

    adapter = TernaryBonsaiAdapter(base_url="http://127.0.0.1:1")
    try:
        adapter.understand(prompt="hi")
    except RuntimeError as e:
        assert "prismml.com" in str(e).lower() or "bonsai" in str(e).lower()
    else:
        raise AssertionError("expected RuntimeError when no local Bonsai server is running")
    print("\u2713 TernaryBonsaiAdapter raises a clear error when the local server is unreachable")


def check_new_model_integrations_dry_runs():
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = cli_main([
            "video-generate", "--model", "p-video-2-pro",
            "--prompt", "A model walking a runway", "--duration", "10", "--dry-run",
        ])
    printed = buf.getvalue()
    assert code == 0 and "PVideo2ProAdapter" in printed and "'duration': 10" in printed, printed

    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = cli_main([
            "video-generate", "--model", "fal-h3-max-lipsync",
            "--image", "data/model-1.jpg", "--audio", "data/voice.wav",
            "--resolution", "1080P", "--dry-run",
        ])
    printed = buf.getvalue()
    assert code == 0 and "generate_lip_sync" in printed and "'resolution': '1080P'" in printed, printed

    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = cli_main([
            "understand", "--model", "qwen3.8-omni-flash",
            "--audio", "data/voice.wav", "--prompt", "What is said?", "--dry-run",
        ])
    printed = buf.getvalue()
    assert code == 0 and "'model': 'qwen3.8-omni-flash'" in printed, printed

    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = cli_main([
            "understand", "--model", "glm-5.3-flashx",
            "--image", "data/model-1.jpg", "--prompt", "Describe the outfit", "--dry-run",
        ])
    printed = buf.getvalue()
    assert code == 0 and "GLMUnderstandAdapter" in printed and "'reasoning_effort': 'max'" in printed, printed

    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = cli_main([
            "understand", "--model", "deepseek-flash",
            "--image", "data/model-1.jpg", "--prompt", "Describe the outfit",
            "--reasoning-effort", "none", "--dry-run",
        ])
    printed = buf.getvalue()
    assert code == 0 and "DeepSeekUnderstandAdapter" in printed and "'reasoning_effort': 'none'" in printed, printed

    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = cli_main([
            "understand", "--model", "ternary-bonsai-2-27b",
            "--prompt", "hi", "--thinking-budget-tokens", "512", "--dry-run",
        ])
    printed = buf.getvalue()
    assert code == 0 and "'thinking_budget_tokens': 512" in printed, printed

    print(
        "\u2713 video-generate p-video-2-pro / fal-h3-max-lipsync and "
        "understand qwen3.8-omni-flash / glm-5.3-flashx / deepseek-flash / ternary-bonsai-2-27b "
        "--dry-run resolve the expected calls"
    )


def check_deepseek_local_dry_runs():
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = cli_main([
            "understand", "--model", "deepseek-vl2",
            "--image", "data/model-1.jpg", "--prompt", "Describe the outfit", "--dry-run",
        ])
    printed = buf.getvalue()
    assert code == 0 and "DeepSeekVL2Adapter" in printed and "'do_sample': False" in printed, printed

    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = cli_main([
            "understand", "--model", "deepseek-vl2",
            "--video", "data/clip.mp4", "--prompt", "Summarize", "--num-frames", "4", "--dry-run",
        ])
    printed = buf.getvalue()
    assert code == 0 and "'video': 'data/clip.mp4'" in printed and "'num_frames': 4" in printed, printed

    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = cli_main([
            "understand", "--model", "deepseek-ocr",
            "--image", "data/model-1.jpg", "--dry-run",
        ])
    printed = buf.getvalue()
    assert code == 0 and "DeepSeekOCRAdapter" in printed and "'mode': 'markdown'" in printed, printed

    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = cli_main([
            "understand", "--model", "deepseek-ocr",
            "--image", "data/model-1.jpg", "--ocr-mode", "free", "--no-crop-mode", "--dry-run",
        ])
    printed = buf.getvalue()
    assert code == 0 and "'mode': 'free'" in printed and "'crop_mode': False" in printed, printed

    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = cli_main(["understand", "--model", "deepseek-ocr", "--dry-run"])
    assert code != 0, "expected deepseek-ocr to require --image"

    print(
        "\u2713 understand deepseek-vl2 (image/video) / deepseek-ocr (--ocr-mode, "
        "not --mode) --dry-run resolve the expected calls"
    )


def check_limite_dry_run_and_requires_prompt():
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = cli_main([
            "understand", "--model", "limite-1b-violetto",
            "--prompt", "If x + 3 = 8, what is x?", "--dry-run",
        ])
    printed = buf.getvalue()
    assert code == 0 and "LimiteAdapter" in printed and "'max_new_tokens': 512" in printed, printed

    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = cli_main(["understand", "--model", "limite-1b-violetto", "--dry-run"])
    assert code != 0, "expected limite-1b-violetto to require --prompt"

    print("\u2713 understand limite-1b-violetto --dry-run resolves the expected call and requires --prompt")


def check_elevenlabs_requires_text_and_valid_choices():
    from tryon.api.elevenlabs import ElevenLabsAdapter

    adapter = ElevenLabsAdapter(api_key="fake-key-for-validation-test")
    try:
        adapter.generate_speech("")
    except ValueError as e:
        assert "text" in str(e).lower()
    else:
        raise AssertionError("expected ValueError for empty text")
    try:
        adapter.generate_speech("hi", voice_id="")
    except ValueError as e:
        assert "voice_id" in str(e).lower()
    else:
        raise AssertionError("expected ValueError for empty voice_id")
    try:
        adapter.generate_speech("hi", model="eleven_v5")
    except ValueError as e:
        assert "model" in str(e).lower()
    else:
        raise AssertionError("expected ValueError for an unsupported model")
    try:
        adapter.generate_speech("hi", output_format="mp3_9999")
    except ValueError as e:
        assert "output_format" in str(e).lower()
    else:
        raise AssertionError("expected ValueError for an invalid output_format")
    print("\u2713 ElevenLabsAdapter rejects empty text/voice_id and invalid model/output_format")


def check_audio_extension_sniffing():
    from tryon.cli.runner import _sniff_audio_extension

    assert _sniff_audio_extension(b"ID3" + b"\x00" * 10) == ".mp3"
    assert _sniff_audio_extension(b"\xff\xfb" + b"\x00" * 10) == ".mp3"
    assert _sniff_audio_extension(b"RIFF\x00\x00\x00\x00WAVEfmt ") == ".wav"
    assert _sniff_audio_extension(b"OggS" + b"\x00" * 10) == ".opus"
    assert _sniff_audio_extension(b"\x00" * 20) == ".raw"
    print("\u2713 _sniff_audio_extension detects mp3/wav/opus, falls back to .raw for headerless PCM")


def check_tts_dry_runs():
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = cli_main([
            "tts", "--model", "eleven-v4",
            "--text", "Welcome to the spring collection.", "--dry-run",
        ])
    printed = buf.getvalue()
    assert code == 0 and "ElevenLabsAdapter" in printed and "'model': 'eleven_v4'" in printed, printed
    assert "'voice_id': '21m00Tcm4TlvDq8ikWAM'" in printed, printed

    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = cli_main([
            "tts", "--model", "eleven-v4-turbo",
            "--text", "[whispers] Hello.", "--output-format", "wav_44100",
            "--voice-id", "custom-voice-id", "--dry-run",
        ])
    printed = buf.getvalue()
    assert code == 0 and "'model': 'eleven_v4_turbo'" in printed and "'output_format': 'wav_44100'" in printed, printed
    assert "'voice_id': 'custom-voice-id'" in printed, printed

    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = cli_main(["tts", "--model", "eleven-v4", "--dry-run"])
    assert code != 0, "expected eleven-v4 to require --text"

    print("\u2713 tts eleven-v4 / eleven-v4-turbo --dry-run resolve the expected calls")


def check_decide_embed_haiku_relight_dry_runs():
    """claude-haiku-5-5, fal-h3-max-relight and the new decide / embed services."""
    cases = [
        (["understand", "--model", "gpt-6.3-astra", "--image", "a.jpg", "--prompt", "fabric?",
          "--reasoning-effort", "high"],
         "GPTAstraUnderstandAdapter", "understand", ["'reasoning_effort': 'high'", "'model': 'gpt-6.3-astra'"]),
        (["understand", "--model", "claude-opus-5-6", "--image", "a.jpg", "--prompt", "fabric?",
          "--effort", "max"],
         "ClaudeUnderstandAdapter", "understand", ["'effort': 'max'", "'model': 'claude-opus-5-6'"]),
        (["understand", "--model", "claude-haiku-5-5", "--image", "a.jpg", "--prompt", "fabric?",
          "--effort", "low", "--no-thinking"],
         "ClaudeUnderstandAdapter", "understand", ["'effort': 'low'", "'thinking': False", "'model': 'claude-haiku-5-5'"]),
        (["video-generate", "--model", "fal-h3-max-relight", "--video", "clip.mp4",
          "--reference-image", "sphere.png", "--resolution", "1080P"],
         "FalH3MaxAdapter", "generate_relight", ["'video': 'clip.mp4'", "'reference_image': 'sphere.png'", "'resolution': '1080P'"]),
        (["decide", "--model", "d1-3b", "--questions", "q.json", "--image", "a.jpg", "b.jpg"],
         "LiquidD1Adapter", "decide", ["'variant': 'd1-3B'", "'image': ['a.jpg', 'b.jpg']"]),
        (["decide", "--model", "d1-omni-600m", "--questions", "q.json", "--audio", "clip.wav"],
         "LiquidD1Adapter", "decide", ["'variant': 'd1-omni-600M'", "'audio': 'clip.wav'"]),
        (["robot-act", "--model", "dream-1", "--frames", "frames.json", "--observation", "obs.json"],
         "Dream1Adapter", "get_action", ["'checkpoint': 'dreamlabs/dream-1'", "'frames': 'frames.json'"]),
        (["robot-act", "--model", "dream-1-flash", "--frames", "frames.json", "--observation", "obs.json"],
         "Dream1Adapter", "get_action", ["'checkpoint': 'dreamlabs/dream-1-flash'"]),
        (["decide", "--model", "d3-turbo", "--questions", "q.json", "--state", "linen shirt"],
         "D3ApiAdapter", "decide", ["'model_id': 'vllm-sr/d3-turbo'", "'state': 'linen shirt'"]),
        (["decide", "--model", "d3-flash", "--questions", "q.json", "--image", "look.jpg"],
         "D3ApiAdapter", "decide", ["'model_id': 'vllm-sr/d3-flash'", "'image': ['look.jpg']"]),
        (["decide", "--model", "d3-turbo-local", "--questions", "q.json", "--image", "a.jpg"],
         "D3LocalAdapter", "decide", ["'variant': 'turbo'", "'image': ['a.jpg']"]),
        (["decide", "--model", "jev", "--questions", "q.json", "--state", "red satin gown"],
         "JevAdapter", "decide", ["'model': 'jev-latest'", "'state': 'red satin gown'"]),
        (["decide", "--model", "mercury-decide", "--questions", "q.json", "--state", "linen shirt"],
         "MercuryDecideAdapter", "decide", ["'model': 'mercury-decide'", "'state': 'linen shirt'"]),
        (["decide", "--model", "mercury-decide", "--questions", "q.json", "--image", "look.jpg"],
         "MercuryDecideAdapter", "decide", ["'image': ['look.jpg']"]),
        (["decide", "--model", "videojev-4b", "--questions", "vj.json", "--video", "clip.mp4"],
         "VideoJevAdapter", "decide", ["'variant': '4b'", "'video': 'clip.mp4'"]),
        (["decide", "--model", "videojev-35b-a3b", "--questions", "vj.json", "--video", "clip.mp4"],
         "VideoJevAdapter", "decide", ["'variant': '35b-a3b'", "'context': 262144"]),
        (["embed", "--model", "embeddinggemma-2", "--text", "red gown", "--image", "a.jpg",
          "--query", "formal dress", "--dim", "256", "--modalities", "text+image"],
         "EmbeddingGemma2Adapter", "embed", ["'modalities': 'text+image'", "'dim': 256", "'query': 'formal dress'"]),
        (["embed", "--model", "pplx-embed-v2-late-9b", "--image", "p1.png", "p2.png", "--query", "wool coat"],
         "PplxEmbedLateAdapter", "embed", ["'variant': '9b'", "'image': ['p1.png', 'p2.png']"]),
        (["embed", "--model", "pplx-embed-v2-late-0.6b", "--text", "a b"],
         "PplxEmbedLateAdapter", "embed", ["'variant': '0.6b'"]),
    ]
    for argv, cls, method, needles in cases:
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = cli_main([*argv, "--dry-run"])
        printed = buf.getvalue()
        assert code == 0, printed
        assert cls in printed and f".{method}(" in printed, printed
        for needle in needles:
            assert needle in printed, (needle, printed)
    for argv in (
        ["decide", "--model", "jev", "--questions", "q.json", "--dry-run"],   # --state required
        ["decide", "--model", "d1-3b", "--dry-run"],                          # --questions required
    ):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(io.StringIO()):
            try:
                code = cli_main(argv)
            except SystemExit as exc:
                code = exc.code
        assert code != 0, argv
    print("\u2713 claude-haiku-5-5 / fal-h3-max-relight / decide (d1, jev) / embed --dry-run resolve")


def check_decision_helpers_and_adapters():
    import json
    import tempfile
    from unittest import mock

    from tryon.decision import load_questions, load_state

    good = {
        "refund": {"type": "noul", "instructions": "Refund?"},
        "team": {"type": "choice", "instructions": "Team?", "criteria": {"a": "x", "b": "y"}},
        "urgency": {"type": "score", "instructions": "Urgency?", "criteria": ["low", "high"]},
    }
    assert load_questions(good) == good
    assert load_questions(json.dumps(good)) == good
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
        json.dump(good, f)
    assert load_questions(f.name) == good
    for bad in (
        {}, "not json", {"q": {"type": "maybe", "instructions": "x"}}, {"q": {"type": "noul"}},
        {"q": {"type": "choice", "instructions": "x", "criteria": {"only": "one"}}},
        {"q": {"type": "score", "instructions": "x", "criteria": ["only-one"]}},
    ):
        try:
            load_questions(bad)
        except ValueError:
            pass
        else:
            raise AssertionError(f"expected ValueError for {bad!r}")
    assert load_state('{"a": 1}') == {"a": 1} and load_state("plain text") == "plain text"

    # Jev: payload shape + error handling (no network)
    from tryon.api.typesafe import JevAdapter

    adapter = JevAdapter(api_key="test")
    fake = mock.Mock(status_code=200)
    fake.json.return_value = {"model": "jev-1.13.0", "answers": {"refund": {"type": "noul", "noul": 0.9}},
                              "usage": {"input_tokens": 12, "output_tokens": 0}}
    with mock.patch("tryon.api.typesafe.adapter.requests.post", return_value=fake) as post:
        out = adapter.decide(questions=good, state="I want my money back")
    body = post.call_args.kwargs["json"]
    assert post.call_args.args[0].endswith("/v1/systemone")
    assert body["model"] == "jev-latest" and body["state"] == "I want my money back" and body["questions"] == good
    assert post.call_args.kwargs["headers"]["Authorization"] == "Bearer test"
    assert out["answers"]["refund"]["noul"] == 0.9
    try:
        adapter.decide(questions=good, state=None)
    except ValueError:
        pass
    else:
        raise AssertionError("Jev must require a state")
    bad = mock.Mock(status_code=401, text="nope")
    with mock.patch("tryon.api.typesafe.adapter.requests.post", return_value=bad):
        try:
            adapter.decide(questions=good, state="x")
        except RuntimeError as exc:
            assert "401" in str(exc)
        else:
            raise AssertionError("expected RuntimeError on HTTP 401")
    try:
        JevAdapter(api_key="test", model="jev-9")
    except ValueError:
        pass
    else:
        raise AssertionError("unknown Jev model must be rejected")

    # Liquid d1: invalid variant / missing deps raise clear errors before touching weights
    from tryon.models.liquid_d1 import LiquidD1Adapter

    try:
        LiquidD1Adapter(variant="d1-70B")
    except ValueError:
        pass
    else:
        raise AssertionError("unknown d1 variant must be rejected")
    from tryon.decision import load_videojev_questions

    good_vj = [
        {"id": "g1", "task": "grounding", "query": "walks runway"},
        {"id": "q1", "task": "choice", "query": "Outfit?", "options": ["A. Gown", "B. Denim"]},
    ]
    assert load_videojev_questions(good_vj) == good_vj
    try:
        load_videojev_questions([{"id": "x", "task": "choice", "query": "?" }])
        raise AssertionError("VideoJev choice without options must fail")
    except ValueError:
        pass
    print("\u2713 decide: question schema validation, Jev request/response, d1 variant checks, VideoJev schema")


def check_embeddings_packaging_and_adapters():
    from pathlib import Path

    import numpy as np

    from tryon.cli.registry import get_model
    from tryon.cli.runner import _package_embeddings

    with tempfile.TemporaryDirectory() as tmp:
        dense = {"model": "m", "kind": "dense", "labels": ["a", "b"],
                 "embeddings": np.arange(6, dtype="float32").reshape(2, 3), "scores": [0.5, 0.25]}
        packaged = _package_embeddings(dense, Path(tmp), "embed_test")
        assert packaged["output_kind"] == "embeddings" and packaged["count"] == 2 and packaged["dim"] == 3
        assert packaged["shapes"] == [[3], [3]] and packaged["scores"] == [0.5, 0.25]
        saved = np.load(packaged["output_path"])
        assert saved["emb_1"].tolist() == [3.0, 4.0, 5.0]

        multi = {"model": "m", "kind": "multi_vector", "labels": ["p1"],
                 "embeddings": [np.ones((5, 128), dtype="float32")]}
        packaged = _package_embeddings(multi, Path(tmp), "embed_multi")
        assert packaged["dim"] == 128 and packaged["shapes"] == [[5, 128]] and packaged["kind"] == "multi_vector"
    assert get_model("embed", "embeddinggemma-2").output_kind == "embeddings"

    from tryon.models.embeddinggemma import EmbeddingGemma2Adapter
    from tryon.models.pplx_embed import PplxEmbedLateAdapter

    for factory in (lambda: EmbeddingGemma2Adapter(modalities="audio-only"), lambda: PplxEmbedLateAdapter(variant="3b")):
        try:
            factory()
        except ValueError:
            pass
        else:
            raise AssertionError("invalid option must be rejected before heavy imports")
    print("\u2713 embed: .npz packaging for dense + multi-vector, adapter option validation")


def check_haiku_and_relight_adapters():
    from unittest import mock

    from tryon.api.claude import ClaudeUnderstandAdapter
    from tryon.api.fal import FalH3MaxAdapter

    adapter = ClaudeUnderstandAdapter(api_key="test")
    block = mock.Mock(type="text", text="cotton, navy, slim fit")
    message = mock.Mock(content=[block], model="claude-haiku-5-5", stop_reason="end_turn", usage=None)
    with mock.patch.object(adapter.client.messages, "create", return_value=message) as create:
        out = adapter.understand(image="https://example.com/a.png", prompt="describe", effort="high", thinking=False)
    kwargs = create.call_args.kwargs
    assert out["text"] == "cotton, navy, slim fit"
    assert kwargs["model"] == "claude-haiku-5-5" and kwargs["thinking"] == {"type": "disabled"}
    assert kwargs["extra_body"] == {"output_config": {"effort": "high"}}
    assert "temperature" not in kwargs and "top_p" not in kwargs  # non-default values return 400 on Haiku 5.5
    assert kwargs["messages"][0]["content"][0] == {"type": "image", "source": {"type": "url", "url": "https://example.com/a.png"}}
    for bad in ({"effort": "max", "thinking": False}, {"effort": "turbo"}):
        try:
            adapter.understand(prompt="x", **bad)
        except ValueError:
            pass
        else:
            raise AssertionError(bad)
    try:
        ClaudeUnderstandAdapter(api_key="test", model="claude-haiku-4-5")
    except ValueError:
        pass
    else:
        raise AssertionError("unknown claude model must be rejected")

    opus = ClaudeUnderstandAdapter(api_key="test", model="claude-opus-5-6")
    assert opus.model == "claude-opus-5-6"

    fal = FalH3MaxAdapter(api_key="test")
    with mock.patch.object(fal, "_run_endpoint", return_value=b"mp4") as run:
        assert fal.generate_relight("https://e.com/v.mp4", "https://e.com/sphere.png", resolution="2K", seed=7) == b"mp4"
    endpoint, payload = run.call_args.args
    assert endpoint == "minimax/h3-max/relight"
    assert payload["video_url"] == "https://e.com/v.mp4" and payload["reference_image_url"] == "https://e.com/sphere.png"
    assert payload["resolution"] == "2K" and payload["aspect_ratio"] == "16:9" and payload["seed"] == 7
    assert "prompt" not in payload  # the relight endpoint has no prompt field
    for bad in ({"resolution": "4K"}, {"aspect_ratio": "5:4"}):
        try:
            fal.generate_relight("https://e.com/v.mp4", "https://e.com/s.png", **bad)
        except ValueError:
            pass
        else:
            raise AssertionError(bad)
    print("\u2713 Claude Haiku 5.5 request shape + H3 Max Relight payload/validation")


def check_nano_banana_21_and_fashn_vton_local():
    import sys
    import types
    from unittest import mock

    cases = [
        (["generate", "--model", "nano-banana-2.1", "--prompt", "banner", "--aspect-ratio", "8:1", "--resolution", "4K"],
         "NanoBanana21Adapter", "generate_text_to_image", ["'aspect_ratio': '8:1'", "'resolution': '4K'"]),
        (["generate", "--model", "nano-banana-2.1", "--video", "clip.mp4", "--prompt", "poster",
          "--aspect-ratio", "16:9", "--resolution", "2K"],
         "NanoBanana21Adapter", "generate_video_to_image",
         ["'video': 'clip.mp4'", "'aspect_ratio': '16:9'", "'resolution': '2K'"]),
        (["edit", "--model", "nano-banana-2.1", "--image", "a.jpg", "--prompt", "make it blue", "--aspect-ratio", "1:4"],
         "NanoBanana21Adapter", "generate_image_edit", ["'aspect_ratio': '1:4'"]),
        (["vton", "--model", "fashn-vton-1.5", "--person-image", "p.jpg", "--garment-image", "g.png",
          "--category", "one-pieces", "--garment-photo-type", "flat-lay", "--num-samples", "2", "--steps", "20",
          "--no-segmentation-free", "--weights-dir", "/tmp/w"],
         "FashnVTONLocalAdapter", "generate_and_decode",
         ["'category': 'one-pieces'", "'garment_photo_type': 'flat-lay'", "'num_timesteps': 20", "'segmentation_free': False", "'weights_dir': '/tmp/w'"]),
    ]
    for argv, cls, method, needles in cases:
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = cli_main([*argv, "--dry-run"])
        printed = buf.getvalue()
        assert code == 0, printed
        assert cls in printed and f".{method}(" in printed, printed
        for needle in needles:
            assert needle in printed, (needle, printed)
    # 8:1 is a 2.1-only ratio: the older Nano Banana 2 spec must still reject it
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        try:
            code = cli_main(["generate", "--model", "nano-banana-2", "--prompt", "x", "--aspect-ratio", "8:1", "--dry-run"])
        except SystemExit as exc:
            code = exc.code
    assert code != 0

    from tryon.api.nano_banana import NanoBanana2Adapter, NanoBanana21Adapter

    assert NanoBanana21Adapter.MODEL_NAME == "gemini-nano-banana-2.1"
    assert NanoBanana2Adapter.MODEL_NAME == "gemini-3.1-flash-image-preview"
    assert {"1:4", "4:1", "1:8", "8:1"} <= set(NanoBanana21Adapter.ASPECT_RATIOS)
    assert not ({"1:4", "4:1", "1:8", "8:1"} & set(NanoBanana2Adapter.ASPECT_RATIOS))
    adapter = NanoBanana21Adapter(api_key="test")
    try:
        adapter.generate_text_to_image("x", aspect_ratio="7:1")
    except ValueError:
        pass
    else:
        raise AssertionError("unknown ratio must be rejected")

    # FASHN VTON local: validation + pipeline call shape using a stub fashn_vton package
    from PIL import Image

    calls = {}

    class StubPipeline:
        def __init__(self, weights_dir, device=None):
            calls["init"] = (weights_dir, device)

        def __call__(self, **kwargs):
            calls["call"] = kwargs
            return types.SimpleNamespace(images=[Image.new("RGB", (8, 8))] * kwargs["num_samples"])

    stub = types.ModuleType("fashn_vton")
    stub.TryOnPipeline = StubPipeline
    with tempfile.TemporaryDirectory() as tmp, mock.patch.dict(sys.modules, {"fashn_vton": stub}):
        from tryon.models.fashn_vton import FashnVTONLocalAdapter
        import tryon.models.fashn_vton.adapter as fv

        with mock.patch.object(fv, "ensure_weights", side_effect=lambda d: d):
            adapter = FashnVTONLocalAdapter(weights_dir=tmp, device="cpu")
            images = adapter.generate_and_decode(Image.new("RGB", (4, 4)), Image.new("RGB", (4, 4)),
                                                 category="bottoms", num_samples=2, seed=7)
        assert len(images) == 2 and calls["init"] == (tmp, "cpu")
        assert calls["call"]["category"] == "bottoms" and calls["call"]["seed"] == 7
        assert calls["call"]["segmentation_free"] is True and calls["call"]["guidance_scale"] == 1.5
        for bad in ({"category": "shoes"}, {"garment_photo_type": "mannequin"}, {"num_samples": 5}, {"num_timesteps": 0}):
            try:
                adapter.generate_and_decode(Image.new("RGB", (4, 4)), Image.new("RGB", (4, 4)), **bad)
            except ValueError:
                pass
            else:
                raise AssertionError(bad)
        # weights helper: present files short-circuit; missing ones trigger HF downloads
        w = Path(tmp) / "w"
        (w / "dwpose").mkdir(parents=True)
        (w / "model.safetensors").write_bytes(b"x")
        for name in fv.DWPOSE_FILES:
            (w / "dwpose" / name).write_bytes(b"x")
        assert fv.ensure_weights(w) == w
    print("\u2713 nano-banana-2.1 (generate/edit, wide ratios) and fashn-vton-1.5 (local VTON) resolve and validate")


def check_happywan_adapter():
    from unittest import mock

    from tryon.api.wan import HappyWanVideoAdapter

    base = "https://ws-test.ap-southeast-1.maas.aliyuncs.com/api/v1"
    adapter = HappyWanVideoAdapter(
        api_key="test",
        base_url=base,
        model="happywan-prime",
    )
    with mock.patch.object(adapter, "_submit", return_value="task-1") as submit, mock.patch.object(
        adapter, "_poll", return_value={"video_url": "https://example.com/out.mp4"}
    ), mock.patch.object(adapter, "_download", return_value=b"mp4"):
        out = adapter.generate_text_to_video(
            prompt="runway walk",
            duration=5,
            resolution="720P",
            ratio="16:9",
        )
    assert out == b"mp4"
    payload = submit.call_args.args[0]
    assert payload["model"] == "happywan-prime"
    assert payload["input"]["prompt"] == "runway walk"
    assert payload["parameters"]["reference_task_type"] == "auto"
    assert payload["parameters"]["duration"] == 5

    try:
        HappyWanVideoAdapter(api_key="test", base_url="https://dashscope-intl.aliyuncs.com/api/v1")
    except ValueError:
        pass
    else:
        raise AssertionError("non-workspace base URL must be rejected")

    print("\u2713 HappyWan adapter payload shape and workspace base URL validation")


def check_nano_banana_3_glm_54_fal_recast():
    from unittest import mock

    from tryon.api.fal import FalRecastProAdapter
    from tryon.api.nano_banana import NanoBanana3Adapter

    cases = [
        (["generate", "--model", "nano-banana-3", "--prompt", "hero", "--resolution", "8K", "--aspect-ratio", "16:9"],
         "NanoBanana3Adapter", "generate_text_to_image", ["'resolution': '8K'"]),
        (["edit", "--model", "nano-banana-3", "--image", "a.jpg", "--prompt", "refine", "--resolution", "8K"],
         "NanoBanana3Adapter", "generate_image_edit", ["'resolution': '8K'"]),
        (["understand", "--model", "glm-5.4", "--image", "g.jpg", "--prompt", "Describe outfit"],
         "GLMUnderstandAdapter", "understand", ["'model': 'glm-5.4'"]),
        (["video-generate", "--model", "fal-recast-pro", "--video", "clip.mp4",
          "--reference-images", "a.jpg", "b.jpg", "--prompt", "Replace with @Image1", "--resolution", "1080p"],
         "FalRecastProAdapter", "generate_video_recast",
         ["'video': 'clip.mp4'", "'resolution': '1080p'"]),
    ]
    for argv, cls, method, needles in cases:
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = cli_main([*argv, "--dry-run"])
        printed = buf.getvalue()
        assert code == 0, printed
        assert cls in printed and f".{method}(" in printed, printed
        for needle in needles:
            assert needle in printed, (needle, printed)

    assert NanoBanana3Adapter.MODEL_NAME == "gemini-nano-banana-3"
    assert "8K" in NanoBanana3Adapter.VALID_RESOLUTIONS
    adapter = NanoBanana3Adapter(api_key="test")
    try:
        adapter.generate_text_to_image("x", resolution="4K-only-bad")
    except ValueError:
        pass
    else:
        raise AssertionError("bad resolution must be rejected")

    fal = FalRecastProAdapter(api_key="test")
    with mock.patch.object(fal, "_run", return_value=b"mp4") as run:
        assert fal.generate_video_recast(
            "https://e.com/v.mp4",
            ["https://e.com/a.jpg"],
            resolution="720p",
        ) == b"mp4"
    payload = run.call_args.args[0]
    assert payload["video_url"] == "https://e.com/v.mp4"
    assert payload["resolution"] == "720p"
    assert len(payload["reference_image_urls"]) == 1

    from tryon.api.zai import GLMUnderstandAdapter

    glm = GLMUnderstandAdapter(api_key="test", model="glm-5.4")
    captured = {}

    class FakeCompletions:
        def create(self, **kwargs):
            captured.update(kwargs)
            msg = type("M", (), {"content": "ok", "reasoning_content": None})()
            choice = type("C", (), {"message": msg})()
            usage = type("U", (), {"model_dump": lambda self: {}})()
            return type("R", (), {"choices": [choice], "usage": usage, "model": "glm-5.4"})()

    class FakeClient:
        chat = type("Chat", (), {"completions": FakeCompletions()})()

    with mock.patch.object(glm, "client", FakeClient()):
        glm.understand_image("https://e.com/i.jpg", prompt="hi", reasoning_effort="high")
    assert captured["model"] == "glm-5.4"
    assert captured["extra_body"]["thinking"]["type"] == "enabled"
    assert captured["extra_body"]["thinking"]["clear_thinking"] is False

    print("\u2713 nano-banana-3 (8K), glm-5.4, fal-recast-pro dry-run and adapter validation")


def check_gpt_astra_and_claude_opus_adapters():
    from unittest import mock

    from tryon.api.claude import ClaudeUnderstandAdapter
    from tryon.api.openAI import GPTAstraUnderstandAdapter

    astra = GPTAstraUnderstandAdapter(api_key="test")
    response = mock.Mock()
    response.output_text = "linen blazer"
    response.output = []
    response.model = "gpt-6.3-astra"
    response.usage = None
    with mock.patch.object(astra.client.responses, "create", return_value=response) as create:
        out = astra.understand(
            image="https://example.com/a.png",
            prompt="describe",
            reasoning_effort="medium",
        )
    assert out["text"] == "linen blazer"
    kwargs = create.call_args.kwargs
    assert kwargs["model"] == "gpt-6.3-astra"
    assert kwargs["reasoning"] == {"effort": "medium"}
    content = kwargs["input"][0]["content"]
    assert content[0]["type"] == "input_image" and content[0]["image_url"] == "https://example.com/a.png"
    try:
        astra.understand(prompt="x", persistent_reasoning=True, reasoning_effort="low")
    except ValueError:
        pass
    else:
        raise AssertionError("persistent + effort must be rejected")

    opus = ClaudeUnderstandAdapter(api_key="test", model="claude-opus-5-6")
    block = mock.Mock(type="text", text="silk evening gown")
    message = mock.Mock(content=[block], model="claude-opus-5-6", stop_reason="end_turn", usage=None)
    with mock.patch.object(opus.client.messages, "create", return_value=message) as create:
        out = opus.understand(image="https://example.com/garment.png", prompt="describe", effort="high")
    assert out["text"] == "silk evening gown"
    assert create.call_args.kwargs["model"] == "claude-opus-5-6"
    print("\u2713 gpt-6.3-astra / claude-opus-5-6 adapter shapes")


def check_gemini_38_understand_and_tts():
    import base64
    import json
    from unittest import mock

    cases = [
        (["understand", "--model", "gemini-3.8-flash", "--image", "a.jpg", "b.jpg", "--video", "v.mp4",
          "--audio", "n.mp3", "--pdf", "sheet.pdf", "--prompt", "compare", "--thinking-level", "medium",
          "--max-tokens", "2000"],
         "GeminiUnderstandAdapter", "understand",
         ["'image': ['a.jpg', 'b.jpg']", "'video': ['v.mp4']", "'pdf': ['sheet.pdf']", "'thinking_level': 'medium'", "'model': 'gemini-3.8-flash'"]),
        (["understand", "--model", "gemini-4-argon", "--video", "runway.mp4", "--prompt", "summarise",
          "--video-processing", "agentic", "--thinking-level", "high", "--max-tokens", "131072"],
         "GeminiUnderstandAdapter", "understand",
         ["'model': 'gemini-4-argon'", "'video_processing': 'agentic'", "'max_tokens': 131072"]),
        (["understand", "--model", "gemini-4-argon", "--prompt", "long spec", "--background",
          "--max-tokens", "262144"],
         "GeminiUnderstandAdapter", "understand",
         ["'background': True", "'max_tokens': 262144"]),
        (["tts", "--model", "gemini-3.8-flash-tts", "--text", "Welcome", "--voice", "Puck", "--style", "warm",
          "--audio-format", "audio/l16", "--sample-rate", "16000"],
         "GeminiTTSAdapter", "generate_speech", ["'voice': 'Puck'", "'mime_type': 'audio/l16'", "'sample_rate': 16000", "'model': 'gemini-3.8-flash-tts'"]),
        (["tts", "--model", "gemini-3.8-flash-lite-tts", "--dialogue", "turns.json", "--speaker", "Joe=Puck", "Jane=Kore"],
         "GeminiTTSAdapter", "generate_speech", ["'speakers': ['Joe=Puck', 'Jane=Kore']", "'model': 'gemini-3.8-flash-lite-tts'"]),
    ]
    for argv, cls, method, needles in cases:
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = cli_main([*argv, "--dry-run"])
        printed = buf.getvalue()
        assert code == 0, printed
        assert cls in printed and f".{method}(" in printed, printed
        for needle in needles:
            assert needle in printed, (needle, printed)

    from tryon.api.gemini import GeminiTTSAdapter, GeminiUnderstandAdapter

    # --- TTS: request shape (mocked HTTP) ---
    tts = GeminiTTSAdapter(api_key="test")
    wav = b"RIFF\x00\x00\x00\x00WAVEfmt "
    ok = mock.Mock(status_code=200)
    ok.json.return_value = {"steps": [{"type": "model_output", "content": [{"type": "audio", "data": base64.b64encode(wav).decode()}]}]}
    with mock.patch("tryon.api.gemini.tts.requests.post", return_value=ok) as post:
        assert tts.generate_speech("Have a wonderful day!", voice="Kore", style="cheerful") == wav
    body = post.call_args.kwargs["json"]
    assert post.call_args.args[0].endswith("/v1beta/interactions")
    assert post.call_args.kwargs["headers"]["x-goog-api-key"] == "test"
    assert body["model"] == "gemini-3.8-flash-tts" and body["response_format"] == {"type": "audio"}
    assert body["generation_config"] == {"speech_config": [{"voice": "Kore"}]}
    item = body["input"][0]["content"][0]
    assert item["text"] == "Have a wonderful day!" and item["annotations"] == [{"type": "speech_metadata", "style": "cheerful"}]

    with mock.patch("tryon.api.gemini.tts.requests.post", return_value=ok) as post:
        tts.generate_speech(text=None, dialogue=json.dumps([
            {"speaker": "Joe", "text": "Hi Jane", "style": "cheerful"}, {"speaker": "Jane", "text": "Hey Joe"}]),
            speakers=["Joe=Puck", "Jane=Kore"], mime_type="audio/l16", sample_rate=16000)
    body = post.call_args.kwargs["json"]
    assert body["generation_config"]["speech_config"] == {"speakers": [
        {"speaker": "Joe", "voice": "Puck"}, {"speaker": "Jane", "voice": "Kore"}]}
    assert body["response_format"] == {"type": "audio", "mime_type": "audio/l16", "sample_rate": 16000}
    turns = body["input"][0]["content"]
    assert turns[0]["annotations"][0]["speaker"] == "Joe" and turns[1]["annotations"] == [{"type": "speech_metadata", "speaker": "Jane"}]

    for bad in (
        dict(text="x", voice="NotAVoice"), dict(text=""), dict(text="x", mime_type="audio/mp3"),
        dict(text="x", sample_rate=44100), dict(text="x", speakers=["a=b"]),
        dict(text="x", dialogue=[{"speaker": "A", "text": "t"}], speakers=["A=Puck", "B=Kore"]),
        dict(dialogue=[{"speaker": "A", "text": "t"}], speakers=["A=Puck"]),
        dict(dialogue=[{"speaker": "C", "text": "t"}], speakers=["A=Puck", "B=Kore"]),
        dict(dialogue=[{"speaker": "A", "text": "t"}], speakers=["A=voice_123", "B=Kore"]),
    ):
        try:
            tts.generate_speech(**bad)
        except ValueError:
            pass
        else:
            raise AssertionError(bad)
    err = mock.Mock(status_code=403, text="denied")
    with mock.patch("tryon.api.gemini.tts.requests.post", return_value=err):
        try:
            tts.generate_speech("x")
        except RuntimeError as exc:
            assert "403" in str(exc)
        else:
            raise AssertionError("expected RuntimeError")
    try:
        GeminiTTSAdapter(api_key="test", model="gemini-2.5-flash-preview-tts")
    except ValueError:
        pass
    else:
        raise AssertionError("legacy TTS ids are not registered")

    # --- Understand: parts + config (mocked client) ---
    adapter = GeminiUnderstandAdapter(api_key="test")
    response = mock.Mock(text="a red dress", usage_metadata=None)
    with tempfile.TemporaryDirectory() as tmp:
        img = Path(tmp) / "a.png"
        from PIL import Image as _Image
        _Image.new("RGB", (4, 4)).save(img)
        with mock.patch.object(adapter.client.models, "generate_content", return_value=response) as gen:
            out = adapter.understand(image=str(img), video="https://www.youtube.com/watch?v=abc",
                                     prompt="describe", system="be brief", thinking_level="medium", max_tokens=100)
    kwargs = gen.call_args.kwargs
    assert out["text"] == "a red dress" and kwargs["model"] == "gemini-3.8-flash"
    parts = kwargs["contents"][0].parts
    assert parts[0].inline_data is not None and parts[1].file_data.file_uri.startswith("https://www.youtube.com/")
    assert parts[-1].text == "describe"
    assert kwargs["config"].max_output_tokens == 100 and kwargs["config"].system_instruction == "be brief"
    assert str(kwargs["config"].thinking_config.thinking_level).upper().endswith("MEDIUM")
    for bad in ({"thinking_level": "minimal"}, {"max_tokens": 70000}, {"prompt": ""}):
        try:
            adapter.understand(**bad)
        except ValueError:
            pass
        else:
            raise AssertionError(bad)

    argon = GeminiUnderstandAdapter(api_key="test", model="gemini-4-argon")
    with tempfile.TemporaryDirectory() as tmp2:
        vid = Path(tmp2) / "clip.mp4"
        vid.write_bytes(b"\x00\x00\x00\x18ftypmp42")
        with mock.patch.object(argon.client.models, "generate_content", return_value=response) as gen:
            argon.understand(video=str(vid), prompt="find the logo", video_processing="agentic", max_tokens=131072)
    cfg = gen.call_args.kwargs["config"]
    assert cfg.automatic_continuation is True and cfg.max_output_tokens == 131072
    assert gen.call_args.kwargs["model"] == "gemini-4-argon"
    video_part = gen.call_args.kwargs["contents"][0].parts[0]
    assert str(video_part.media_processing).endswith("AGENTIC")

    interaction = mock.Mock(status="completed", id="int-1", usage=None, steps=[
        mock.Mock(type="model_output", content=[mock.Mock(type="text", text="done")]),
    ])
    with mock.patch.object(argon.client.interactions, "create", return_value=interaction):
        out = argon.understand(prompt="proof", background=True, max_tokens=262144)
    assert out["text"] == "done" and out["interaction_id"] == "int-1"

    for bad in ({"max_tokens": 70000}, {"video_processing": "agentic"}):
        try:
            adapter.understand(prompt="x", **bad)
        except ValueError:
            pass
        else:
            raise AssertionError(bad)
    for bad in (
        {"prompt": "x", "background": True, "max_tokens": 65536},
        {"prompt": "x", "background": True, "image": "x.jpg", "max_tokens": 262144},
    ):
        try:
            argon.understand(**bad)
        except ValueError:
            pass
        else:
            raise AssertionError(bad)
    try:
        argon.understand(max_tokens=2_000_000)
    except ValueError:
        pass
    else:
        raise AssertionError("argon max_tokens cap")
    print("\u2713 gemini-3.8-flash / gemini-4-argon understand + gemini-3.8-flash(-lite)-tts: CLI, shapes, validation")


def check_gemini_embedding_2():
    import io as _io
    from unittest import mock

    import numpy as np
    from PIL import Image

    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = cli_main(["embed", "--model", "gemini-embedding-2", "--text", "linen shirt", "--image", "a.jpg",
                         "--query", "summer top", "--task", "question answering", "--dim", "768",
                         "--aggregate", "--dry-run"])
    printed = buf.getvalue()
    assert code == 0 and "GeminiEmbeddingAdapter" in printed and ".embed(" in printed, printed
    for needle in ("'output_dimensionality': 768", "'aggregate': True", "'task': 'question answering'"):
        assert needle in printed, (needle, printed)

    from tryon.api.gemini import GeminiEmbeddingAdapter
    from tryon.api.gemini.embed import format_text

    assert format_text("q", "search result", "query") == "task: search result | query: q"
    assert format_text("d", "search result", "document") == "title: none | text: d"
    assert format_text("x", "clustering", "document") == "task: clustering | query: x"
    for bad in (("x", "bogus", "query"), ("x", "search result", "bogus")):
        try:
            format_text(*bad)
        except ValueError:
            pass
        else:
            raise AssertionError(bad)

    adapter = GeminiEmbeddingAdapter(api_key="test")
    calls = []

    def fake_embed(model, contents, config=None):
        calls.append((model, contents, config))
        n = 1 if len(contents) and not hasattr(contents[0], "parts") else len(contents)
        rows = [mock.Mock(values=[float(i + 1), 0.0, 2.0]) for i in range(n)]
        return mock.Mock(embeddings=rows)

    img = Image.new("RGB", (8, 8), "red")
    with mock.patch.object(adapter.client.models, "embed_content", side_effect=fake_embed):
        out = adapter.embed(text=["red dress"], image=[img], query="dress", output_dimensionality=768, batch_size=1)
        assert out["model"] == "gemini-embedding-2" and out["kind"] == "dense"
        assert out["embeddings"].shape == (2, 3) and len(out["labels"]) == 2 and len(out["scores"]) == 2
        assert np.allclose(np.linalg.norm(out["embeddings"], axis=1), 1.0)
        # batch_size=1 -> two item calls + one query call
        assert len(calls) == 3 and calls[0][2].output_dimensionality == 768
        sent = calls[0][1][0].parts[0].text
        assert sent == "title: none | text: red dress", sent
        assert calls[2][1][0].parts[0].text == "task: search result | query: dress"

        calls.clear()
        agg = adapter.embed(text="Linen shirt", image=[img], aggregate=True)
        assert agg["embeddings"].shape == (1, 3) and len(calls) == 1
        parts = calls[0][1]
        assert parts[0].text == "Linen shirt", "text must stay unprefixed inside an aggregated multimodal embedding"

    for kwargs in (
        {},
        {"text": "x", "output_dimensionality": 64},
        {"text": "x", "output_dimensionality": 4096},
        {"text": "x", "query": "q", "query_image": img},
        {"image": [img] * 7, "aggregate": True},
        {"pdf": ["a.pdf", "b.pdf"], "aggregate": True},
        {"text": "x", "batch_size": 0},
    ):
        try:
            adapter.embed(**kwargs)
        except ValueError:
            pass
        else:
            raise AssertionError(kwargs)
    try:
        GeminiEmbeddingAdapter._read(__file__, "video")
    except ValueError:
        pass
    else:
        raise AssertionError("unsupported extension must be rejected")
    try:
        GeminiEmbeddingAdapter(api_key="test", model="gemini-embedding-001")
    except ValueError:
        pass
    else:
        raise AssertionError("gemini-embedding-001 is not exposed")
    print("✓ gemini-embedding-2: CLI, task prefixes, per-input vs aggregate, dim/limit validation")


def check_fashn_catalogue_endpoints_and_fashion_embeddings():
    import base64
    import sys
    import types
    from unittest import mock

    import numpy as np
    from PIL import Image as _Image

    cases = [
        (["edit", "--model", "fashn-product-to-model", "--image", "p.jpg", "--prompt", "studio",
          "--face-reference", "f.jpg", "--face-reference-mode", "match_base", "--aspect-ratio", "4:5",
          "--resolution", "2k", "--generation-mode", "balanced", "--num-images", "2"],
         "FashnAdapter", "generate_product_to_model",
         ["'product_image': 'p.jpg'", "'face_reference_mode': 'match_base'", "'resolution': '2k'", "'num_images': 2"]),
        (["generate", "--model", "fashn-model-create", "--prompt", "full body, linen set"],
         "FashnAdapter", "generate_model_create", ["'prompt': 'full body, linen set'"]),
        (["edit", "--model", "fashn-model-swap", "--model-image", "m.jpg", "--prompt", "red hair"],
         "FashnAdapter", "generate_model_swap", ["'model_image': 'm.jpg'"]),
        (["edit", "--model", "fashn-face-to-model", "--face-image", "h.jpg", "--aspect-ratio", "2:3"],
         "FashnAdapter", "generate_face_to_model", ["'face_image': 'h.jpg'"]),
        (["edit", "--model", "fashn-reframe", "--image", "a.jpg", "--aspect-ratio", "16:9"],
         "FashnAdapter", "generate_reframe", ["'aspect_ratio': '16:9'"]),
        (["edit", "--model", "fashn-edit", "--image", "a.jpg", "--prompt", "side view", "--mask", "m.png"],
         "FashnAdapter", "generate_image_edit", ["'mask': 'm.png'"]),
        (["video-generate", "--model", "fashn-image-to-video", "--image", "a.jpg", "--duration", "10", "--resolution", "720p"],
         "FashnAdapter", "generate_image_to_video", ["'duration': 10", "'resolution': '720p'"]),
        (["bg-remove", "--model", "fashn-bg-remove", "--image", "a.jpg"],
         "FashnAdapter", "remove_background", ["'image': 'a.jpg'"]),
        (["embed", "--model", "marqo-fashionsiglip", "--image", "a.jpg", "b.jpg", "--query-image", "c.jpg"],
         "FashionOpenCLIPAdapter", "embed", ["'variant': 'marqo-fashionsiglip'", "'query_image': 'c.jpg'"]),
        (["embed", "--model", "moda-fashion-distilled", "--image", "a.jpg"],
         "FashionOpenCLIPAdapter", "embed", ["'variant': 'moda-fashion-distilled'"]),
        (["embed", "--model", "moda-pro-lite", "--text", "black boots", "--query", "ankle boots"],
         "FashionOpenCLIPAdapter", "embed", ["'variant': 'moda-pro-lite'", "'query': 'ankle boots'"]),
        (["embed", "--model", "zooclaw-fashionsiglip2", "--text", "black boots", "--image", "a.jpg"],
         "ZooClawFashionSigLIP2Adapter", "embed", ["'text': ['black boots']"]),
    ]
    for argv, cls, method, needles in cases:
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = cli_main([*argv, "--dry-run"])
        printed = buf.getvalue()
        assert code == 0, printed
        assert cls in printed and f".{method}(" in printed, printed
        for needle in needles:
            assert needle in printed, (needle, printed)

    # ---- FASHN adapter: payload shape, polling, decoding, validation (mocked HTTP) ----
    from tryon.api.fashn import FashnAdapter

    png = io.BytesIO()
    _Image.new("RGB", (6, 6), "red").save(png, format="PNG")
    data_uri = "data:image/png;base64," + base64.b64encode(png.getvalue()).decode()
    adapter = FashnAdapter(api_key="test")

    def run_response():
        r = mock.Mock(status_code=200)
        r.raise_for_status = lambda: None
        r.json.return_value = {"id": "pred-1", "error": None}
        return r

    def status_response(output):
        r = mock.Mock(status_code=200, headers={})
        r.raise_for_status = lambda: None
        r.json.return_value = {"id": "pred-1", "status": "completed", "output": output, "error": None}
        return r

    with mock.patch("tryon.api.fashn.adapter.requests.post", return_value=run_response()) as post, \
         mock.patch("tryon.api.vton.fashn.requests.get", return_value=status_response([data_uri, data_uri])):
        imgs = adapter.generate_product_to_model(
            "https://e.com/p.jpg", prompt="studio", face_reference="https://e.com/f.jpg",
            face_reference_mode="match_base", aspect_ratio="4:5", resolution="2k",
            generation_mode="balanced", num_images=2, seed=7)
    body = post.call_args.kwargs["json"]
    assert post.call_args.args[0].endswith("/v1/run") and post.call_args.kwargs["headers"]["Authorization"] == "Bearer test"
    assert body["model_name"] == "product-to-model"
    inp = body["inputs"]
    assert inp["product_image"] == "https://e.com/p.jpg" and inp["face_reference_mode"] == "match_base"
    assert inp["resolution"] == "2k" and inp["generation_mode"] == "balanced" and inp["num_images"] == 2 and inp["seed"] == 7
    assert inp["return_base64"] is True and inp["aspect_ratio"] == "4:5" and len(imgs) == 2 and imgs[0].size == (6, 6)

    def get_router(url, **kwargs):  # one requests.get for both the status poll and the CDN download
        if "/v1/status/" in url:
            return status_response(["https://cdn.fashn.ai/x/output_0.mp4"])
        return mock.Mock(content=b"mp4bytes", raise_for_status=lambda: None)

    with mock.patch("tryon.api.fashn.adapter.requests.post", return_value=run_response()) as post, \
         mock.patch("requests.get", side_effect=get_router):
        video = adapter.generate_image_to_video("https://e.com/a.jpg", duration=10, resolution="720p", end_image="https://e.com/b.jpg")
    assert video == b"mp4bytes"
    vin = post.call_args.kwargs["json"]
    assert vin["model_name"] == "image-to-video" and vin["inputs"]["duration"] == 10 and vin["inputs"]["end_image"] == "https://e.com/b.jpg"

    with mock.patch("tryon.api.fashn.adapter.requests.post", return_value=run_response()) as post, \
         mock.patch("tryon.api.vton.fashn.requests.get", return_value=status_response([data_uri])):
        adapter.generate_reframe("https://e.com/a.jpg", "16:9")
        adapter.remove_background("https://e.com/a.jpg")
        adapter.generate_model_create("woman in linen", face_reference="https://e.com/f.jpg")
    names = [c.kwargs["json"]["model_name"] for c in post.call_args_list]
    assert names == ["reframe", "background-remove", "model-create"], names

    for call, args in (
        (adapter.generate_product_to_model, dict(product_image="x", resolution="8k")),
        (adapter.generate_product_to_model, dict(product_image="x", num_images=5)),
        (adapter.generate_product_to_model, dict(product_image="x", face_reference_mode="match_base")),
        (adapter.generate_product_to_model, dict(product_image="x", aspect_ratio="21:9")),
        (adapter.generate_face_to_model, dict(face_image="x", aspect_ratio="16:9")),
        (adapter.generate_reframe, dict(image="x", aspect_ratio="7:3")),
        (adapter.generate_image_to_video, dict(image="x", duration=7)),
        (adapter.generate_image_to_video, dict(image="x", resolution="4k")),
        (adapter.generate_model_create, dict(prompt="  ")),
        (adapter.generate_image_edit, dict(image="x", prompt="")),
    ):
        try:
            call(**args)
        except ValueError:
            pass
        else:
            raise AssertionError((call.__name__, args))
    try:
        adapter.generate()
    except NotImplementedError:
        pass
    else:
        raise AssertionError("inherited try-on entry point must be blocked")

    # ---- Fashion embeddings with stubbed open_clip / transformers (real torch) ----
    import torch

    class FakeClip(torch.nn.Module):
        def encode_image(self, x):
            return torch.stack([x.mean(dim=(1, 2, 3)), x.std(dim=(1, 2, 3)) + 1, torch.ones(x.shape[0])], dim=1)

        def encode_text(self, tokens):
            return torch.stack([tokens.float().mean(dim=1), tokens.float().std(dim=1) + 1, torch.ones(tokens.shape[0])], dim=1)

    fake_oc = types.ModuleType("open_clip")
    loaded = []

    def create(hub):
        loaded.append(hub)
        return FakeClip(), None, lambda im: torch.tensor(np.asarray(im.resize((4, 4)), dtype="float32")).permute(2, 0, 1) / 255.0

    fake_oc.create_model_and_transforms = create
    fake_oc.get_tokenizer = lambda hub: (lambda texts: torch.tensor([[float(len(t)), float(ord(t[0]))] for t in texts]))
    with tempfile.TemporaryDirectory() as tmp, mock.patch.dict(sys.modules, {"open_clip": fake_oc}):
        from tryon.models.fashion_embed import FashionOpenCLIPAdapter

        a = Path(tmp) / "a.png"
        b = Path(tmp) / "b.png"
        _Image.new("RGB", (8, 8), "red").save(a)
        _Image.new("RGB", (8, 8), "blue").save(b)
        marqo = FashionOpenCLIPAdapter(variant="marqo-fashionsiglip", device="cpu")
        out = marqo.embed(text=["black boots"], image=[str(a), str(b)], query="ankle boots")
        assert loaded[-1] == "hf-hub:Marqo/marqo-fashionSigLIP"
        assert out["embeddings"].shape == (3, 3) and out["kind"] == "dense" and len(out["scores"]) == 3
        assert np.allclose(np.linalg.norm(out["embeddings"], axis=1), 1.0, atol=1e-5)
        out2 = marqo.embed(image=[str(a), str(b)], query_image=str(a))
        assert abs(out2["scores"][0] - 1.0) < 1e-5  # an image is most similar to itself

        moda = FashionOpenCLIPAdapter(variant="moda-fashion-distilled", device="cpu")
        assert moda.embed(image=[str(a)])["embeddings"].shape == (1, 3)
        assert loaded[-1] == "hf-hub:HopitAI/moda-fashion-distilled"
        for bad in (dict(text=["boots"]), dict(image=[str(a)], query="boots")):
            try:
                moda.embed(**bad)
            except ValueError as exc:
                assert "image-only" in str(exc)
            else:
                raise AssertionError(bad)
        for bad in (dict(), dict(image=[str(a)], query="x", query_image=str(a))):
            try:
                marqo.embed(**bad)
            except ValueError:
                pass
            else:
                raise AssertionError(bad)
    try:
        FashionOpenCLIPAdapter(variant="fashionclip-9000")
    except ValueError:
        pass
    else:
        raise AssertionError("unknown variant must be rejected")

    import transformers

    class FakeProcessor:
        def __call__(self, text=None, images=None, **kw):
            assert text is None or (kw.get("padding") == "max_length" and kw.get("max_length") == 64)
            n = len(text) if text is not None else len(images)
            return types.SimpleNamespace(to=lambda d: {"n": torch.tensor([float(n)])})

    class FakeSig(torch.nn.Module):
        def get_text_features(self, n):
            return torch.ones(int(n.item()), 4)

        def get_image_features(self, n):
            return torch.arange(1, 5).float().repeat(int(n.item()), 1)

    with tempfile.TemporaryDirectory() as tmp, \
         mock.patch.object(transformers.AutoProcessor, "from_pretrained", return_value=FakeProcessor()), \
         mock.patch.object(transformers.AutoModel, "from_pretrained", return_value=FakeSig()):
        from tryon.models.fashion_embed import ZooClawFashionSigLIP2Adapter

        img = Path(tmp) / "a.png"
        _Image.new("RGB", (8, 8)).save(img)
        zoo = ZooClawFashionSigLIP2Adapter(device="cpu")
        out = zoo.embed(text=["a", "b"], image=[str(img)], query="q")
        assert out["embeddings"].shape == (3, 4) and len(out["scores"]) == 3 and out["model"] == "srpone/zooclaw-fashionsiglip2"
    print("\u2713 FASHN catalogue endpoints (payloads, polling, validation) and fashion embeddings (open_clip / SigLIP2)")


def check_fashion_florence_and_extract_outfit():
    import sys
    import types
    from unittest import mock

    import torch
    import transformers
    from PIL import Image as _Image

    cases = [
        (["understand", "--model", "fashion-florence", "--image", "a.jpg", "b.jpg", "--num-beams", "2"],
         "FashionFlorenceAdapter", "understand", ["'image': ['a.jpg', 'b.jpg']", "'num_beams': 2"]),
        (["edit", "--model", "qie-2511-extract-outfit", "--image", "look.jpg", "--seed", "3", "--no-cpu-offload"],
         "ExtractOutfitAdapter", "extract_outfit",
         ["'image': 'look.jpg'", "Extract the clothing and create a flat mockup.", "'cpu_offload': False", "'seed': 3"]),
    ]
    for argv, cls, method, needles in cases:
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = cli_main([*argv, "--dry-run"])
        printed = buf.getvalue()
        assert code == 0, printed
        assert cls in printed and f".{method}(" in printed, printed
        for needle in needles:
            assert needle in printed, (needle, printed)

    # ---- Fashion Florence: JSON parsing + generate flow with a stubbed model ----
    from tryon.models.fashion_florence import FashionFlorenceAdapter
    from tryon.models.fashion_florence.adapter import DEFAULT_PROMPT, parse_tags

    good = {"category": "dress", "primary_color": "navy blue", "material": "cotton", "style_tags": ["casual"]}
    assert parse_tags(json.dumps(good)) == good
    assert parse_tags("Result: " + json.dumps(good) + " done") == good
    assert parse_tags("no json here") is None and parse_tags("[1, 2]") is None

    calls = []

    class FakeBatch(dict):
        def to(self, *args):
            calls.append(("to", args))
            return self

    class FakeProcessor:
        def __call__(self, text, images, return_tensors):
            calls.append(("proc", text, images.size))
            return FakeBatch(input_ids=torch.zeros(1, 3, dtype=torch.long), pixel_values=torch.zeros(1, 3, 4, 4))

        def batch_decode(self, ids, skip_special_tokens):
            return [json.dumps(good)]

    class FakeModel(torch.nn.Module):
        def generate(self, input_ids, pixel_values, max_new_tokens, num_beams):
            calls.append(("gen", max_new_tokens, num_beams))
            return torch.zeros(1, 2, dtype=torch.long)

    with tempfile.TemporaryDirectory() as tmp, \
         mock.patch.object(transformers.AutoModelForCausalLM, "from_pretrained", return_value=FakeModel()) as load_model, \
         mock.patch.object(transformers.AutoProcessor, "from_pretrained", return_value=FakeProcessor()):
        img = Path(tmp) / "a.png"
        _Image.new("RGB", (8, 8)).save(img)
        adapter = FashionFlorenceAdapter(device="cpu")
        out = adapter.understand(str(img))
        assert out["tags"] == good and out["model"] == "anushreeberlia/fashion-florence" and "results" not in out
        assert load_model.call_args.kwargs["trust_remote_code"] is True
        assert ("proc", DEFAULT_PROMPT, (8, 8)) in calls and ("gen", 256, 3) in calls
        many = adapter.understand([str(img), str(img)], max_new_tokens=64, num_beams=1)
        assert len(many["results"]) == 2 and many["results"][0]["tags"] == good and ("gen", 64, 1) in calls
        for bad in (dict(image=[]), dict(image=str(img), max_new_tokens=0), dict(image=str(img), num_beams=0)):
            try:
                adapter.understand(**bad)
            except ValueError:
                pass
            else:
                raise AssertionError(bad)

    # ---- Extract-Outfit: LoRA is attached once, before offload, with the trigger prompt ----
    from tryon.models.extract_outfit import ExtractOutfitAdapter
    from tryon.models.extract_outfit.adapter import TRIGGER_PROMPT

    events = []

    class FakePipe:
        def load_lora_weights(self, lora_id):
            events.append(("lora", lora_id))

        def enable_model_cpu_offload(self):
            events.append(("offload",))

        def to(self, device):
            events.append(("to", device))

        def __call__(self, **kwargs):
            events.append(("call", kwargs))
            return types.SimpleNamespace(images=[_Image.new("RGB", (4, 4))] * kwargs["num_images_per_prompt"])

    class FakePipeline:
        @staticmethod
        def from_pretrained(model_id, torch_dtype):
            events.append(("base", model_id))
            return FakePipe()

    fake_diffusers = types.ModuleType("diffusers")
    fake_diffusers.QwenImageEditPlusPipeline = FakePipeline
    with mock.patch.dict(sys.modules, {"diffusers": fake_diffusers}):
        adapter = ExtractOutfitAdapter(device="cuda")
        assert adapter.lora_id == "prithivMLmods/QIE-2511-Extract-Outfit"
        imgs = adapter.extract_outfit(_Image.new("RGB", (8, 8)), seed=5, num_images=2)
        adapter.extract_outfit(_Image.new("RGB", (8, 8)))
    kinds = [e[0] for e in events]
    assert events[0] == ("base", "Qwen/Qwen-Image-Edit-2511") and events[1] == ("lora", "prithivMLmods/QIE-2511-Extract-Outfit")
    assert kinds[:3] == ["base", "lora", "offload"] and kinds.count("lora") == 1 and kinds.count("base") == 1
    call = next(e for e in events if e[0] == "call")[1]
    assert call["prompt"] == TRIGGER_PROMPT and len(imgs) == 2 and call["num_images_per_prompt"] == 2
    for bad in (dict(image=None), dict(image=[_Image.new("RGB", (4, 4))]), dict(image=_Image.new("RGB", (4, 4)), prompt=" ")):
        try:
            adapter.extract_outfit(**bad)
        except ValueError:
            pass
        else:
            raise AssertionError(bad)

    class NoPeftPipe(FakePipe):
        def load_lora_weights(self, lora_id):
            raise ImportError("PEFT backend is required")

    class NoPeftPipeline:
        @staticmethod
        def from_pretrained(model_id, torch_dtype):
            return NoPeftPipe()

    fake_diffusers.QwenImageEditPlusPipeline = NoPeftPipeline
    with mock.patch.dict(sys.modules, {"diffusers": fake_diffusers}):
        try:
            ExtractOutfitAdapter(device="cuda").extract_outfit(_Image.new("RGB", (4, 4)))
        except ImportError as exc:
            assert "peft" in str(exc)
        else:
            raise AssertionError("missing peft must raise a clear error")
    print("\u2713 fashion-florence (JSON tags) and qie-2511-extract-outfit (LoRA on Edit-2511) resolve and validate")


def check_klein_tryon_and_tryon_safety():
    import sys
    import types
    from unittest import mock

    import numpy as np
    import torch
    from PIL import Image as _Image
    from safetensors.torch import save_file

    cases = [
        (["vton", "--model", "klein-4b-tryon", "--person-image", "p.png", "--top-image", "t.png",
          "--bottom-image", "b.png", "--mask-image", "m.png", "--steps", "6", "--seed", "2"],
         "Klein4BTryOnAdapter", "generate_and_decode",
         ["'person': 'p.png'", "'top': 't.png'", "'bottom': 'b.png'", "'mask': 'm.png'", "'num_inference_steps': 6"]),
        (["vton", "--model", "klein-4b-tryon", "--person-image", "p.png", "--dress-image", "d.png", "--no-cpu-offload"],
         "Klein4BTryOnAdapter", "generate_and_decode", ["'dress': 'd.png'", "'cpu_offload': False"]),
        (["measure", "--model", "clad-body-photo", "--photo", "data/model-1.jpg", "--height-cm", "170"],
         "CladBodyApiAdapter", "measure_from_photo", ["'height_cm': 170", "'max_wait_time': 300"]),
        (["measure", "--model", "clad-body-questionnaire",
          "--height-cm", "168", "--mass-kg", "62", "--gender", "female",
          "--body-shape", "hourglass", "--belly", "2", "--build", "2"],
         "CladBodyApiAdapter", "measure_from_questionnaire", None),
        (["measure", "--model", "clad-body-local", "--params", "params/anny.json", "--preset", "core"],
         "CladBodyLocalAdapter", "measure", ["'preset': 'core'", "'body_backend': 'anny'"]),
        (["classify", "--model", "tryon-safety-classifier", "--image", "a.jpg", "b.jpg",
          "--adult-threshold", "0.2", "--variant", "frozen"],
         "TryOnSafetyAdapter", "classify", ["'image': ['a.jpg', 'b.jpg']", "'adult_threshold': 0.2", "'variant': 'frozen'", "'revision': 'v1.0'"]),
    ]
    for argv, cls, method, needles in cases:
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = cli_main([*argv, "--dry-run"])
        printed = buf.getvalue()
        assert code == 0, printed
        assert cls in printed and f".{method}(" in printed, printed
        for needle in needles:
            assert needle in printed, (needle, printed)

    # ---- klein try-on: reference order, dress duplication, grey masking, size snapping, LoRA-before-offload ----
    from tryon.models.klein_tryon import Klein4BTryOnAdapter
    from tryon.models.klein_tryon.adapter import TRYON_PROMPT, apply_agnostic_mask, output_size

    person = _Image.new("RGB", (400, 600), (200, 10, 10))
    mask = _Image.new("L", (400, 600), 0)
    mask.paste(255, (100, 100, 300, 400))
    agnostic = apply_agnostic_mask(person, mask)
    assert agnostic.getpixel((200, 200)) == (128, 128, 128) and agnostic.getpixel((10, 10)) == (200, 10, 10)
    assert output_size(_Image.new("RGB", (1500, 2000)), None, None) == (1024, 768)  # long side capped at 1024
    assert output_size(_Image.new("RGB", (400, 600)), None, None) == (608, 400)     # never upscales; multiples of 16
    assert output_size(_Image.new("RGB", (400, 600)), 1010, 500) == (1008, 496)     # explicit sizes are snapped

    events = []

    class FakePipe:
        def load_lora_weights(self, lora_id, weight_name=None):
            events.append(("lora", lora_id, weight_name))

        def enable_model_cpu_offload(self):
            events.append(("offload",))

        def to(self, device):
            events.append(("to", device))

        def __call__(self, **kw):
            events.append(("call", kw))
            return types.SimpleNamespace(images=[_Image.new("RGB", (8, 8))] * kw["num_images_per_prompt"])

    class FakePipeline:
        @staticmethod
        def from_pretrained(model_id, torch_dtype):
            events.append(("base", model_id))
            return FakePipe()

    fake_diffusers = types.ModuleType("diffusers")
    fake_diffusers.Flux2KleinPipeline = FakePipeline
    top = _Image.new("RGB", (50, 50), (1, 1, 1))
    bottom = _Image.new("RGB", (50, 50), (2, 2, 2))
    dress = _Image.new("RGB", (50, 50), (3, 3, 3))
    with mock.patch.dict(sys.modules, {"diffusers": fake_diffusers}):
        adapter = Klein4BTryOnAdapter(device="cuda")
        imgs = adapter.generate_and_decode(person, top=top, bottom=bottom, mask=mask, seed=5, num_images=2)
        adapter.generate_and_decode(person, dress=dress)
    kinds = [e[0] for e in events]
    assert events[0] == ("base", "black-forest-labs/FLUX.2-klein-4B")
    assert events[1] == ("lora", "xocialize/tryon-FLUX.2-klein-4B-lora", "tryon-klein-4b.safetensors")
    assert kinds[:3] == ["base", "lora", "offload"] and kinds.count("base") == 1 and len(imgs) == 2
    calls = [e[1] for e in events if e[0] == "call"]
    first, second = calls
    assert first["prompt"] == TRYON_PROMPT and first["num_inference_steps"] == 4 and first["guidance_scale"] == 1.0
    assert (first["height"], first["width"]) == (608, 400)
    assert first["image"][0].getpixel((200, 200)) == (128, 128, 128)               # person was greyed by the mask
    assert [im.getpixel((0, 0)) for im in first["image"][1:]] == [(1, 1, 1), (2, 2, 2)]  # order: person, top, bottom
    assert [im.getpixel((0, 0)) for im in second["image"][1:]] == [(3, 3, 3), (3, 3, 3)]  # dress fills both slots
    for bad in (
        dict(person=None, top=top, bottom=bottom),
        dict(person=person, top=top),
        dict(person=person, bottom=bottom),
        dict(person=person, top=top, bottom=bottom, dress=dress),
        dict(person=person, dress=dress, prompt="Dress the person"),
        dict(person=person, dress=dress, prompt=" "),
        dict(person=person, dress=dress, num_inference_steps=0),
    ):
        try:
            adapter.generate_and_decode(**bad)
        except ValueError:
            pass
        else:
            raise AssertionError(bad)
    for bad_init in (dict(dtype="int8"),):
        try:
            Klein4BTryOnAdapter(device="cuda", **bad_init)
        except ValueError:
            pass
        else:
            raise AssertionError(bad_init)

    class NoPeftPipe(FakePipe):
        def load_lora_weights(self, lora_id, weight_name=None):
            raise ImportError("PEFT backend is required")

    class NoPeftPipeline:
        @staticmethod
        def from_pretrained(model_id, torch_dtype):
            return NoPeftPipe()

    fake_diffusers.Flux2KleinPipeline = NoPeftPipeline
    with mock.patch.dict(sys.modules, {"diffusers": fake_diffusers}):
        try:
            Klein4BTryOnAdapter(device="cuda").generate_and_decode(person, dress=dress)
        except ImportError as exc:
            assert "peft" in str(exc)
        else:
            raise AssertionError("missing peft must raise a clear error")

    # ---- safety classifier: real safetensors in a local folder + stubbed open_clip tower ----
    from tryon.models.tryon_safety import TryOnSafetyAdapter

    labels = {"safety": ["ok", "revealing", "lingerie", "adult"], "subject": ["human_clothing", "pet", "not_clothing"],
              "swim": ["not_swimwear", "regular", "near_micro", "micro"], "rave": ["no", "yes"]}
    config = {
        "open_clip_name": "hf-hub:fake/model", "default_variant": "finetuned", "heads": labels,
        "variants": {
            "finetuned": {"subfolder": None, "embedding_scale": 10.0, "adult_threshold": 0.3},
            "frozen": {"subfolder": "frozen", "adult_threshold": 0.3},
        },
    }

    def head_state(in_dim, adult_bias):
        state = {}
        for name, labs in labels.items():
            n = len(labs)
            bias = torch.zeros(n)
            if name == "safety":
                bias[3] = adult_bias
            if name == "swim":
                bias[3] = 5.0
            if name == "rave":
                bias[1] = 5.0
            state[f"heads.{name}.weight"] = torch.zeros(n, in_dim)
            state[f"heads.{name}.bias"] = bias
        return state

    def make_dir(root, adult_bias):
        fine = head_state(4, adult_bias)
        fine["visual.1.weight"] = torch.eye(4, 48)
        fine["visual.1.bias"] = torch.zeros(4)
        save_file(fine, str(root / "model.safetensors"))
        (root / "frozen").mkdir(exist_ok=True)
        save_file(head_state(8, adult_bias), str(root / "frozen" / "model.safetensors"))
        (root / "config.json").write_text(json.dumps(config))

    class FakeModel:
        def __init__(self):
            self.visual = torch.nn.Sequential(torch.nn.Flatten(), torch.nn.Linear(48, 4))

    fake_oc = types.ModuleType("open_clip")
    fake_oc.create_model_and_transforms = lambda name: (
        FakeModel(), None, lambda im: torch.tensor(np.asarray(im.resize((4, 4)), dtype="float32")).permute(2, 0, 1) / 255.0)
    with tempfile.TemporaryDirectory() as tmp, mock.patch.dict(sys.modules, {"open_clip": fake_oc}):
        root = Path(tmp)
        make_dir(root, adult_bias=5.0)
        a = root / "a.png"
        _Image.new("RGB", (8, 8), "red").save(a)
        clf = TryOnSafetyAdapter(model_id=str(root), variant="finetuned", device="cpu")
        out = clf.classify([str(a), str(a)])
        assert out["level"] == "adult" and out["blocked"] is True and out["n_images"] == 2
        assert out["subject"] == "human_clothing" and out["swimwear"] == "micro" and out["ravewear"] is True
        assert abs(sum(out["probs"].values()) - 1.0) < 1e-5 and out["adult_threshold"] == 0.3
        assert clf.classify(str(a), adult_threshold=1.0)["blocked"] is False  # threshold override
        frozen = TryOnSafetyAdapter(model_id=str(root), variant="frozen", device="cpu").classify([str(a)])
        assert frozen["variant"] == "frozen" and frozen["level"] == "adult"
        make_dir(root, adult_bias=-5.0)
        safe = TryOnSafetyAdapter(model_id=str(root), device="cpu").classify([str(a)])
        assert safe["level"] != "adult" and safe["blocked"] is False
        for bad in (dict(image=[]), dict(image=[None]), dict(image=[str(a)], adult_threshold=1.5)):
            try:
                clf.classify(**bad)
            except ValueError:
                pass
            else:
                raise AssertionError(bad)
        try:
            TryOnSafetyAdapter(model_id=str(root), variant="medium")
        except ValueError:
            pass
        else:
            raise AssertionError("unknown variant must be rejected")
        # Hub downloads are pinned to a revision and fetch only config + safetensors (no remote code)
        calls = []
        fake_hub = types.ModuleType("huggingface_hub")
        fake_hub.hf_hub_download = lambda repo, name, subfolder=None, revision=None: calls.append((repo, name, subfolder, revision)) or str(root / (subfolder or "") / name)
        with mock.patch.dict(sys.modules, {"huggingface_hub": fake_hub}):
            TryOnSafetyAdapter(device="cpu").classify([str(a)])
        assert calls[0] == ("Genlook/tryon-safety-classifier", "config.json", None, "v1.0")
        assert {c[1] for c in calls} == {"config.json", "model.safetensors"}
    print("\u2713 klein-4b-tryon (reference order, masking, LoRA order) and tryon-safety-classifier (heads, threshold, pinned download)")


def check_muse_image_requires_prompt():
    from tryon.api.muse import MuseImageAdapter

    adapter = MuseImageAdapter(api_key="fake-key-for-validation-test")
    try:
        adapter.generate_text_to_image(prompt="")
    except ValueError as e:
        assert "prompt" in str(e)
    else:
        raise AssertionError("expected ValueError when Muse Image prompt is empty")

    try:
        adapter.generate_virtual_tryon(person="data/model-1.jpg", garment=None)
    except (ValueError, TypeError) as e:
        assert "Garment" in str(e) or "garment" in str(e) or "required" in str(e).lower()
    else:
        raise AssertionError("expected error when Muse Image try-on garment is missing")
    print("\u2713 MuseImageAdapter rejects empty prompt and missing try-on garment")


def check_kimi_k26_real_call():
    if not os.getenv("MOONSHOT_API_KEY"):
        print("\u26a0 skipping real API test: MOONSHOT_API_KEY not set")
        return

    with tempfile.TemporaryDirectory() as tmp:
        output_dir = os.path.join(tmp, "cli_out")
        code = cli_main([
            "understand", "--model", "kimi-k2.6",
            "--image", os.path.join(REPO_ROOT, "data", "model-1.jpg"),
            "--prompt", "Describe the outfit worn in this image in one sentence.",
            "-o", output_dir,
        ])
        assert code == 0
        saved = [f for f in os.listdir(output_dir) if f.endswith(".json")]
        assert saved, "expected a saved understand result"
        print(f"\u2713 real Kimi K2.6 API call via CLI succeeded, saved {saved[0]}")


def check_new_media_models_dry_runs():
    cases = [
        (["generate", "--model", "seedream", "--prompt", "editorial fashion still"],
         "SeedreamAdapter", "generate_text_to_image"),
        (["generate", "--model", "ideogram", "--prompt", "poster with crisp type"],
         "IdeogramAdapter", "generate_text_to_image"),
        (["generate", "--model", "grok-imagine-image", "--prompt", "studio product shot"],
         "GrokImagineImageAdapter", "generate_text_to_image"),
        (["generate", "--model", "flux3-image", "--prompt", "editorial fashion still",
          "--resolution", "2k", "--aspect-ratio", "3:4"],
         "Flux3ImageAdapter", "generate_text_to_image"),
        (["edit", "--model", "flux3-image", "--prompt", "change jacket color",
          "--image", "data/model-1.jpg", "--no-grounding"],
         "Flux3ImageAdapter", "generate_image_edit"),
        (["generate", "--model", "flux3-1-image", "--prompt", "editorial fashion still",
          "--resolution", "2k", "--generation-mode", "fast", "--grounding", "auto"],
         "Flux31ImageAdapter", "generate_text_to_image"),
        (["edit", "--model", "flux3-1-image", "--prompt", "change jacket color",
          "--image", "data/model-1.jpg", "--generation-mode", "quality"],
         "Flux31ImageAdapter", "generate_image_edit"),
        (["generate", "--model", "flux3-image-klein", "--prompt", "editorial fashion still",
          "--resolution", "1k", "--aspect-ratio", "3:4", "--seed", "42"],
         "Flux3ImageKleinAdapter", "generate_text_to_image"),
        (["edit", "--model", "flux3-image-klein", "--prompt", "change jacket color",
          "--image", "data/model-1.jpg", "--steps", "12"],
         "Flux3ImageKleinAdapter", "generate_image_edit"),
        (["generate", "--model", "flux3-image-klein-local", "--prompt", "editorial still",
          "--seed", "0"],
         "Flux3ImageKleinLocalAdapter", "generate_text_to_image"),
        (["edit", "--model", "flux3-image-klein-local", "--prompt", "change jacket",
          "--image", "data/model-1.jpg"],
         "Flux3ImageKleinLocalAdapter", "generate_image_edit"),
        (["video-generate", "--model", "flux3-video", "--prompt", "runway walk",
          "--duration", "8", "--resolution", "fhd"],
         "Flux3VideoAdapter", "generate_text_to_video"),
        (["video-generate", "--model", "flux3-video", "--prompt", "turn slowly",
          "--image", "data/model-1.jpg", "--end-image", "data/model-2.jpg"],
         "Flux3VideoAdapter", "generate_image_to_video"),
        (["video-generate", "--model", "flux3-video", "--prompt", "continue scene",
          "--video", "outputs/clip.mp4"],
         "Flux3VideoAdapter", "generate_text_to_video"),
        (["video-generate", "--model", "flux3-max", "--prompt", "runway walk",
          "--duration", "10", "--resolution", "fhd"],
         "Flux3MaxVideoAdapter", "generate_text_to_video"),
        (["video-generate", "--model", "flux3-max", "--prompt", "turn slowly",
          "--image", "data/model-1.jpg"],
         "Flux3MaxVideoAdapter", "generate_image_to_video"),
        (["generate-3d", "--model", "trellis", "--prompt", "red handbag on pedestal"],
         "TrellisMeshAdapter", "generate_text_to_3d"),
        (["generate-3d", "--model", "trellis", "--prompt", "shoe", "--image", "data/model-1.jpg"],
         "TrellisMeshAdapter", "generate_image_to_3d"),
        (["generate", "--model", "sana-sprint", "--prompt", "editorial still", "--steps", "2"],
         "SanaSprintAdapter", "generate_text_to_image"),
        (["audio-to-video", "--model", "nvidia-lipsync", "--video", "clip.mp4", "--audio", "line.wav"],
         "LipSyncAdapter", "generate_audio_to_video"),
        (["generate", "--model", "muse-image", "--prompt", "editorial fashion still"],
         "MuseImageAdapter", "generate_text_to_image"),
        (["edit", "--model", "muse-image", "--prompt", "swap outfit",
          "--images", "data/model-1.jpg"],
         "MuseImageAdapter", "generate_image_edit"),
        (["generate", "--model", "minimax-h3-image", "--prompt", "editorial still",
          "--model-version", "h3-image-highspeed", "--area", "2K"],
         "MiniMaxH3ImageAdapter", "generate_text_to_image"),
        (["edit", "--model", "minimax-h3-image", "--prompt", "swap jacket",
          "--images", "data/model-1.jpg"],
         "MiniMaxH3ImageAdapter", "generate_image_edit"),
        (["generate", "--model", "minimax-h3-image-local", "--prompt", "still life", "--seed", "0"],
         "MiniMaxH3ImageLocalAdapter", "generate_text_to_image"),
        (["edit", "--model", "minimax-h3-image-local", "--prompt", "remove bag",
          "--images", "data/model-1.jpg"],
         "MiniMaxH3ImageLocalAdapter", "generate_image_edit"),
        (["vton", "--model", "muse-image",
          "--person-image", "data/model-1.jpg", "--garment-image", "data/garment.png"],
         "MuseImageAdapter", "generate_virtual_tryon"),
        (["edit", "--model", "seedream", "--prompt", "swap outfit",
          "--images", "data/model-1.jpg"],
         "SeedreamAdapter", "generate_image_edit"),
        (["video-generate", "--model", "seedance", "--prompt", "runway walk"],
         "SeedanceAdapter", "generate_text_to_video"),
        (["video-generate", "--model", "seedance", "--prompt", "animate",
          "--image", "data/model-1.jpg"],
         "SeedanceAdapter", "generate_image_to_video"),
        (["video-generate", "--model", "magi-2-preview", "--prompt", "runway with ambient music",
          "--duration", "8", "--no-audio"],
         "Magi2PreviewAdapter", "generate_text_to_video"),
        (["video-generate", "--model", "magi-2-preview", "--prompt", "animate look",
          "--image", "data/model-1.jpg", "--enhance-prompt"],
         "Magi2PreviewAdapter", "generate_image_to_video"),
        (["video-generate", "--model", "luma-ray-3.2", "--prompt", "dolly through atelier"],
         "LumaRay32Adapter", "generate_text_to_video"),
        (["video-generate", "--model", "kling-v3", "--prompt", "slow pan fashion"],
         "KlingVideoAdapter", "generate_text_to_video"),
        (["video-generate", "--model", "kling-v3-omni", "--prompt", "multi-shot lookbook"],
         "KlingVideoAdapter", "generate_text_to_video"),
        (["video-generate", "--model", "kling-v2-5-turbo", "--prompt", "quick preview"],
         "KlingVideoAdapter", "generate_text_to_video"),
        (["video-generate", "--model", "kling-v4", "--prompt", "long take",
          "--duration", "10", "--resolution", "1080p"],
         "KlingVideoAdapter", "generate_text_to_video"),
        (["embed", "--model", "nemotron-3.5-embed-1b", "--text", "coat", "--query", "jacket"],
         "Nemotron35EmbedAdapter", "embed"),
        (["parse", "--model", "nemotron-parse", "--image", "page.png"],
         "NemotronParseAdapter", "parse_document"),
        (["understand", "--model", "flint-local", "--prompt", "hello"],
         "FlintAdapter", "understand"),
        (["understand", "--model", "sage-a1.5-local", "--prompt", "hi"],
         "SageA15Adapter", "understand"),
        (["video-generate", "--model", "grok-imagine-video", "--prompt", "cinematic push-in"],
         "GrokImagineVideoAdapter", "generate_text_to_video"),
        (["video-generate", "--model", "grok-imagine-video", "--prompt", "animate",
          "--image", "data/model-1.jpg"],
         "GrokImagineVideoAdapter", "generate_image_to_video"),
        (["generate", "--model", "p-image", "--prompt", "knitwear flatlay"],
         "PImageAdapter", "generate_text_to_image"),
        (["generate", "--model", "p-image-ideogram", "--prompt", "atelier noir poster"],
         "PImageIdeogramAdapter", "generate_text_to_image"),
        (["edit", "--model", "p-image-edit", "--prompt", "studio background",
          "--images", "data/model-1.jpg"],
         "PImageEditAdapter", "generate_image_edit"),
        (["edit", "--model", "p-image-upscale", "--image", "data/model-1.jpg", "--target", "4"],
         "PImageUpscaleAdapter", "upscale"),
        (["video-generate", "--model", "p-video", "--prompt", "runway walk"],
         "PVideoAdapter", "generate_text_to_video"),
        (["video-generate", "--model", "p-video", "--prompt", "gentle turn",
          "--image", "data/model-1.jpg"],
         "PVideoAdapter", "generate_image_to_video"),
        (["video-generate", "--model", "p-video-replace",
          "--video", "data/model-1.jpg", "--images", "data/model-1.jpg"],
         "PVideoReplaceAdapter", "generate_video_replace"),
        (["video-generate", "--model", "p-video-avatar",
          "--image", "data/model-1.jpg",
          "--voice-script", "Welcome to the collection."],
         "PVideoAvatarAdapter", "generate_video_avatar"),
        (["video-generate", "--model", "p-video-animate",
          "--video", "data/model-1.jpg", "--image", "data/model-1.jpg"],
         "PVideoAnimateAdapter", "generate_video_animate"),
        (["video-generate", "--model", "ltx-2.5-api", "--prompt", "runway walk"],
         "LTXVideoAdapter", "generate_text_to_video"),
        (["video-generate", "--model", "ltx-2.5-api", "--prompt", "animate",
          "--image", "data/model-1.jpg"],
         "LTXVideoAdapter", "generate_image_to_video"),
        (["video-generate", "--model", "ltx-2.5", "--prompt", "runway walk"],
         "LTX25Adapter", "generate_text_to_video"),
        (["video-generate", "--model", "ltx-2.5", "--prompt", "animate",
          "--image", "data/model-1.jpg"],
         "LTX25Adapter", "generate_image_to_video"),
        (["video-generate", "--model", "hailuo-2.3", "--prompt", "runway walk"],
         "HailuoVideoAdapter", "generate_text_to_video"),
        (["video-generate", "--model", "hailuo-2.3", "--prompt", "animate",
          "--image", "data/model-1.jpg"],
         "HailuoVideoAdapter", "generate_image_to_video"),
        (["video-generate", "--model", "minimax-h3", "--prompt", "runway walk"],
         "MiniMaxH3Adapter", "generate_text_to_video"),
        (["video-generate", "--model", "minimax-h3", "--prompt", "animate",
          "--image", "data/model-1.jpg"],
         "MiniMaxH3Adapter", "generate_image_to_video"),
        (["video-generate", "--model", "minimax-h3-max", "--prompt", "runway walk"],
         "MiniMaxH3Adapter", "generate_text_to_video"),
        (["video-generate", "--model", "minimax-h3-max", "--prompt", "animate",
          "--image", "data/model-1.jpg"],
         "MiniMaxH3Adapter", "generate_image_to_video"),
        (["video-generate", "--model", "fal-h3-max", "--prompt", "runway walk"],
         "FalH3MaxAdapter", "generate_text_to_video"),
        (["video-generate", "--model", "fal-h3-max", "--prompt", "animate",
          "--image", "data/model-1.jpg"],
         "FalH3MaxAdapter", "generate_image_to_video"),
        (["video-generate", "--model", "fal-h3-max", "--prompt", "Image 1 is the model",
          "--reference-image", "data/model-1.jpg"],
         "FalH3MaxAdapter", "generate_text_to_video"),
        (["video-generate", "--model", "minimax-h3-local", "--prompt", "runway walk"],
         "MiniMaxH3LocalAdapter", "generate_text_to_video"),
        (["video-generate", "--model", "minimax-h3-local", "--prompt", "animate",
          "--image", "data/model-1.jpg"],
         "MiniMaxH3LocalAdapter", "generate_image_to_video"),
        (["video-generate", "--model", "wan-api", "--prompt", "runway walk"],
         "WanVideoAdapter", "generate_text_to_video"),
        (["video-generate", "--model", "wan-api", "--prompt", "animate",
          "--image", "data/model-1.jpg"],
         "WanVideoAdapter", "generate_image_to_video"),
        (["video-generate", "--model", "wan-3.0", "--prompt", "runway walk"],
         "WanVideoAdapter", "generate_text_to_video"),
        (["video-generate", "--model", "wan-3.0", "--prompt", "animate",
          "--image", "data/model-1.jpg"],
         "WanVideoAdapter", "generate_image_to_video"),
        (["video-generate", "--model", "happywan", "--prompt", "runway walk",
          "--duration", "5", "--resolution", "720P"],
         "HappyWanVideoAdapter", "generate_text_to_video"),
        (["video-generate", "--model", "happywan", "--prompt", "Image 1 is the model",
          "--reference-image", "data/model-1.jpg", "--reference-task-type", "reference"],
         "HappyWanVideoAdapter", "generate_text_to_video"),
        (["video-generate", "--model", "wan-2.2", "--prompt", "runway walk"],
         "Wan22Adapter", "generate_text_to_video"),
        (["video-generate", "--model", "wan-2.2", "--prompt", "animate",
          "--image", "data/model-1.jpg"],
         "Wan22Adapter", "generate_image_to_video"),
        (["video-generate", "--model", "runway-gen4.5", "--prompt", "runway walk"],
         "RunwayVideoAdapter", "generate_text_to_video"),
        (["video-generate", "--model", "runway-gen4.5", "--prompt", "animate",
          "--image", "data/model-1.jpg"],
         "RunwayVideoAdapter", "generate_image_to_video"),
        (["video-generate", "--model", "cosmos3", "--prompt", "runway walk"],
         "Cosmos3VideoAdapter", "generate_text_to_video"),
        (["video-generate", "--model", "cosmos3", "--prompt", "animate",
          "--image", "data/model-1.jpg"],
         "Cosmos3VideoAdapter", "generate_image_to_video"),
        (["vton", "--model", "leffa",
          "--person-image", "data/model-1.jpg", "--garment-image", "data/garment.png"],
         "LeffaAdapter", "generate_and_decode"),
        (["vton", "--model", "catvton",
          "--person-image", "data/model-1.jpg", "--garment-image", "data/garment.png"],
         "CatVTONAdapter", "generate_and_decode"),
    ]
    for argv, expect_cls, expect_method in cases:
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = cli_main([*argv, "--dry-run"])
        printed = buf.getvalue()
        assert code == 0, printed
        assert expect_cls in printed and f".{expect_method}(" in printed, printed
        if "minimax-h3-max" in argv:
            assert "MiniMax-H3-Max" in printed, printed
        if "fal-h3-max" in argv and "--reference-image" in argv:
            assert "reference_image" in printed, printed
    print("\u2713 new Seedance/Seedream/Ideogram/Grok/Kling/Ray3.2/Pruna/LTX/Hailuo/MiniMax-H3/Muse/Wan/Runway --dry-run calls resolve")


if __name__ == "__main__":
    check_klein_tryon_and_tryon_safety()
    check_fashion_florence_and_extract_outfit()
    check_fashn_catalogue_endpoints_and_fashion_embeddings()
    check_gemini_38_understand_and_tts()
    check_gemini_embedding_2()
    check_nano_banana_21_and_fashn_vton_local()
    check_happywan_adapter()
    check_nano_banana_3_glm_54_fal_recast()
    check_decide_embed_haiku_relight_dry_runs()
    check_decision_helpers_and_adapters()
    check_embeddings_packaging_and_adapters()
    check_haiku_and_relight_adapters()
    check_gpt_astra_and_claude_opus_adapters()
    check_video_wave_dry_runs()
    check_veo_seedance_validation()
    check_registry_has_no_flag_collisions()
    check_wan3_model_aliases()
    check_seedance_25_model_id()
    check_p_image_ideogram_thinking_aliases()
    check_every_model_parser_builds()
    check_flux_vto_dry_run()
    check_flux_vto_real_call()
    check_p_image_tryon_dry_run()
    check_nano_banana_2_lite_dry_runs()
    check_gpt_image_25_dry_runs()
    check_gpt_image_26_dry_runs()
    check_fashn_dry_runs()
    check_google_vton_dry_run()
    check_outfitanyone_plus_dry_run()
    check_pixelcut_vton_dry_run()
    check_photoroom_dry_runs()
    check_gemini_omni_dry_runs()
    check_new_media_models_dry_runs()
    check_lightonocr()
    check_granite_docling()
    check_magi_2_preview()
    check_seedream_model_ids()
    check_minimax_h3_image()
    check_decision_models_wave()
    check_omni_12_and_ripple()
    check_kimi_dry_runs()
    check_qwen_dry_runs()
    check_beam_dry_run_and_requires_prompt()
    check_laguna_trinity_recraft_dry_runs()
    check_hy4_dry_runs()
    check_inkling_dry_runs()
    check_moondream_and_cosmos_nano_dry_runs()
    check_mercury3_dry_run()
    check_nvidia_nim_dry_runs()
    check_qwen_image_dry_runs()
    check_qwen_image_21_and_thx01_dry_runs()
    check_qwen_image_local_helpers()
    check_qwen_image_local_dry_runs()
    check_kimi_understand_requires_image_or_video()
    check_kimi_k3_1_pro_request_shape()
    check_qwen_understand_requires_image_or_video()
    check_hy4_requires_prompt_or_image()
    check_mercury3_requires_prompt()
    check_nvidia_understand_requires_media()
    check_qwen_image_requires_prompt_and_tryon_inputs()
    check_minimax_h3_image_generation()
    check_minimax_h3_requires_prompt()
    check_fal_h3_max_requires_prompt()
    check_fal_h3_max_lipsync_requires_valid_resolution()
    check_p_video_2_pro_requires_valid_duration()
    check_qwen_omni_flash_audio_requires_omni_model()
    check_glm_rejects_invalid_reasoning_effort()
    check_deepseek_flash_requires_image()
    check_ternary_bonsai_reports_connection_errors_clearly()
    check_new_model_integrations_dry_runs()
    check_deepseek_local_dry_runs()
    check_limite_dry_run_and_requires_prompt()
    check_elevenlabs_requires_text_and_valid_choices()
    check_audio_extension_sniffing()
    check_tts_dry_runs()
    check_muse_image_requires_prompt()
    check_kimi_k26_real_call()
    print("\nAll CLI checks passed.")
