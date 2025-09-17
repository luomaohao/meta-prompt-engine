"""
Target-Specific Prompt Generators

This module contains specialized generators for different LLM targets,
each optimized for the specific API format and capabilities of that platform.
"""

from abc import ABC, abstractmethod
from typing import Dict, List, Any, Union, Optional
from dataclasses import dataclass
import json

from ..ir import IR, TaskType, OutputFormat, StyleType, Constraint


@dataclass 
class TargetResult:
    """Result from target-specific generation"""
    prompt: Union[Dict[str, Any], str]
    warnings: List[str]
    metadata: Dict[str, Any]


class BaseTarget(ABC):
    """Base class for all target generators"""
    
    @abstractmethod
    def generate_prompt(self, ir: IR) -> TargetResult:
        """Generate target-specific prompt from IR"""
        pass
    
    def _format_constraints_text(self, constraints: List[Constraint]) -> str:
        """Format constraints as readable text"""
        if not constraints:
            return ""
        
        constraint_texts = []
        for constraint in constraints:
            if constraint.operator == "eq":
                constraint_texts.append(f"{constraint.type}: {constraint.value}")
            elif constraint.operator == "le":
                constraint_texts.append(f"{constraint.type}: no more than {constraint.value}")
            elif constraint.operator == "ge":
                constraint_texts.append(f"{constraint.type}: at least {constraint.value}")
            else:
                constraint_texts.append(f"{constraint.type}: {constraint.value} ({constraint.operator})")
        
        return "; ".join(constraint_texts)


