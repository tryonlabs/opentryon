"""
GPT Image (OpenAI Image Generation) API Adapter

Adapter for OpenAI's GPT Image models (GPT-Image-1 / 1.5, ChatGPT Images 2.5 and
2.6 Flare / Sunburst).

These models support high-quality image generation and image editing using
text prompts and reference images. This adapter provides a clean, unified
interface for the following workflows:

- Text-to-Image: Generate images from text descriptions
- Image + Text-to-Image (Editing): Modify existing images using prompts
- Multi-Image Editing / Composition: Use multiple input images for edits
- Mask-based editing: Apply changes to specific regions of an image
- Output control: Size, quality, background, and multiple image generation

The adapter returns raw image bytes, allowing callers to save, transform,
or convert outputs (e.g., to PIL Images) as needed.

Reference:
https://platform.openai.com/docs/guides/image-generation

Models:
- GPT-Image-1 (gpt-image-1): High-quality image generation and editing
- GPT-Image-1.5 (gpt-image-1.5): Enhanced quality (constructor default; CLI --model gpt-image)
- ChatGPT Images 2.5 Flare (gpt-image-2.5-flare): Fast everyday generation (CLI --model gpt-image-2.5)
- ChatGPT Images 2.5 Sunburst (gpt-image-2.5-sunburst): Precision edits (CLI --model gpt-image-2.5-sunburst)
- ChatGPT Images 2.6 Flare (gpt-image-2.6-flare): Faster iteration (CLI --model gpt-image-2.6)
- ChatGPT Images 2.6 Sunburst (gpt-image-2.6-sunburst): Detailed edits (CLI --model gpt-image-2.6-sunburst)

Examples:
    Text-to-image with latest model:
        >>> from tryon.api.openAI.image_adapter import GPTImageAdapter
        >>> adapter = GPTImageAdapter()  # Uses gpt-image-1.5 by default
        >>> images = adapter.generate_text_to_image(
        ...     prompt="A cinematic portrait of a person wearing a futuristic jacket",
        ...     size="1024x1024",
        ...     quality="high"
        ... )
        >>> with open("result.png", "wb") as f:
        ...     f.write(images[0])

    Using GPT-Image-1 specifically:
        >>> adapter = GPTImageAdapter(model_version="gpt-image-1")
        >>> images = adapter.generate_text_to_image(
        ...     prompt="A fashion model in elegant attire",
        ...     size="1024x1024"
        ... )

    Image editing:
        >>> adapter = GPTImageAdapter()
        >>> images = adapter.generate_image_edit(
        ...     images="person.jpg",
        ...     prompt="Change the jacket color to black leather"
        ... )
        >>> with open("edited.png", "wb") as f:
        ...     f.write(images[0])

    Mask-based editing:
        >>> images = adapter.generate_image_edit(
        ...     images="scene.png",
        ...     mask="mask.png",
        ...     prompt="Replace the masked area with a swimming pool"
        ... )

    Multi-image composition:
        >>> images = adapter.generate_image_edit(
        ...     images=["shirt.png", "logo.png"],
        ...     prompt="Add the logo to the shirt fabric naturally"
        ... )
"""

import base64
import io
import os
from typing import Optional, Union, List
from PIL import Image

try:
    from openai import OpenAI
    OPENAI_API_KEY = True
except ImportError:
    OPENAI_API_KEY = False
    OpenAI = None

VALID_SIZES = {"1024x1024", "1536x1024", "1024x1536", "auto"}
VALID_QUALITY = {"low", "high", "medium", "auto"}
VALID_QUALITY_2_5 = VALID_QUALITY | {"xhigh", "max"}
VALID_COMPLEXITY = {"low", "medium", "high"}
OUTPUT_FORMAT_GENERATE = {"png", "jpeg", "webp", "svg", "gif"}
INPUT_FIDELITY = {"low", "high"}
VALID_MODELS = {
    "gpt-image-1",
    "gpt-image-1.5",
    "gpt-image-2.5-flare",
    "gpt-image-2.5-sunburst",
    "gpt-image-2.5-flare-2026-09-08",
    "gpt-image-2.5-sunburst-2026-09-08",
    "gpt-image-2.6-flare",
    "gpt-image-2.6-sunburst",
}
MODEL_ALIASES = {
    "gpt-image-2.5": "gpt-image-2.5-flare",
    "chatgpt-images-2.5": "gpt-image-2.5-flare",
    "gpt-image-2.6": "gpt-image-2.6-flare",
    "chatgpt-images-2.6": "gpt-image-2.6-flare",
}


