"""
Main Optimizer for Prompt Intermediate Representation

This module provides the core optimization engine that transforms and enhances
parsed prompts for better LLM consumption.
"""

from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass
import copy

from ..ir import IR, Constraint, Style, TaskType, StyleType
from .constraint_rewriter import ConstraintRewriter
from .context_enhancer import ContextEnhancer


@dataclass
class OptimizationResult:
    """Result of optimization process"""
    optimized_ir: IR
    applied_optimizations: List[str]
    improvement_score: float
    warnings: List[str]
    debug_info: Dict[str, Any]


class PromptOptimizer:
    """
    Main optimizer class for enhancing IR representations
    
    Applies various optimization strategies to improve prompt quality,
    clarity, and effectiveness for LLM consumption.
    """
    
    def __init__(self, enable_llm_optimization: bool = False):
        self.enable_llm_optimization = enable_llm_optimization
        self.constraint_rewriter = ConstraintRewriter()
        self.context_enhancer = ContextEnhancer()
        
        # Optimization strategies
        self.optimization_strategies = [
            self._optimize_constraints,
            self._optimize_task_clarity,
            self._optimize_style_consistency,
            self._optimize_output_format,
            self._optimize_context
        ]

    def optimize(self, ir: IR) -> OptimizationResult:
        """
        Optimize the given IR for better LLM performance
        
        Args:
            ir: Input IR to optimize
            
        Returns:
            OptimizationResult with optimized IR and metadata
        """
        # Create a deep copy to avoid mutating the original
        optimized_ir = copy.deepcopy(ir)
        applied_optimizations = []
        warnings = []
        debug_info = {}
        
        initial_score = self._calculate_quality_score(ir)
        
        # Apply optimization strategies
        for strategy in self.optimization_strategies:
            try:
                optimization_name = strategy.__name__
                result = strategy(optimized_ir)
                
                if result["applied"]:
                    applied_optimizations.append(optimization_name)
                    optimized_ir.optimize_flag(optimization_name)
                    
                if result.get("warnings"):
                    warnings.extend(result["warnings"])
                    
                debug_info[optimization_name] = result.get("debug", {})
                
            except Exception as e:
                warnings.append(f"Optimization {strategy.__name__} failed: {str(e)}")
        
        # Calculate improvement
        final_score = self._calculate_quality_score(optimized_ir)
        improvement_score = final_score - initial_score
        
        return OptimizationResult(
            optimized_ir=optimized_ir,
            applied_optimizations=applied_optimizations,
            improvement_score=improvement_score,
            warnings=warnings,
            debug_info=debug_info
        )

    def _optimize_constraints(self, ir: IR) -> Dict[str, Any]:
        """Optimize and rewrite constraints for clarity"""
        original_constraints = len(ir.constraints)
        warnings = []
        applied = False
        
        # Use constraint rewriter
        rewrite_result = self.constraint_rewriter.rewrite_constraints(ir.constraints)
        
        if rewrite_result.modified:
            ir.constraints = rewrite_result.constraints
            applied = True
            warnings.extend(rewrite_result.warnings)
        
        # Remove duplicate constraints
        unique_constraints = []
        seen_constraints = set()
        
        for constraint in ir.constraints:
            constraint_key = (constraint.type, str(constraint.value), constraint.operator)
            if constraint_key not in seen_constraints:
                unique_constraints.append(constraint)
                seen_constraints.add(constraint_key)
            else:
                applied = True
        
        if len(unique_constraints) < len(ir.constraints):
            ir.constraints = unique_constraints
            applied = True
        
        # Resolve conflicting constraints
        conflicts = self._resolve_constraint_conflicts(ir)
        if conflicts["resolved"]:
            applied = True
            warnings.extend(conflicts["warnings"])
        
        return {
            "applied": applied,
            "warnings": warnings,
            "debug": {
                "original_count": original_constraints,
                "final_count": len(ir.constraints),
                "removed_duplicates": original_constraints - len(ir.constraints)
            }
        }

    def _optimize_task_clarity(self, ir: IR) -> Dict[str, Any]:
        """Optimize task description for clarity and specificity"""
        original_description = ir.task.description
        applied = False
        warnings = []
        
        # Enhance task description based on type
        enhanced_description = self._enhance_task_description(ir.task)
        
        if enhanced_description != original_description:
            ir.task.description = enhanced_description
            applied = True
        
        # Add missing parameters based on task type
        added_params = self._add_default_parameters(ir.task)
        if added_params:
            applied = True
        
        return {
            "applied": applied,
            "warnings": warnings,
            "debug": {
                "original_description": original_description,
                "enhanced_description": ir.task.description,
                "added_parameters": added_params
            }
        }

    def _optimize_style_consistency(self, ir: IR) -> Dict[str, Any]:
        """Ensure style consistency and add missing style information"""
        applied = False
        warnings = []
        
        # If no style is specified, infer from task type
        if not ir.style:
            inferred_style = self._infer_style_from_task(ir.task)
            if inferred_style:
                ir.style = inferred_style
                applied = True
        
        # Check for style conflicts
        if ir.style:
            conflicts = self._check_style_conflicts(ir.style)
            if conflicts:
                warnings.extend(conflicts)
        
        return {
            "applied": applied,
            "warnings": warnings,
            "debug": {
                "has_style": ir.style is not None,
                "inferred_style": applied
            }
        }

    def _optimize_output_format(self, ir: IR) -> Dict[str, Any]:
        """Optimize output format based on task and constraints"""
        original_format = ir.output_format
        applied = False
        warnings = []
        
        # Suggest better output format based on task type
        suggested_format = self._suggest_output_format(ir)
        
        if suggested_format != original_format:
            ir.output_format = suggested_format
            applied = True
        
        # Check format compatibility with constraints
        format_issues = self._check_format_compatibility(ir)
        if format_issues:
            warnings.extend(format_issues)
        
        return {
            "applied": applied,
            "warnings": warnings,
            "debug": {
                "original_format": original_format,
                "suggested_format": ir.output_format
            }
        }

    def _optimize_context(self, ir: IR) -> Dict[str, Any]:
        """Enhance context information"""
        applied = False
        warnings = []
        
        # Use context enhancer
        if ir.context:
            enhancement_result = self.context_enhancer.enhance_context(ir.context, ir.task)
            if enhancement_result.enhanced:
                applied = True
                warnings.extend(enhancement_result.warnings)
        
        return {
            "applied": applied,
            "warnings": warnings,
            "debug": {
                "has_context": ir.context is not None
            }
        }

    def _enhance_task_description(self, task) -> str:
        """Enhance task description for better clarity"""
        description = task.description.strip()
        
        # Add specific improvements based on task type
        if task.type == TaskType.CREATIVE_WRITING:
            if "story" in description.lower() or "故事" in description:
                if "plot" not in description.lower() and "情节" not in description:
                    description += " with engaging plot and characters"
        
        elif task.type == TaskType.SUMMARIZE:
            if "key points" not in description.lower() and "要点" not in description:
                description += ", focusing on key points and main ideas"
        
        elif task.type == TaskType.CODE_GENERATION:
            if "function" not in description.lower() and "函数" not in description:
                description += " with proper documentation and error handling"
        
        return description

    def _add_default_parameters(self, task) -> List[str]:
        """Add default parameters based on task type"""
        added_params = []
        
        # Default parameters for different task types
        defaults = {
            TaskType.CREATIVE_WRITING: {
                "include_dialogue": True,
                "narrative_style": "third_person"
            },
            TaskType.SUMMARIZE: {
                "include_main_points": True,
                "preserve_tone": True
            },
            TaskType.CODE_GENERATION: {
                "include_comments": True,
                "include_error_handling": True
            }
        }
        
        if task.type in defaults:
            for param, value in defaults[task.type].items():
                if param not in task.parameters:
                    task.parameters[param] = value
                    added_params.append(param)
        
        return added_params

    def _infer_style_from_task(self, task) -> Optional[Style]:
        """Infer appropriate style based on task type"""
        style_mapping = {
            TaskType.CREATIVE_WRITING: StyleType.CREATIVE,
            TaskType.ANALYZE: StyleType.TECHNICAL,
            TaskType.CODE_GENERATION: StyleType.TECHNICAL,
            TaskType.SUMMARIZE: StyleType.CONCISE,
            TaskType.QUESTION_ANSWERING: StyleType.INFORMATIONAL
        }
        
        if task.type in style_mapping:
            return Style(primary=style_mapping[task.type])
        
        return None

    def _check_style_conflicts(self, style: Style) -> List[str]:
        """Check for conflicting style specifications"""
        conflicts = []
        
        # Check for contradictory primary and secondary styles
        if style.secondary:
            conflicting_pairs = [
                (StyleType.CONCISE, StyleType.DETAILED),
                (StyleType.FORMAL, StyleType.INFORMAL),
                (StyleType.TECHNICAL, StyleType.CREATIVE)
            ]
            
            for primary, secondary in conflicting_pairs:
                if (style.primary == primary and style.secondary == secondary) or \
                   (style.primary == secondary and style.secondary == primary):
                    conflicts.append(f"Conflicting styles: {primary} and {secondary}")
        
        return conflicts

    def _suggest_output_format(self, ir: IR):
        """Suggest optimal output format based on task and constraints"""
        # Check constraints for format hints
        for constraint in ir.constraints:
            if constraint.type == "format":
                # Keep explicit format constraints
                return ir.output_format
        
        # Suggest based on task type
        format_suggestions = {
            TaskType.CODE_GENERATION: "code",
            TaskType.ANALYZE: "markdown", 
            TaskType.SUMMARIZE: "markdown",
            TaskType.QUESTION_ANSWERING: "text"
        }
        
        if ir.task.type in format_suggestions:
            from ..ir import OutputFormat
            suggested = format_suggestions[ir.task.type]
            try:
                return OutputFormat(suggested)
            except ValueError:
                return ir.output_format
        
        return ir.output_format

    def _check_format_compatibility(self, ir: IR) -> List[str]:
        """Check if output format is compatible with constraints"""
        issues = []
        
        # Check if structured formats conflict with length constraints
        structured_formats = ["json", "table", "list"]
        if ir.output_format.value in structured_formats:
            length_constraints = ir.get_constraints_by_type("length")
            if length_constraints:
                issues.append(f"Length constraints may not apply well to {ir.output_format.value} format")
        
        return issues

    def _resolve_constraint_conflicts(self, ir: IR) -> Dict[str, Any]:
        """Resolve conflicting constraints"""
        resolved = False
        warnings = []
        
        # Group constraints by type
        constraint_groups = {}
        for constraint in ir.constraints:
            if constraint.type not in constraint_groups:
                constraint_groups[constraint.type] = []
            constraint_groups[constraint.type].append(constraint)
        
        # Check for conflicts in each group
        for constraint_type, constraints in constraint_groups.items():
            if len(constraints) > 1 and constraint_type == "length":
                # Resolve length constraint conflicts
                resolved_constraints = self._resolve_length_conflicts(constraints)
                if len(resolved_constraints) < len(constraints):
                    # Update IR constraints
                    new_constraints = [c for c in ir.constraints if c.type != "length"]
                    new_constraints.extend(resolved_constraints)
                    ir.constraints = new_constraints
                    resolved = True
                    warnings.append(f"Resolved {len(constraints) - len(resolved_constraints)} conflicting length constraints")
        
        return {
            "resolved": resolved,
            "warnings": warnings
        }

    def _resolve_length_conflicts(self, constraints: List[Constraint]) -> List[Constraint]:
        """Resolve conflicting length constraints"""
        # Separate min and max constraints
        min_constraints = [c for c in constraints if c.operator in ["ge", "gt"]]
        max_constraints = [c for c in constraints if c.operator in ["le", "lt"]]
        eq_constraints = [c for c in constraints if c.operator == "eq"]
        
        resolved = []
        
        # If there are equality constraints, use the most reasonable one
        if eq_constraints:
            resolved.append(min(eq_constraints, key=lambda x: x.value))
        else:
            # Keep the most restrictive min and max
            if min_constraints:
                resolved.append(max(min_constraints, key=lambda x: x.value))
            if max_constraints:
                resolved.append(min(max_constraints, key=lambda x: x.value))
        
        return resolved

    def _calculate_quality_score(self, ir: IR) -> float:
        """Calculate a quality score for the IR"""
        score = 0.0
        
        # Base score for having a task
        score += 0.2
        
        # Score for task description quality
        if ir.task.description and len(ir.task.description.strip()) > 10:
            score += 0.2
        
        # Score for having constraints
        if ir.constraints:
            score += 0.1 * min(len(ir.constraints), 5)  # Cap at 5 constraints
        
        # Score for having style
        if ir.style:
            score += 0.2
        
        # Score for having context
        if ir.context:
            score += 0.1
        
        # Score for constraint clarity
        clear_constraints = sum(1 for c in ir.constraints if c.type in ["length", "format", "language"])
        score += 0.05 * clear_constraints
        
        # Penalty for conflicts
        validation_issues = ir.validate_constraints()
        score -= 0.1 * len(validation_issues)
        
        return max(0.0, min(1.0, score))