class OpenAITarget(BaseTarget):
    """Generator for OpenAI GPT models (Chat Completions API)"""
    
    def __init__(self):
        self.system_templates = {
            TaskType.CREATIVE_WRITING: "You are a creative writing assistant. Help create engaging, original content with rich detail and compelling narrative.",
            TaskType.CODE_GENERATION: "You are a programming assistant. Write clean, efficient, well-documented code following best practices.",
            TaskType.ANALYZE: "You are an analytical assistant. Provide thorough, objective analysis with clear reasoning and evidence-based conclusions.",
            TaskType.SUMMARIZE: "You are a summarization assistant. Create concise, accurate summaries that capture key information and main points.",
            TaskType.TRANSLATE: "You are a translation assistant. Provide accurate translations that preserve meaning, tone, and cultural context.",
            TaskType.QUESTION_ANSWERING: "You are a helpful assistant. Provide accurate, informative answers based on your knowledge."
        }
    
    def generate_prompt(self, ir: IR) -> TargetResult:
        """Generate OpenAI Chat Completions format"""
        warnings = []
        
        # Build messages array
        messages = []
        
        # System message
        system_content = self._build_system_message(ir)
        if system_content:
            messages.append({
                "role": "system",
                "content": system_content
            })
        
        # User message
        user_content = self._build_user_message(ir)
        messages.append({
            "role": "user", 
            "content": user_content
        })
        
        # Add conversation history if available
        if ir.context and ir.context.conversation_history:
            history_messages = self._format_conversation_history(ir.context.conversation_history)
            # Insert history before the current user message
            messages = messages[:-1] + history_messages + [messages[-1]]
        
        # Build the complete prompt structure
        prompt = {
            "messages": messages,
            "model": self._select_model(ir),
            "temperature": self._calculate_temperature(ir),
            "max_tokens": self._calculate_max_tokens(ir)
        }
        
        # Add additional parameters based on requirements
        additional_params = self._get_additional_parameters(ir)
        prompt.update(additional_params)
        
        # Check for warnings
        if self._estimate_total_tokens(messages) > 4000:
            warnings.append("Prompt may exceed token limits for some OpenAI models")
        
        metadata = {
            "model_selected": prompt["model"],
            "temperature": prompt["temperature"],
            "estimated_tokens": self._estimate_total_tokens(messages)
        }
        
        return TargetResult(
            prompt=prompt,
            warnings=warnings,
            metadata=metadata
        )
    
    def _build_system_message(self, ir: IR) -> str:
        """Build system message content"""
        parts = []
        
        # Base system message
        base_template = self.system_templates.get(
            ir.task.type, 
            "You are a helpful assistant."
        )
        parts.append(base_template)
        
        # Add style instructions
        if ir.style:
            style_instruction = self._format_style_instruction(ir.style)
            if style_instruction:
                parts.append(style_instruction)
        
        # Add constraint instructions
        if ir.constraints:
            constraint_instruction = self._format_constraint_instruction(ir.constraints)
            if constraint_instruction:
                parts.append(constraint_instruction)
        
        # Add output format instructions
        if ir.output_format != OutputFormat.TEXT:
            format_instruction = self._format_output_instruction(ir.output_format)
            parts.append(format_instruction)
        
        return "\n\n".join(parts)
    
    def _build_user_message(self, ir: IR) -> str:
        """Build user message content"""
        parts = []
        
        # Main task description
        parts.append(ir.task.description)
        
        # Add input data if available
        if ir.task.input_data:
            if isinstance(ir.task.input_data, str):
                parts.append(f"Input: {ir.task.input_data}")
            else:
                parts.append(f"Input: {json.dumps(ir.task.input_data, ensure_ascii=False, indent=2)}")
        
        # Add context information
        if ir.context and ir.context.domain_knowledge:
            parts.append(f"Context: {ir.context.domain_knowledge}")
        
        return "\n\n".join(parts)
    
    def _format_style_instruction(self, style) -> str:
        """Format style information as instruction"""
        instructions = []
        
        style_mappings = {
            StyleType.FORMAL: "Use formal, professional language.",
            StyleType.CASUAL: "Use casual, conversational language.",
            StyleType.ACADEMIC: "Use academic style with proper citations and formal structure.",
            StyleType.TECHNICAL: "Use precise technical language appropriate for experts.",
            StyleType.CREATIVE: "Be creative and imaginative in your response.",
            StyleType.CONCISE: "Be concise and to the point.",
            StyleType.DETAILED: "Provide comprehensive, detailed explanations."
        }
        
        if style.primary in style_mappings:
            instructions.append(style_mappings[style.primary])
        
        if style.reference_author:
            instructions.append(f"Write in the style of {style.reference_author}.")
        
        if style.custom_instructions:
            instructions.append(style.custom_instructions)
        
        return " ".join(instructions)
    
    def _format_constraint_instruction(self, constraints: List[Constraint]) -> str:
        """Format constraints as instructions"""
        instructions = []
        
        for constraint in constraints:
            if constraint.type == "length":
                if constraint.operator == "le":
                    instructions.append(f"Keep response under {constraint.value} words.")
                elif constraint.operator == "ge": 
                    instructions.append(f"Provide at least {constraint.value} words.")
                elif constraint.operator == "eq":
                    instructions.append(f"Write approximately {constraint.value} words.")
            
            elif constraint.type == "language":
                instructions.append(f"Respond in {constraint.value}.")
            
            elif constraint.type == "quality":
                instructions.append(f"Ensure {constraint.value} quality output.")
        
        return " ".join(instructions)
    
    def _format_output_instruction(self, output_format: OutputFormat) -> str:
        """Format output format instruction"""
        format_instructions = {
            OutputFormat.JSON: "Provide your response in valid JSON format.",
            OutputFormat.MARKDOWN: "Format your response using Markdown.",
            OutputFormat.CODE: "Provide response as code with appropriate syntax highlighting.",
            OutputFormat.LIST: "Format your response as a structured list.",
            OutputFormat.TABLE: "Present information in table format.",
            OutputFormat.XML: "Provide response in XML format.",
            OutputFormat.YAML: "Format response as YAML."
        }
        
        return format_instructions.get(output_format, "")
    
    def _format_conversation_history(self, history: List[Dict[str, str]]) -> List[Dict[str, str]]:
        """Format conversation history for OpenAI messages format"""
        formatted_messages = []
        
        for exchange in history:
            if "user" in exchange:
                formatted_messages.append({
                    "role": "user",
                    "content": exchange["user"]
                })
            if "assistant" in exchange:
                formatted_messages.append({
                    "role": "assistant", 
                    "content": exchange["assistant"]
                })
        
        return formatted_messages
    
    def _select_model(self, ir: IR) -> str:
        """Select appropriate OpenAI model based on task"""
        # Model selection logic
        if ir.task.type in [TaskType.CODE_GENERATION, TaskType.ANALYZE]:
            return "gpt-4"
        elif ir.task.type == TaskType.CREATIVE_WRITING:
            return "gpt-4"
        else:
            return "gpt-3.5-turbo"
    
    def _calculate_temperature(self, ir: IR) -> float:
        """Calculate appropriate temperature based on task"""
        if ir.task.type == TaskType.CREATIVE_WRITING:
            return 0.8
        elif ir.task.type in [TaskType.CODE_GENERATION, TaskType.ANALYZE]:
            return 0.2
        elif ir.style and ir.style.primary == StyleType.CREATIVE:
            return 0.7
        else:
            return 0.5
    
    def _calculate_max_tokens(self, ir: IR) -> Optional[int]:
        """Calculate max tokens based on constraints"""
        for constraint in ir.constraints:
            if constraint.type == "length" and isinstance(constraint.value, (int, float)):
                # Rough conversion: words to tokens
                if constraint.operator in ["le", "eq"]:
                    return int(constraint.value * 1.3)  # Words to tokens approximation
        
        # Default limits based on task
        defaults = {
            TaskType.SUMMARIZE: 500,
            TaskType.QUESTION_ANSWERING: 1000,
            TaskType.CREATIVE_WRITING: 2000,
            TaskType.CODE_GENERATION: 1500,
            TaskType.ANALYZE: 2000
        }
        
        return defaults.get(ir.task.type, 1500)
    
    def _get_additional_parameters(self, ir: IR) -> Dict[str, Any]:
        """Get additional API parameters based on requirements"""
        params = {}
        
        # Add stop sequences if needed
        if ir.output_format == OutputFormat.JSON:
            # Might want to ensure valid JSON
            pass
        
        # Add presence/frequency penalty for creative tasks
        if ir.task.type == TaskType.CREATIVE_WRITING:
            params["presence_penalty"] = 0.1
            params["frequency_penalty"] = 0.1
        
        return params
    
    def _estimate_total_tokens(self, messages: List[Dict[str, str]]) -> int:
        """Estimate total tokens in messages"""
        total_text = " ".join(msg["content"] for msg in messages)
        return len(total_text.split()) * 1.3  # Rough approximation