def _resolve_model_version(model_version: str) -> str:
    key = (model_version or "").strip()
    return MODEL_ALIASES.get(key, key)


def _is_gpt_image_25(model_version: str) -> bool:
    return "gpt-image-2.5" in (model_version or "")


def _is_gpt_image_26(model_version: str) -> bool:
    return "gpt-image-2.6" in (model_version or "")


def _is_gpt_image_modern(model_version: str) -> bool:
    return _is_gpt_image_25(model_version) or _is_gpt_image_26(model_version)


def _allowed_quality(model_version: str):
    if _is_gpt_image_modern(model_version):
        return VALID_QUALITY_2_5
    return VALID_QUALITY


class GPTImageAdapter:
    """
    Adapter for OpenAI GPT Image API (GPT-Image-1 / 1.5 and ChatGPT Images 2.5).

    Constructor default stays ``gpt-image-1.5`` so existing ``--model gpt-image``
    callers do not silently jump to 2.5. ChatGPT Images 2.5 Flare/Sunburst are
    separate registry ids.

    Args:
        api_key (str, optional): OpenAI API key. If not provided, reads from OPENAI_API_KEY environment variable.
        model_version (str, optional): OpenAI Images API model id. Defaults to ``gpt-image-1.5``.
            ``gpt-image-2.5`` aliases to Flare.

    Examples:
        >>> # Use GPT-Image-1.5 (constructor / CLI --model gpt-image default)
        >>> adapter = GPTImageAdapter()

        >>> # ChatGPT Images 2.5 Flare (everyday)
        >>> adapter = GPTImageAdapter(model_version="gpt-image-2.5")

        >>> # ChatGPT Images 2.5 Sunburst (precision edits)
        >>> adapter = GPTImageAdapter(model_version="gpt-image-2.5-sunburst")
    """

    def __init__(self, api_key: Optional[str] = None, model_version: str = "gpt-image-1.5"):
        
        if not OPENAI_API_KEY:
            raise ImportError(
                "OpenAI SDK is not available. " \
                "Please install it with 'pip install openai'."
            )

        resolved = _resolve_model_version(model_version)
        if resolved not in VALID_MODELS:
            raise ValueError(
                f"Invalid model_version: {model_version}. "
                f"Supported models: {sorted(VALID_MODELS | set(MODEL_ALIASES))}"
            )
        
        self.api_key = api_key or os.getenv("OPENAI_API_KEY")
        if not self.api_key:
            raise ValueError("OpenAI API key must be provided either as a parameter or through the OPENAI_API_KEY environment variable.")
        
        self.model_version = resolved
        self.client = OpenAI(api_key=self.api_key)

    
    def prepare_image(self, image: Union[str, io.BytesIO, Image.Image]):

        if isinstance(image, str):
            return open(image, "rb")

        if isinstance(image, Image.Image):
            buffer = io.BytesIO()
            image.save(buffer, format="PNG")
            buffer.seek(0)
            buffer.name = "image.png"   
            return buffer

        if isinstance(image, io.BytesIO):
            image.seek(0)
            image.name = "image.png"  
            return image

        raise TypeError(f"Unsupported image type: {type(image)}")

    
    def generate_text_to_image(
        self,
        prompt: str,
        size: str = "auto",
        quality: str = "auto",
        background: str = "auto",
        n: int = 1,
        complexity: Optional[str] = None,
        output_format: Optional[str] = None,
    ) -> List[bytes]:
        
        """
        Generate images from a text prompt using OpenAI's GPT Image 1 model.

        This method performs text-to-image generation and returns the generated
        images as raw byte data. The caller is responsible for saving or converting
        the returned bytes (e.g., into PIL Images).

        Args:
            prompt (str):
                Text description used to generate the image(s).
                Must be a non-empty string.

            size (str, optional):
                Output image resolution.
                Allowed values: {"1024x1024", "1536x1024", "1024x1536", "auto"}.
                Defaults to "auto".

            quality (str, optional):
                Image generation quality.
                GPT-Image-1 / 1.5: {"low", "medium", "high", "auto"}.
                ChatGPT Images 2.5 also accepts {"xhigh", "max"}.
                Defaults to "auto".

            background (str, optional):
                Background mode for the generated image.
                Common values include "auto" and "transparent".
                Defaults to "auto".

            n (int, optional):
                Number of images to generate.
                Must be >= 1.
                Defaults to 1.

        Returns:
            List[bytes]:
                A list of generated images as raw bytes.
                Each element represents a single image.

        Raises:
            ValueError:
                - If the prompt is empty
                - If `n` is less than 1
                - If `size` or `quality` is not a supported value

        Example:
            >>> adapter = GPTImageAdapter()
            >>> images = adapter.generate_text_to_image(
            ...     prompt="A cinematic portrait of a person wearing a leather jacket",
            ...     size="1024x1024",
            ...     quality="high",
            ...     n=2
            ... )
            >>> with open("image.png", "wb") as f:
            ...     f.write(images[0])
        """
        
        if not prompt:
            raise ValueError("Prompt is required for Text to Image generation.")
        
        if n < 1:
            raise ValueError("n must be >= 1.")
        
        if size not in VALID_SIZES:
            raise ValueError(f"Invalid Size: {size}, Available Options are: {VALID_SIZES}")
        
        allowed_quality = _allowed_quality(self.model_version)
        if quality not in allowed_quality:
            raise ValueError(f"Invalid quality: {quality}, Available Options are: {allowed_quality}")

        if complexity is not None:
            if not _is_gpt_image_26(self.model_version):
                raise ValueError("complexity is only supported on GPT-Image-2.6 models.")
            if complexity not in VALID_COMPLEXITY:
                raise ValueError(f"Invalid complexity: {complexity}. Options: {VALID_COMPLEXITY}")
        if output_format is not None:
            if not _is_gpt_image_26(self.model_version):
                raise ValueError("output_format is only supported on GPT-Image-2.6 models.")
            fmt = output_format.lower()
            if fmt not in OUTPUT_FORMAT_GENERATE:
                raise ValueError(
                    f"Invalid output_format: {output_format}. Options: {OUTPUT_FORMAT_GENERATE}"
                )
            output_format = fmt

        gen_kwargs: dict = {
            "model": self.model_version,
            "prompt": prompt,
            "size": size,
            "quality": quality,
            "background": background,
            "n": n,
        }
        if complexity is not None:
            gen_kwargs["complexity"] = complexity
        if output_format is not None:
            gen_kwargs["output_format"] = output_format

        response = self.client.images.generate(**gen_kwargs)

        output_images = []

        for item in response.data:
            image_bytes = base64.b64decode(item.b64_json)
            output_images.append(image_bytes)

        return output_images
    

    def generate_image_edit(
        self,
        images: List[Union[str, io.BytesIO, Image.Image]],
        prompt: Optional[str] = None,
        mask: Optional[Union[str, io.BytesIO, Image.Image]] = None,
        size: str = "auto",
        quality: str = "auto",
        background: str = "auto",
        input_fidelity: str = "low",
        n: int = 1,
        complexity: Optional[str] = None,
        output_format: Optional[str] = None,
    ) -> List[bytes]:
        
        """
        Edit or transform existing images using OpenAI's GPT Image 1 model.

        This method performs image-to-image generation by applying a text prompt
        to one or more input images. It supports multi-image editing, optional
        mask-based edits, and controlled output parameters such as size and quality.

        Input images may be provided as file paths, file-like objects, PIL Images,
        or base64-encoded strings. The method always returns raw image bytes.

        Args:
            images (Union[str, io.BytesIO, PIL.Image.Image, List[...]]):
                One or more input images to be edited.
                A single image may be passed directly or as a list.

            prompt (str, optional):
                Text instruction describing how the image(s) should be edited.
                If omitted, the model performs a minimal transformation.

            mask (Union[str, io.BytesIO, PIL.Image.Image], optional):
                Optional mask image defining the region to be edited.
                Masked areas will be modified while unmasked areas remain unchanged.

            size (str, optional):
                Output image resolution.
                Allowed values: {"1024x1024", "1536x1024", "1024x1536", "auto"}.
                Defaults to "auto".

            quality (str, optional):
                Image generation quality.
                GPT-Image-1 / 1.5: {"low", "medium", "high", "auto"}.
                ChatGPT Images 2.5 also accepts {"xhigh", "max"}.
                Defaults to "auto".

            background (str, optional):
                Background mode for the generated image.
                Common values include "auto" and "transparent".
                Defaults to "auto".

            input_fidelity (str, optional):
                Controls how strictly the model preserves the original image(s).
                Allowed values are defined in INPUT_FIDELITY.
                Defaults to "low".

            n (int, optional):
                Number of edited images to generate.
                Must be >= 1.
                Defaults to 1.

        Returns:
            List[bytes]:
                A list of edited images as raw byte data.

        Raises:
            ValueError:
                - If no images are provided
                - If `n` is less than 1
                - If `size`, `quality`, or `input_fidelity` is invalid

        Example:
            >>> adapter = GPTImageAdapter()
            >>> images = adapter.generate_image_edit(
            ...     images="person.jpg",
            ...     prompt="Change the jacket color to black leather",
            ...     quality="high"
            ... )
            >>> with open("edited.png", "wb") as f:
            ...     f.write(images[0])

            >>> images = adapter.generate_image_edit(
            ...     images=["scene.png"],
            ...     mask="mask.png",
            ...     prompt="Replace the masked area with a swimming pool"
            ... )
        """
        
        # If a single image is passed
        if not isinstance(images, list):
            images = [images]
        
        # Validation Check
        if len(images) == 0:
            raise ValueError("At least one image is required for Image Edit.")

        if n < 1:
            raise ValueError("n must be >= 1.")

        if size not in VALID_SIZES:
            raise ValueError(f"Invalid Size: {size}, Available Options are: {VALID_SIZES}")

        allowed_quality = _allowed_quality(self.model_version)
        if quality not in allowed_quality:
            raise ValueError(f"Invalid quality: {quality}, Available Options are: {allowed_quality}")

        is_26 = _is_gpt_image_26(self.model_version)
        if not is_26 and input_fidelity not in INPUT_FIDELITY:
            raise ValueError(f"input_fidelity can only be {INPUT_FIDELITY}")
        if complexity is not None:
            if not is_26:
                raise ValueError("complexity is only supported on GPT-Image-2.6 models.")
            if complexity not in VALID_COMPLEXITY:
                raise ValueError(f"Invalid complexity: {complexity}. Options: {VALID_COMPLEXITY}")
        if output_format is not None:
            if not is_26:
                raise ValueError("output_format is only supported on GPT-Image-2.6 models.")
            fmt = output_format.lower()
            if fmt not in OUTPUT_FORMAT_GENERATE:
                raise ValueError(
                    f"Invalid output_format: {output_format}. Options: {OUTPUT_FORMAT_GENERATE}"
                )
            output_format = fmt

        # Prepare base images
        image_files = [self.prepare_image(img) for img in images]

        # Build request dynamically
        kwargs = {
            "model": self.model_version,
            "image": image_files,
            "prompt": prompt,
            "size": size,
            "quality": quality,
            "background": background,
            "n": n,
        }
        if not is_26:
            kwargs["input_fidelity"] = input_fidelity
        if complexity is not None:
            kwargs["complexity"] = complexity
        if output_format is not None:
            kwargs["output_format"] = output_format

        # Attach mask only if it exists
        if mask:
            kwargs["mask"] = self.prepare_image(mask)

        response = self.client.images.edit(**kwargs)

        output_images = []

        for item in response.data:
            output_images.append(base64.b64decode(item.b64_json))

        return output_images