"""
Backend Generator for Target-Specific Prompt Generation

This module converts optimized IR into specific formats for different LLM targets.
"""

from typing import Dict, List, Any, Optional, Union
from dataclasses import dataclass
from enum import Enum
import json

from ..ir import IR, TaskType, OutputFormat, StyleType
from .targets import OpenAITarget, AnthropicTarget, LocalLLMTarget, BaseTarget
from .template_engine import TemplateEngine


class TargetType(str, Enum):
    """Supported LLM target types"""
    OPENAI = "openai"
    ANTHROPIC = "anthropic" 
    LOCAL_LLM = "local_llm"
    GENERIC = "generic"


@dataclass
class GenerationResult:
    """Result of backend generation"""
    target_prompt: Union[Dict[str, Any], str]
    target_type: TargetType
    metadata: Dict[str, Any]
    warnings: List[str]
    estimated_tokens: Optional[int] = None


class BackendGenerator:
    """
    Main backend generator for converting IR to target-specific prompts
    
    Supports multiple LLM targets with specialized formatting and optimization
    for each platform's requirements and capabilities.
    """
    
    def __init__(self):
        self.template_engine = TemplateEngine()
        
        # Initialize target handlers
        self.targets = {
            TargetType.OPENAI: OpenAITarget(),
            TargetType.ANTHROPIC: AnthropicTarget(),
            TargetType.LOCAL_LLM: LocalLLMTarget(),
            TargetType.GENERIC: self._create_generic_target()
        }
        
        # Target selection rules
        self.target_selection_rules = {
            "default": TargetType.OPENAI,
            "creative_writing": TargetType.ANTHROPIC,
            "code_generation": TargetType.OPENAI,
            "analysis": TargetType.ANTHROPIC,
            "conversation": TargetType.OPENAI
        }

    def generate(self, ir: IR, target: Optional[TargetType] = None) -> GenerationResult:
        """
        Generate target-specific prompt from IR
        
        Args:
            ir: Optimized IR to convert
            target: Target LLM type (auto-selected if None)
            
        Returns:
            GenerationResult with target-specific prompt
        """
        # Select target if not specified
        if target is None:
            target = self._select_optimal_target(ir)
        
        # Get target handler
        target_handler = self.targets.get(target, self.targets[TargetType.GENERIC])
        
        # Generate target-specific prompt
        try:
            result = target_handler.generate_prompt(ir)
            
            # Add metadata
            metadata = {
                "target_type": target.value,
                "generation_timestamp": self._get_timestamp(),
                "ir_version": ir.version,
                "optimizations_applied": ir.optimization_applied
            }
            
            # Estimate tokens if supported
            estimated_tokens = self._estimate_tokens(result.prompt, target)
            
            return GenerationResult(
                target_prompt=result.prompt,
                target_type=target,
                metadata=metadata,
                warnings=result.warnings,
                estimated_tokens=estimated_tokens
            )
            
        except Exception as e:
            return GenerationResult(
                target_prompt="",
                target_type=target,
                metadata={},
                warnings=[f"Generation failed: {str(e)}"],
                estimated_tokens=None
            )

    def generate_multi_target(self, ir: IR, targets: List[TargetType]) -> Dict[TargetType, GenerationResult]:
        """
        Generate prompts for multiple targets simultaneously
        
        Args:
            ir: Optimized IR to convert
            targets: List of target types to generate for
            
        Returns:
            Dictionary mapping targets to generation results
        """
        results = {}
        
        for target in targets:
            results[target] = self.generate(ir, target)
        
        return results

    def _select_optimal_target(self, ir: IR) -> TargetType:
        """Select the optimal target based on task characteristics"""
        # Check task-specific rules
        task_key = ir.task.type.value
        if task_key in self.target_selection_rules:
            return TargetType(self.target_selection_rules[task_key])
        
        # Check for specific requirements
        if ir.style and ir.style.primary == StyleType.CREATIVE:
            return TargetType.ANTHROPIC
        
        # Check constraints for target hints
        for constraint in ir.constraints:
            if constraint.type == "target" and constraint.operator == "eq":
                try:
                    return TargetType(constraint.value)
                except ValueError:
                    continue
        
        # Default selection
        return TargetType(self.target_selection_rules["default"])

    def _estimate_tokens(self, prompt: Union[Dict, str], target: TargetType) -> Optional[int]:
        """Estimate token count for the generated prompt"""
        if isinstance(prompt, dict):
            # For structured prompts (like OpenAI messages)
            text_content = self._extract_text_from_structured_prompt(prompt)
        else:
            text_content = str(prompt)
        
        # Simple token estimation (rough approximation)
        # More sophisticated tokenization would use target-specific tokenizers
        words = text_content.split()
        estimated_tokens = len(words) * 1.3  # Rough multiplier for subword tokens
        
        return int(estimated_tokens)

    def _extract_text_from_structured_prompt(self, structured_prompt: Dict[str, Any]) -> str:
        """Extract all text content from structured prompt"""
        text_parts = []
        
        def extract_text_recursive(obj):
            if isinstance(obj, str):
                text_parts.append(obj)
            elif isinstance(obj, dict):
                for value in obj.values():
                    extract_text_recursive(value)
            elif isinstance(obj, list):
                for item in obj:
                    extract_text_recursive(item)
        
        extract_text_recursive(structured_prompt)
        return " ".join(text_parts)

    def _get_timestamp(self) -> str:
        """Get current timestamp as string"""
        from datetime import datetime
        return datetime.now().isoformat()

    def _create_generic_target(self) -> BaseTarget:
        """Create a generic target for fallback"""
        class GenericTarget(BaseTarget):
            def generate_prompt(self, ir: IR):
                # Simple text generation for generic target
                prompt = self._build_simple_prompt(ir)
                return type('Result', (), {
                    'prompt': prompt,
                    'warnings': []
                })()
            
            def _build_simple_prompt(self, ir: IR) -> str:
                parts = []
                
                # Add system instructions
                parts.append("Please complete the following task:")
                
                # Add task description
                parts.append(f"Task: {ir.task.description}")
                
                # Add constraints
                if ir.constraints:
                    parts.append("Constraints:")
                    for constraint in ir.constraints:
                        parts.append(f"- {constraint.type}: {constraint.value} ({constraint.operator})")
                
                # Add style information
                if ir.style:
                    parts.append(f"Style: {ir.style.primary.value}")
                    if ir.style.reference_author:
                        parts.append(f"Reference: {ir.style.reference_author}")
                
                # Add format requirement
                if ir.output_format != OutputFormat.TEXT:
                    parts.append(f"Output format: {ir.output_format.value}")
                
                return "\n\n".join(parts)
        
        return GenericTarget()

    def get_supported_targets(self) -> List[TargetType]:
        """Get list of supported target types"""
        return list(self.targets.keys())

    def validate_target_compatibility(self, ir: IR, target: TargetType) -> Dict[str, Any]:
        """
        Validate if IR is compatible with target
        
        Returns:
            Dictionary with compatibility information and warnings
        """
        target_handler = self.targets.get(target)
        if not target_handler:
            return {
                "compatible": False,
                "warnings": [f"Unknown target type: {target}"],
                "limitations": []
            }
        
        # Check target-specific limitations
        limitations = []
        warnings = []
        
        # Check token limits
        estimated_tokens = self._estimate_tokens(ir.original_prompt, target)
        if estimated_tokens:
            token_limit = self._get_target_token_limit(target)
            if token_limit and estimated_tokens > token_limit:
                warnings.append(f"Estimated tokens ({estimated_tokens}) exceed target limit ({token_limit})")
        
        # Check format support
        if not self._target_supports_format(target, ir.output_format):
            limitations.append(f"Target may not fully support {ir.output_format.value} format")
        
        # Check feature support
        unsupported_features = self._check_unsupported_features(target, ir)
        if unsupported_features:
            limitations.extend(unsupported_features)
        
        return {
            "compatible": len(warnings) == 0,
            "warnings": warnings,
            "limitations": limitations,
            "estimated_tokens": estimated_tokens
        }

    def _get_target_token_limit(self, target: TargetType) -> Optional[int]:
        """Get token limit for target"""
        limits = {
            TargetType.OPENAI: 4096,  # GPT-3.5 turbo limit
            TargetType.ANTHROPIC: 100000,  # Claude context limit
            TargetType.LOCAL_LLM: 2048,  # Conservative default
            TargetType.GENERIC: None
        }
        return limits.get(target)

    def _target_supports_format(self, target: TargetType, output_format: OutputFormat) -> bool:
        """Check if target supports the output format"""
        # Most targets support most formats, but some may have limitations
        format_support = {
            TargetType.OPENAI: {OutputFormat.JSON, OutputFormat.TEXT, OutputFormat.MARKDOWN, OutputFormat.CODE},
            TargetType.ANTHROPIC: {OutputFormat.TEXT, OutputFormat.MARKDOWN, OutputFormat.JSON},
            TargetType.LOCAL_LLM: {OutputFormat.TEXT, OutputFormat.MARKDOWN},
            TargetType.GENERIC: {OutputFormat.TEXT}
        }
        
        supported_formats = format_support.get(target, {OutputFormat.TEXT})
        return output_format in supported_formats

    def _check_unsupported_features(self, target: TargetType, ir: IR) -> List[str]:
        """Check for features not supported by target"""
        unsupported = []
        
        # Check constraint types
        if target == TargetType.LOCAL_LLM:
            complex_constraints = [c for c in ir.constraints if c.type in ["quality", "style", "formality"]]
            if complex_constraints:
                unsupported.append("Complex style/quality constraints may not be well supported")
        
        # Check context features
        if ir.context and ir.context.external_data and target == TargetType.GENERIC:
            unsupported.append("External data integration not supported")
        
        return unsupported
