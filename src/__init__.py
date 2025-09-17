"""
Meta Prompt Engine - A Prompt Compiler System

This package provides a comprehensive prompt compilation system that transforms
natural language prompts into structured intermediate representations, optimizes
them, and generates target-specific outputs for different LLMs.

Architecture:
- Frontend: Natural language parsing and semantic analysis
- Middle-end: Intermediate representation and optimization
- Backend: Target-specific prompt generation
"""

__version__ = "0.1.0"
__author__ = "Meta Prompt Engine Team"

from .compiler import PromptCompiler
from .ir import IR, Task, Constraint, Style
from .frontend import PromptParser
from .optimizer import PromptOptimizer
from .backend import BackendGenerator

__all__ = [
    "PromptCompiler",
    "IR", 
    "Task",
    "Constraint", 
    "Style",
    "PromptParser",
    "PromptOptimizer", 
    "BackendGenerator"
]
