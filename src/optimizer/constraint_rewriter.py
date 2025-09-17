"""
Constraint Rewriter for Prompt Optimization

This module handles the rewriting and normalization of constraints
to make them more specific and actionable for LLM consumption.
"""

import re
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass

from ..ir import Constraint


@dataclass
class RewriteResult:
    """Result of constraint rewriting operation"""
    constraints: List[Constraint]
    modified: bool
    warnings: List[str]
    debug_info: Dict[str, Any]


class ConstraintRewriter:
    """
    Rewriter for constraint normalization and enhancement
    
    Transforms vague or ambiguous constraints into specific,
    actionable constraints that LLMs can better understand and follow.
    """
    
    def __init__(self):
        # Mapping of vague terms to specific values
        self.length_mappings = {
            "short": {"value": 100, "operator": "le"},
            "brief": {"value": 150, "operator": "le"},
            "concise": {"value": 200, "operator": "le"},
            "medium": {"value": 500, "operator": "le"},
            "long": {"value": 1000, "operator": "le"},
            "detailed": {"value": 1500, "operator": "ge"},
            "comprehensive": {"value": 2000, "operator": "ge"},
            
            # Chinese equivalents
            "简短": {"value": 100, "operator": "le"},
            "简洁": {"value": 200, "operator": "le"},
            "中等": {"value": 500, "operator": "le"},
            "详细": {"value": 1500, "operator": "ge"},
            "完整": {"value": 2000, "operator": "ge"}
        }
        
        # Format standardization
        self.format_mappings = {
            "list format": "list",
            "table format": "table", 
            "json format": "json",
            "markdown format": "markdown",
            "code format": "code",
            "列表格式": "list",
            "表格格式": "table",
            "代码格式": "code"
        }
        
        # Language standardization
        self.language_mappings = {
            "chinese": "zh",
            "english": "en", 
            "japanese": "ja",
            "中文": "zh",
            "英文": "en",
            "英语": "en",
            "日文": "ja",
            "日语": "ja"
        }
        
        # Quality/style mappings
        self.quality_mappings = {
            "high quality": {"type": "quality", "value": "high"},
            "professional": {"type": "quality", "value": "professional"},
            "academic": {"type": "style", "value": "academic"},
            "formal": {"type": "style", "value": "formal"},
            "casual": {"type": "style", "value": "casual"},
            "优质": {"type": "quality", "value": "high"},
            "专业": {"type": "quality", "value": "professional"},
            "学术": {"type": "style", "value": "academic"},
            "正式": {"type": "style", "value": "formal"},
            "随意": {"type": "style", "value": "casual"}
        }

    def rewrite_constraints(self, constraints: List[Constraint]) -> RewriteResult:
        """
        Rewrite and normalize a list of constraints
        
        Args:
            constraints: List of constraints to rewrite
            
        Returns:
            RewriteResult with normalized constraints
        """
        rewritten_constraints = []
        modified = False
        warnings = []
        debug_info = {"transformations": []}
        
        for constraint in constraints:
            rewrite_result = self._rewrite_single_constraint(constraint)
            
            if rewrite_result["modified"]:
                modified = True
                debug_info["transformations"].append({
                    "original": constraint.dict(),
                    "rewritten": rewrite_result["constraint"].dict(),
                    "reason": rewrite_result["reason"]
                })
            
            rewritten_constraints.append(rewrite_result["constraint"])
            
            if rewrite_result["warnings"]:
                warnings.extend(rewrite_result["warnings"])
        
        # Add implied constraints
        implied_constraints = self._add_implied_constraints(rewritten_constraints)
        if implied_constraints:
            rewritten_constraints.extend(implied_constraints)
            modified = True
            debug_info["implied_constraints"] = [c.dict() for c in implied_constraints]
        
        return RewriteResult(
            constraints=rewritten_constraints,
            modified=modified,
            warnings=warnings,
            debug_info=debug_info
        )

    def _rewrite_single_constraint(self, constraint: Constraint) -> Dict[str, Any]:
        """Rewrite a single constraint"""
        result = {
            "constraint": constraint,
            "modified": False,
            "warnings": [],
            "reason": ""
        }
        
        # Create a copy to modify
        new_constraint = Constraint(
            type=constraint.type,
            value=constraint.value,
            operator=constraint.operator
        )
        
        # Rewrite based on constraint type
        if constraint.type == "length":
            rewrite_result = self._rewrite_length_constraint(new_constraint)
        elif constraint.type == "format":
            rewrite_result = self._rewrite_format_constraint(new_constraint)
        elif constraint.type == "language":
            rewrite_result = self._rewrite_language_constraint(new_constraint)
        elif constraint.type == "quality" or constraint.type == "style":
            rewrite_result = self._rewrite_quality_style_constraint(new_constraint)
        else:
            rewrite_result = {"modified": False, "warnings": []}
        
        if rewrite_result["modified"]:
            result["constraint"] = new_constraint
            result["modified"] = True
            result["reason"] = rewrite_result.get("reason", "Normalized constraint value")
        
        if rewrite_result["warnings"]:
            result["warnings"] = rewrite_result["warnings"]
        
        return result

    def _rewrite_length_constraint(self, constraint: Constraint) -> Dict[str, Any]:
        """Rewrite length constraints to be more specific"""
        if isinstance(constraint.value, str):
            value_lower = constraint.value.lower()
            
            # Check for vague length terms
            for term, mapping in self.length_mappings.items():
                if term in value_lower:
                    constraint.value = mapping["value"]
                    constraint.operator = mapping["operator"]
                    return {
                        "modified": True,
                        "reason": f"Converted vague term '{term}' to specific value",
                        "warnings": []
                    }
            
            # Check for numeric patterns in text
            numeric_match = re.search(r'(\d+)', constraint.value)
            if numeric_match:
                constraint.value = int(numeric_match.group(1))
                return {
                    "modified": True,
                    "reason": "Extracted numeric value from text",
                    "warnings": []
                }
        
        # Validate numeric constraints
        if isinstance(constraint.value, (int, float)):
            if constraint.value <= 0:
                return {
                    "modified": False,
                    "warnings": ["Length constraint has non-positive value"]
                }
            
            if constraint.value > 10000:
                return {
                    "modified": False,
                    "warnings": ["Length constraint unusually large (>10000)"]
                }
        
        return {"modified": False, "warnings": []}

    def _rewrite_format_constraint(self, constraint: Constraint) -> Dict[str, Any]:
        """Rewrite format constraints for standardization"""
        if isinstance(constraint.value, str):
            value_lower = constraint.value.lower()
            
            # Normalize format names
            for term, standard_format in self.format_mappings.items():
                if term in value_lower:
                    constraint.value = standard_format
                    return {
                        "modified": True,
                        "reason": f"Normalized format '{term}' to '{standard_format}'",
                        "warnings": []
                    }
            
            # Handle common format variations
            if "列表" in constraint.value or "list" in value_lower:
                constraint.value = "list"
                return {"modified": True, "reason": "Normalized to 'list'", "warnings": []}
        
        return {"modified": False, "warnings": []}

    def _rewrite_language_constraint(self, constraint: Constraint) -> Dict[str, Any]:
        """Rewrite language constraints for standardization"""
        if isinstance(constraint.value, str):
            value_lower = constraint.value.lower()
            
            # Normalize language names
            for term, lang_code in self.language_mappings.items():
                if term in value_lower:
                    constraint.value = lang_code
                    return {
                        "modified": True,
                        "reason": f"Normalized language '{term}' to '{lang_code}'",
                        "warnings": []
                    }
        
        return {"modified": False, "warnings": []}

    def _rewrite_quality_style_constraint(self, constraint: Constraint) -> Dict[str, Any]:
        """Rewrite quality and style constraints"""
        if isinstance(constraint.value, str):
            value_lower = constraint.value.lower()
            
            for term, mapping in self.quality_mappings.items():
                if term in value_lower:
                    constraint.type = mapping["type"]
                    constraint.value = mapping["value"]
                    return {
                        "modified": True,
                        "reason": f"Normalized quality/style term '{term}'",
                        "warnings": []
                    }
        
        return {"modified": False, "warnings": []}

    def _add_implied_constraints(self, constraints: List[Constraint]) -> List[Constraint]:
        """Add constraints that are implied by existing ones"""
        implied = []
        
        # Check if we have format constraints that imply structure
        format_constraints = [c for c in constraints if c.type == "format"]
        length_constraints = [c for c in constraints if c.type == "length"]
        
        for format_constraint in format_constraints:
            if format_constraint.value in ["json", "table"]:
                # JSON and table formats imply structured output
                if not any(c.type == "structure" for c in constraints):
                    implied.append(Constraint(
                        type="structure",
                        value="required",
                        operator="eq"
                    ))
            
            elif format_constraint.value == "code":
                # Code format implies syntax highlighting might be needed
                if not any(c.type == "syntax" for c in constraints):
                    implied.append(Constraint(
                        type="syntax",
                        value="highlight",
                        operator="eq"
                    ))
        
        # If we have very short length constraints, imply conciseness
        for length_constraint in length_constraints:
            if (isinstance(length_constraint.value, (int, float)) and 
                length_constraint.value <= 50 and 
                length_constraint.operator in ["le", "lt"]):
                
                if not any(c.type == "style" for c in constraints):
                    implied.append(Constraint(
                        type="style",
                        value="concise",
                        operator="eq"
                    ))
                    break
        
        # If we have academic style, imply formal language
        academic_constraints = [c for c in constraints if 
                              c.type == "style" and c.value == "academic"]
        if academic_constraints:
            if not any(c.type == "formality" for c in constraints):
                implied.append(Constraint(
                    type="formality",
                    value="formal",
                    operator="eq"
                ))
        
        return implied

    def validate_constraint_logic(self, constraints: List[Constraint]) -> List[str]:
        """Validate the logical consistency of constraints"""
        issues = []
        
        # Group constraints by type
        by_type = {}
        for constraint in constraints:
            if constraint.type not in by_type:
                by_type[constraint.type] = []
            by_type[constraint.type].append(constraint)
        
        # Check length constraint logic
        if "length" in by_type:
            length_issues = self._validate_length_constraints(by_type["length"])
            issues.extend(length_issues)
        
        # Check format constraints
        if "format" in by_type:
            format_issues = self._validate_format_constraints(by_type["format"])
            issues.extend(format_issues)
        
        # Check style consistency
        style_types = ["style", "formality", "quality"]
        style_constraints = []
        for style_type in style_types:
            if style_type in by_type:
                style_constraints.extend(by_type[style_type])
        
        if len(style_constraints) > 1:
            style_issues = self._validate_style_consistency(style_constraints)
            issues.extend(style_issues)
        
        return issues

    def _validate_length_constraints(self, length_constraints: List[Constraint]) -> List[str]:
        """Validate length constraint logic"""
        issues = []
        
        min_vals = []
        max_vals = []
        eq_vals = []
        
        for constraint in length_constraints:
            if isinstance(constraint.value, (int, float)):
                if constraint.operator in ["ge", "gt"]:
                    min_vals.append(constraint.value)
                elif constraint.operator in ["le", "lt"]:
                    max_vals.append(constraint.value)
                elif constraint.operator == "eq":
                    eq_vals.append(constraint.value)
        
        # Check for impossible constraints
        if min_vals and max_vals:
            max_min = max(min_vals)
            min_max = min(max_vals)
            if max_min >= min_max:
                issues.append(f"Impossible length constraint: min {max_min} >= max {min_max}")
        
        # Check equality constraints against ranges
        for eq_val in eq_vals:
            if min_vals and eq_val < min(min_vals):
                issues.append(f"Length equality {eq_val} conflicts with minimum {min(min_vals)}")
            if max_vals and eq_val > max(max_vals):
                issues.append(f"Length equality {eq_val} conflicts with maximum {max(max_vals)}")
        
        return issues

    def _validate_format_constraints(self, format_constraints: List[Constraint]) -> List[str]:
        """Validate format constraints"""
        issues = []
        
        # Check for conflicting formats
        format_values = [c.value for c in format_constraints if c.operator == "eq"]
        if len(set(format_values)) > 1:
            issues.append(f"Conflicting format requirements: {', '.join(format_values)}")
        
        return issues

    def _validate_style_consistency(self, style_constraints: List[Constraint]) -> List[str]:
        """Validate style constraint consistency"""
        issues = []
        
        # Define incompatible style combinations
        incompatible_styles = [
            ("formal", "casual"),
            ("academic", "casual"),
            ("concise", "detailed"),
            ("simple", "complex")
        ]
        
        style_values = [c.value for c in style_constraints]
        
        for style1, style2 in incompatible_styles:
            if style1 in style_values and style2 in style_values:
                issues.append(f"Incompatible style requirements: {style1} and {style2}")
        
        return issues
