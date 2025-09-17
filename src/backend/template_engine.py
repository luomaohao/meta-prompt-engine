"""
Template Engine for Prompt Generation

This module provides a flexible template system for generating prompts
with dynamic content insertion and formatting.
"""

import re
from typing import Dict, Any, List, Optional, Union
from string import Template
from dataclasses import dataclass

from ..ir import IR, TaskType, StyleType, OutputFormat


@dataclass
class TemplateResult:
    """Result of template rendering"""
    rendered: str
    variables_used: List[str]
    warnings: List[str]


class TemplateEngine:
    """
    Template engine for dynamic prompt generation
    
    Provides a template system with variable substitution, conditional blocks,
    and formatting utilities for creating consistent prompts.
    """
    
    def __init__(self):
        # Default templates by task type
        self.task_templates = {
            TaskType.CREATIVE_WRITING: {
                "system": """You are a creative writing assistant. Your task is to ${task_description}.

${style_instruction}

${constraint_instruction}

${format_instruction}""",
                
                "user": """Please ${task_description}.

${input_section}

${context_section}

${additional_requirements}"""
            },
            
            TaskType.CODE_GENERATION: {
                "system": """You are a programming assistant. ${task_description}.

Requirements:
- Write clean, readable code
- Include appropriate comments
- Follow best practices for the language
- Handle edge cases and errors

${constraint_instruction}

${format_instruction}""",
                
                "user": """${task_description}

${input_section}

${technical_requirements}

Please provide the complete solution with explanations."""
            },
            
            TaskType.ANALYZE: {
                "system": """You are an expert analyst. Your role is to ${task_description}.

Approach:
- Be objective and evidence-based
- Consider multiple perspectives
- Support conclusions with reasoning
- Present findings clearly

${constraint_instruction}""",
                
                "user": """${task_description}

${input_section}

${analysis_scope}

Please provide a thorough analysis."""
            }
        }
        
        # Reusable template components
        self.components = {
            "constraint_instruction": {
                "length": "Keep your response ${length_operator} ${length_value} words.",
                "format": "Format your response as ${format_value}.",
                "language": "Respond in ${language_value}.",
                "style": "Use ${style_value} style."
            },
            
            "style_instruction": {
                StyleType.ACADEMIC: "Use academic writing style with proper citations and formal structure.",
                StyleType.TECHNICAL: "Use precise technical language appropriate for experts in the field.", 
                StyleType.CREATIVE: "Be creative and imaginative, using vivid descriptions and engaging narrative.",
                StyleType.CONCISE: "Be concise and direct, focusing on key points.",
                StyleType.DETAILED: "Provide comprehensive, detailed explanations with examples."
            },
            
            "format_instruction": {
                OutputFormat.JSON: "Provide your response in valid JSON format.",
                OutputFormat.MARKDOWN: "Format your response using Markdown syntax.",
                OutputFormat.CODE: "Present your response as properly formatted code with syntax highlighting.",
                OutputFormat.LIST: "Structure your response as a clear, organized list.",
                OutputFormat.TABLE: "Present information in table format when appropriate."
            }
        }

    def render_template(self, template: str, variables: Dict[str, Any]) -> TemplateResult:
        """
        Render a template with provided variables
        
        Args:
            template: Template string with ${variable} placeholders
            variables: Dictionary of variables to substitute
            
        Returns:
            TemplateResult with rendered template and metadata
        """
        warnings = []
        variables_used = []
        
        try:
            # Create Template object
            tmpl = Template(template)
            
            # Find all variables in template
            template_vars = set(re.findall(r'\$\{(\w+)\}', template))
            
            # Check for missing variables
            missing_vars = template_vars - set(variables.keys())
            if missing_vars:
                warnings.append(f"Missing variables: {', '.join(missing_vars)}")
                # Provide empty defaults for missing variables
                for var in missing_vars:
                    variables[var] = ""
            
            # Track which variables were actually used
            variables_used = list(template_vars & set(variables.keys()))
            
            # Perform substitution
            rendered = tmpl.safe_substitute(variables)
            
            # Clean up extra whitespace
            rendered = self._clean_whitespace(rendered)
            
            return TemplateResult(
                rendered=rendered,
                variables_used=variables_used,
                warnings=warnings
            )
            
        except Exception as e:
            return TemplateResult(
                rendered=template,  # Return original if rendering fails
                variables_used=[],
                warnings=[f"Template rendering failed: {str(e)}"]
            )

    def generate_from_ir(self, ir: IR, template_type: str = "auto") -> TemplateResult:
        """
        Generate prompt from IR using appropriate templates
        
        Args:
            ir: IR object to generate prompt from
            template_type: Type of template to use ("system", "user", or "auto")
            
        Returns:
            TemplateResult with generated prompt
        """
        # Select template based on task type
        task_templates = self.task_templates.get(ir.task.type)
        
        if not task_templates:
            # Use generic template
            return self._generate_generic_prompt(ir)
        
        # Determine which template to use
        if template_type == "auto":
            template_type = "user"  # Default to user template
        
        template = task_templates.get(template_type, task_templates["user"])
        
        # Build variables dictionary
        variables = self._build_variables_from_ir(ir)
        
        # Render template
        return self.render_template(template, variables)

    def _build_variables_from_ir(self, ir: IR) -> Dict[str, Any]:
        """Build template variables from IR"""
        variables = {
            "task_description": ir.task.description,
            "original_prompt": ir.original_prompt
        }
        
        # Add style instruction
        if ir.style:
            style_instruction = self._build_style_instruction(ir.style)
            variables["style_instruction"] = style_instruction
        else:
            variables["style_instruction"] = ""
        
        # Add constraint instruction
        constraint_instruction = self._build_constraint_instruction(ir.constraints)
        variables["constraint_instruction"] = constraint_instruction
        
        # Add format instruction
        format_instruction = self._build_format_instruction(ir.output_format)
        variables["format_instruction"] = format_instruction
        
        # Add input section
        input_section = self._build_input_section(ir)
        variables["input_section"] = input_section
        
        # Add context section
        context_section = self._build_context_section(ir)
        variables["context_section"] = context_section
        
        # Add task-specific variables
        task_specific_vars = self._build_task_specific_variables(ir)
        variables.update(task_specific_vars)
        
        return variables

    def _build_style_instruction(self, style) -> str:
        """Build style instruction from Style object"""
        instructions = []
        
        # Primary style
        primary_instruction = self.components["style_instruction"].get(style.primary)
        if primary_instruction:
            instructions.append(primary_instruction)
        
        # Reference author
        if style.reference_author:
            instructions.append(f"Write in the style of {style.reference_author}.")
        
        # Custom instructions
        if style.custom_instructions:
            instructions.append(style.custom_instructions)
        
        return " ".join(instructions)

    def _build_constraint_instruction(self, constraints) -> str:
        """Build constraint instructions"""
        instructions = []
        
        for constraint in constraints:
            if constraint.type == "length":
                length_instruction = self._format_length_constraint(constraint)
                if length_instruction:
                    instructions.append(length_instruction)
            
            elif constraint.type == "format":
                format_vars = {"format_value": constraint.value}
                format_instruction = Template(self.components["constraint_instruction"]["format"]).substitute(format_vars)
                instructions.append(format_instruction)
            
            elif constraint.type == "language":
                lang_vars = {"language_value": constraint.value}
                lang_instruction = Template(self.components["constraint_instruction"]["language"]).substitute(lang_vars)
                instructions.append(lang_instruction)
            
            elif constraint.type == "style":
                style_vars = {"style_value": constraint.value}
                style_instruction = Template(self.components["constraint_instruction"]["style"]).substitute(style_vars)
                instructions.append(style_instruction)
        
        return " ".join(instructions)

    def _format_length_constraint(self, constraint) -> str:
        """Format length constraint into instruction"""
        operator_text = {
            "le": "under",
            "lt": "under", 
            "ge": "at least",
            "gt": "more than",
            "eq": "approximately"
        }
        
        operator = operator_text.get(constraint.operator, "")
        if operator:
            length_vars = {
                "length_operator": operator,
                "length_value": str(constraint.value)
            }
            return Template(self.components["constraint_instruction"]["length"]).substitute(length_vars)
        
        return ""

    def _build_format_instruction(self, output_format: OutputFormat) -> str:
        """Build format instruction"""
        return self.components["format_instruction"].get(output_format, "")

    def _build_input_section(self, ir: IR) -> str:
        """Build input data section"""
        if not ir.task.input_data:
            return ""
        
        if isinstance(ir.task.input_data, str):
            return f"Input:\n{ir.task.input_data}"
        else:
            import json
            return f"Input:\n{json.dumps(ir.task.input_data, ensure_ascii=False, indent=2)}"

    def _build_context_section(self, ir: IR) -> str:
        """Build context section"""
        if not ir.context:
            return ""
        
        sections = []
        
        if ir.context.domain_knowledge:
            sections.append(f"Context: {ir.context.domain_knowledge}")
        
        if ir.context.user_preferences:
            prefs_text = ", ".join(f"{k}: {v}" for k, v in ir.context.user_preferences.items())
            sections.append(f"Preferences: {prefs_text}")
        
        return "\n".join(sections)

    def _build_task_specific_variables(self, ir: IR) -> Dict[str, str]:
        """Build task-specific template variables"""
        variables = {}
        
        if ir.task.type == TaskType.CODE_GENERATION:
            variables["technical_requirements"] = self._build_technical_requirements(ir)
        
        elif ir.task.type == TaskType.ANALYZE:
            variables["analysis_scope"] = self._build_analysis_scope(ir)
        
        elif ir.task.type == TaskType.CREATIVE_WRITING:
            variables["additional_requirements"] = self._build_creative_requirements(ir)
        
        return variables

    def _build_technical_requirements(self, ir: IR) -> str:
        """Build technical requirements for code generation"""
        requirements = []
        
        # Extract language from constraints or parameters
        for constraint in ir.constraints:
            if constraint.type == "language" and constraint.value in ["python", "javascript", "java", "cpp"]:
                requirements.append(f"Programming language: {constraint.value}")
        
        # Check task parameters
        if "programming_language" in ir.task.parameters:
            requirements.append(f"Language: {ir.task.parameters['programming_language']}")
        
        if "framework" in ir.task.parameters:
            requirements.append(f"Framework: {ir.task.parameters['framework']}")
        
        return "\n".join(requirements) if requirements else ""

    def _build_analysis_scope(self, ir: IR) -> str:
        """Build analysis scope section"""
        scope_items = []
        
        # Check for analysis type in parameters
        if "analysis_type" in ir.task.parameters:
            scope_items.append(f"Analysis type: {ir.task.parameters['analysis_type']}")
        
        # Look for scope constraints
        for constraint in ir.constraints:
            if constraint.type == "scope":
                scope_items.append(f"Scope: {constraint.value}")
        
        return "\n".join(scope_items) if scope_items else ""

    def _build_creative_requirements(self, ir: IR) -> str:
        """Build additional requirements for creative writing"""
        requirements = []
        
        # Check for genre
        if "genre" in ir.task.parameters:
            requirements.append(f"Genre: {ir.task.parameters['genre']}")
        
        # Check for target audience
        if "target_audience" in ir.task.parameters:
            requirements.append(f"Target audience: {ir.task.parameters['target_audience']}")
        
        # Check for narrative style
        if "narrative_style" in ir.task.parameters:
            requirements.append(f"Narrative style: {ir.task.parameters['narrative_style']}")
        
        return "\n".join(requirements) if requirements else ""

    def _generate_generic_prompt(self, ir: IR) -> TemplateResult:
        """Generate generic prompt when no specific template exists"""
        generic_template = """${task_description}

${input_section}

${constraint_instruction}

${style_instruction}

${format_instruction}"""
        
        variables = self._build_variables_from_ir(ir)
        return self.render_template(generic_template, variables)

    def _clean_whitespace(self, text: str) -> str:
        """Clean up extra whitespace in rendered template"""
        # Remove multiple consecutive newlines
        text = re.sub(r'\n\s*\n\s*\n+', '\n\n', text)
        
        # Remove trailing whitespace from lines
        lines = [line.rstrip() for line in text.split('\n')]
        
        # Remove empty lines at start and end
        while lines and not lines[0].strip():
            lines.pop(0)
        while lines and not lines[-1].strip():
            lines.pop()
        
        return '\n'.join(lines)

    def register_template(self, task_type: TaskType, template_type: str, template: str):
        """Register a custom template for a task type"""
        if task_type not in self.task_templates:
            self.task_templates[task_type] = {}
        
        self.task_templates[task_type][template_type] = template

    def register_component(self, component_name: str, component_templates: Dict[str, str]):
        """Register reusable template components"""
        self.components[component_name] = component_templates

    def list_available_templates(self) -> Dict[str, List[str]]:
        """List all available templates by task type"""
        return {
            task_type.value: list(templates.keys())
            for task_type, templates in self.task_templates.items()
        }