class AnthropicTarget(BaseTarget):
    """Generator for Anthropic Claude models"""
    
    def generate_prompt(self, ir: IR) -> TargetResult:
        """Generate Anthropic Claude format"""
        warnings = []
        
        # Build the prompt using Claude's format
        prompt_parts = []
        
        # Add human/assistant conversation format
        prompt_parts.append("Human: ")
        
        # Add system-like instructions
        system_instruction = self._build_system_instruction(ir)
        if system_instruction:
            prompt_parts.append(system_instruction + "\n\n")
        
        # Add the main request
        main_request = self._build_main_request(ir)
        prompt_parts.append(main_request)
        
        # Add conversation history if available
        if ir.context and ir.context.conversation_history:
            history_text = self._format_conversation_history(ir.context.conversation_history)
            if history_text:
                prompt_parts.insert(-1, f"Previous conversation:\n{history_text}\n\n")
        
        prompt_parts.append("\n\nAssistant: ")
        
        prompt = "".join(prompt_parts)
        
        # Check for warnings
        if len(prompt) > 90000:  # Claude context limit
            warnings.append("Prompt may be close to Claude's context limit")
        
        metadata = {
            "model": "claude-3-sonnet-20240229",
            "estimated_length": len(prompt)
        }
        
        return TargetResult(
            prompt=prompt,
            warnings=warnings,
            metadata=metadata
        )
    
    def _build_system_instruction(self, ir: IR) -> str:
        """Build system-like instruction for Claude"""
        parts = []
        
        # Task-specific instruction
        task_instructions = {
            TaskType.CREATIVE_WRITING: "You are a skilled creative writer. Focus on crafting engaging, original content with vivid descriptions and compelling narratives.",
            TaskType.ANALYZE: "You are an expert analyst. Provide thorough, objective analysis with clear reasoning and well-supported conclusions.",
            TaskType.SUMMARIZE: "You are a skilled summarizer. Create concise, accurate summaries that capture the essential information.",
            TaskType.CODE_GENERATION: "You are a programming expert. Write clean, efficient, well-documented code following best practices."
        }
        
        instruction = task_instructions.get(ir.task.type, "You are a helpful assistant.")
        parts.append(instruction)
        
        # Add style and constraint information
        if ir.style or ir.constraints:
            requirements = []
            
            if ir.style:
                if ir.style.primary == StyleType.ACADEMIC:
                    requirements.append("Use academic writing style with proper structure")
                elif ir.style.primary == StyleType.CREATIVE:
                    requirements.append("Be creative and imaginative")
                elif ir.style.primary == StyleType.TECHNICAL:
                    requirements.append("Use precise technical language")
                
                if ir.style.reference_author:
                    requirements.append(f"Write in the style of {ir.style.reference_author}")
            
            # Add constraint requirements
            constraint_reqs = self._format_constraints_for_claude(ir.constraints)
            requirements.extend(constraint_reqs)
            
            if requirements:
                parts.append("Requirements: " + "; ".join(requirements))
        
        return "\n\n".join(parts)
    
    def _build_main_request(self, ir: IR) -> str:
        """Build the main request for Claude"""
        parts = []
        
        parts.append(ir.task.description)
        
        # Add input data
        if ir.task.input_data:
            if isinstance(ir.task.input_data, str):
                parts.append(f"\nInput:\n{ir.task.input_data}")
            else:
                parts.append(f"\nInput:\n{json.dumps(ir.task.input_data, ensure_ascii=False, indent=2)}")
        
        # Add domain knowledge if available
        if ir.context and ir.context.domain_knowledge:
            parts.append(f"\nContext: {ir.context.domain_knowledge}")
        
        # Add output format specification
        if ir.output_format != OutputFormat.TEXT:
            format_spec = self._get_format_specification(ir.output_format)
            parts.append(f"\nFormat: {format_spec}")
        
        return "\n".join(parts)
    
    def _format_constraints_for_claude(self, constraints: List[Constraint]) -> List[str]:
        """Format constraints for Claude"""
        requirements = []
        
        for constraint in constraints:
            if constraint.type == "length":
                if constraint.operator == "le":
                    requirements.append(f"maximum {constraint.value} words")
                elif constraint.operator == "ge":
                    requirements.append(f"minimum {constraint.value} words")
                elif constraint.operator == "eq":
                    requirements.append(f"approximately {constraint.value} words")
            
            elif constraint.type == "language":
                requirements.append(f"respond in {constraint.value}")
            
            elif constraint.type == "format":
                requirements.append(f"use {constraint.value} format")
        
        return requirements
    
    def _get_format_specification(self, output_format: OutputFormat) -> str:
        """Get format specification text for Claude"""
        format_specs = {
            OutputFormat.JSON: "Provide response in valid JSON format",
            OutputFormat.MARKDOWN: "Format response using Markdown syntax",
            OutputFormat.CODE: "Provide response as properly formatted code",
            OutputFormat.LIST: "Format as a structured list",
            OutputFormat.TABLE: "Present information in table format"
        }
        
        return format_specs.get(output_format, "")
    
    def _format_conversation_history(self, history: List[Dict[str, str]]) -> str:
        """Format conversation history for Claude"""
        formatted_parts = []
        
        for i, exchange in enumerate(history):
            if "user" in exchange:
                formatted_parts.append(f"Human: {exchange['user']}")
            if "assistant" in exchange:
                formatted_parts.append(f"Assistant: {exchange['assistant']}")
        
        return "\n\n".join(formatted_parts)


