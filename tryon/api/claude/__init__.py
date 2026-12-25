"""
Anthropic Claude Multimodal Understanding API Adapter

Text and image understanding via Anthropic's Messages API. Exposes Claude Opus
5.6 (``claude-opus-5-6``, flagship reasoning) and Claude Haiku 5.5
(``claude-haiku-5-5``, fastest/cheapest tier for classification, extraction and
routing). Images only -- the Messages API does not accept video.

Reference: https://platform.claude.com/docs/en/models/haiku-5-5/overview
"""

from .adapter import ClaudeUnderstandAdapter

__all__ = ["ClaudeUnderstandAdapter"]
