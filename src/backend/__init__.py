"""
Backend module for the Prompt Compiler

This module handles the generation of target-specific prompts for different LLMs,
converting optimized IR into consumable format for various models.
"""

from .generator import BackendGenerator
from .targets import OpenAITarget, AnthropicTarget, LocalLLMTarget
from .template_engine import TemplateEngine

__all__ = ["BackendGenerator", "OpenAITarget", "AnthropicTarget", "LocalLLMTarget", "TemplateEngine"]