class LocalLLMTarget(BaseTarget):
    """Generator for local/self-hosted LLM models"""
    
    def generate_prompt(self, ir: IR) -> TargetResult:
        """Generate simple text format for local models"""
        warnings = []
        
        # Build simple, clear prompt for local models
        parts = []
        
        # Add clear instruction
        parts.append("### Task")
        parts.append(ir.task.description)
        
        # Add input if available
        if ir.task.input_data:
            parts.append("\n### Input")
            if isinstance(ir.task.input_data, str):
                parts.append(ir.task.input_data)
            else:
                parts.append(json.dumps(ir.task.input_data, ensure_ascii=False, indent=2))
        
        # Add constraints
        if ir.constraints:
            parts.append("\n### Requirements")
            constraint_text = self._format_constraints_text(ir.constraints)
            parts.append(constraint_text)
        
        # Add style information
        if ir.style:
            parts.append(f"\n### Style")
            style_parts = [ir.style.primary.value]
            if ir.style.reference_author:
                style_parts.append(f"similar to {ir.style.reference_author}")
            parts.append(", ".join(style_parts))
        
        # Add output format
        if ir.output_format != OutputFormat.TEXT:
            parts.append(f"\n### Output Format")
            parts.append(ir.output_format.value)
        
        parts.append("\n### Response")
        
        prompt = "\n".join(parts)
        
        # Add warnings for complex features
        if ir.context and ir.context.external_data:
            warnings.append("External data context may not be fully utilized by local models")
        
        if any(c.type in ["quality", "formality"] for c in ir.constraints):
            warnings.append("Complex style constraints may not be well handled by local models")
        
        metadata = {
            "model_type": "local",
            "prompt_length": len(prompt)
        }
        
        return TargetResult(
            prompt=prompt,
            warnings=warnings,
            metadata=metadata
        )
