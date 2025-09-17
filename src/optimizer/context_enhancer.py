"""
Context Enhancer for Prompt Optimization

This module enhances context information to provide better background
and situational awareness for LLM processing.
"""

from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass
from datetime import datetime

from ..ir import Context, Task, TaskType


@dataclass
class EnhancementResult:
    """Result of context enhancement operation"""
    enhanced: bool
    warnings: List[str]
    additions: Dict[str, Any]
    debug_info: Dict[str, Any]


class ContextEnhancer:
    """
    Context enhancer for improving prompt context information
    
    Analyzes tasks and existing context to add relevant background
    information, user preferences, and domain-specific knowledge.
    """
    
    def __init__(self):
        # Domain knowledge mappings
        self.domain_knowledge = {
            TaskType.CREATIVE_WRITING: {
                "elements": ["plot", "character development", "setting", "theme", "conflict"],
                "techniques": ["show don't tell", "dialogue", "pacing", "point of view"],
                "considerations": ["target audience", "genre conventions", "narrative structure"]
            },
            TaskType.CODE_GENERATION: {
                "principles": ["clean code", "DRY principle", "SOLID principles", "error handling"],
                "considerations": ["performance", "maintainability", "documentation", "testing"],
                "best_practices": ["meaningful variable names", "proper indentation", "comments"]
            },
            TaskType.SUMMARIZE: {
                "techniques": ["identify key points", "maintain original tone", "logical structure"],
                "considerations": ["target length", "audience knowledge level", "purpose"],
                "elements": ["main ideas", "supporting details", "conclusions"]
            },
            TaskType.ANALYZE: {
                "methods": ["systematic approach", "evidence-based reasoning", "multiple perspectives"],
                "considerations": ["objectivity", "comprehensiveness", "logical flow"],
                "elements": ["assumptions", "evidence", "implications", "conclusions"]
            },
            TaskType.TRANSLATE: {
                "principles": ["accuracy", "cultural sensitivity", "natural flow"],
                "considerations": ["context preservation", "idiom adaptation", "register matching"],
                "elements": ["literal meaning", "cultural context", "tone preservation"]
            }
        }
        
        # Common user preferences by task type
        self.default_preferences = {
            TaskType.CREATIVE_WRITING: {
                "creativity_level": "high",
                "originality": "preferred",
                "emotional_engagement": "important"
            },
            TaskType.CODE_GENERATION: {
                "code_style": "clean",
                "documentation": "comprehensive", 
                "error_handling": "robust"
            },
            TaskType.SUMMARIZE: {
                "clarity": "essential",
                "completeness": "balanced",
                "conciseness": "important"
            },
            TaskType.ANALYZE: {
                "objectivity": "critical",
                "depth": "thorough",
                "evidence": "required"
            }
        }
        
        # Context quality indicators
        self.quality_indicators = {
            "conversation_history": 0.2,
            "user_preferences": 0.3,
            "domain_knowledge": 0.3,
            "external_data": 0.2
        }

    def enhance_context(self, context: Context, task: Task) -> EnhancementResult:
        """
        Enhance context information for better LLM understanding
        
        Args:
            context: Existing context to enhance
            task: Task for which context is being enhanced
            
        Returns:
            EnhancementResult with enhancement details
        """
        enhanced = False
        warnings = []
        additions = {}
        debug_info = {}
        
        # Add domain-specific knowledge
        domain_result = self._add_domain_knowledge(context, task)
        if domain_result["added"]:
            enhanced = True
            additions.update(domain_result["additions"])
            debug_info["domain_knowledge"] = domain_result["debug"]
        
        # Enhance user preferences
        prefs_result = self._enhance_user_preferences(context, task)
        if prefs_result["added"]:
            enhanced = True
            additions.update(prefs_result["additions"])
            debug_info["user_preferences"] = prefs_result["debug"]
        
        # Add contextual metadata
        metadata_result = self._add_contextual_metadata(context, task)
        if metadata_result["added"]:
            enhanced = True
            additions.update(metadata_result["additions"])
            debug_info["metadata"] = metadata_result["debug"]
        
        # Validate and optimize context
        validation_result = self._validate_context(context)
        warnings.extend(validation_result["warnings"])
        debug_info["validation"] = validation_result["debug"]
        
        return EnhancementResult(
            enhanced=enhanced,
            warnings=warnings,
            additions=additions,
            debug_info=debug_info
        )

    def _add_domain_knowledge(self, context: Context, task: Task) -> Dict[str, Any]:
        """Add domain-specific knowledge to context"""
        result = {"added": False, "additions": {}, "debug": {}}
        
        if task.type in self.domain_knowledge:
            knowledge = self.domain_knowledge[task.type]
            
            # Add domain knowledge if not already present
            if not context.domain_knowledge:
                context.domain_knowledge = self._format_domain_knowledge(knowledge)
                result["added"] = True
                result["additions"]["domain_knowledge"] = context.domain_knowledge
                result["debug"]["source"] = f"Added knowledge for {task.type.value}"
            else:
                # Enhance existing domain knowledge
                enhanced_knowledge = self._merge_domain_knowledge(
                    context.domain_knowledge, knowledge
                )
                if enhanced_knowledge != context.domain_knowledge:
                    context.domain_knowledge = enhanced_knowledge
                    result["added"] = True
                    result["additions"]["enhanced_domain_knowledge"] = enhanced_knowledge
                    result["debug"]["source"] = "Enhanced existing domain knowledge"
        
        return result

    def _enhance_user_preferences(self, context: Context, task: Task) -> Dict[str, Any]:
        """Enhance user preferences based on task type"""
        result = {"added": False, "additions": {}, "debug": {}}
        
        if task.type in self.default_preferences:
            default_prefs = self.default_preferences[task.type]
            
            # Add missing preferences
            added_prefs = {}
            for pref_key, pref_value in default_prefs.items():
                if pref_key not in context.user_preferences:
                    context.user_preferences[pref_key] = pref_value
                    added_prefs[pref_key] = pref_value
                    result["added"] = True
            
            if added_prefs:
                result["additions"]["user_preferences"] = added_prefs
                result["debug"]["added_preferences"] = list(added_prefs.keys())
        
        # Add task-specific preferences based on parameters
        task_prefs = self._infer_preferences_from_task(task)
        if task_prefs:
            for pref_key, pref_value in task_prefs.items():
                if pref_key not in context.user_preferences:
                    context.user_preferences[pref_key] = pref_value
                    result["added"] = True
            
            if task_prefs:
                result["additions"]["inferred_preferences"] = task_prefs
                result["debug"]["inferred_from_task"] = list(task_prefs.keys())
        
        return result

    def _add_contextual_metadata(self, context: Context, task: Task) -> Dict[str, Any]:
        """Add contextual metadata for better understanding"""
        result = {"added": False, "additions": {}, "debug": {}}
        
        metadata_additions = {}
        
        # Add task complexity estimation
        complexity = self._estimate_task_complexity(task)
        if complexity:
            metadata_additions["task_complexity"] = complexity
            result["added"] = True
        
        # Add estimated processing time
        processing_time = self._estimate_processing_time(task)
        if processing_time:
            metadata_additions["estimated_processing_time"] = processing_time
            result["added"] = True
        
        # Add relevant domain tags
        domain_tags = self._generate_domain_tags(task)
        if domain_tags:
            metadata_additions["domain_tags"] = domain_tags
            result["added"] = True
        
        # Add quality expectations
        quality_expectations = self._generate_quality_expectations(task)
        if quality_expectations:
            metadata_additions["quality_expectations"] = quality_expectations
            result["added"] = True
        
        # Update context external_data
        if metadata_additions:
            if not context.external_data:
                context.external_data = {}
            
            context.external_data.update(metadata_additions)
            result["additions"] = metadata_additions
            result["debug"]["metadata_count"] = len(metadata_additions)
        
        return result

    def _format_domain_knowledge(self, knowledge: Dict[str, Any]) -> str:
        """Format domain knowledge into a readable string"""
        formatted_parts = []
        
        for category, items in knowledge.items():
            if isinstance(items, list):
                formatted_parts.append(f"{category.title()}: {', '.join(items)}")
            else:
                formatted_parts.append(f"{category.title()}: {items}")
        
        return "; ".join(formatted_parts)

    def _merge_domain_knowledge(self, existing: str, new_knowledge: Dict[str, Any]) -> str:
        """Merge new domain knowledge with existing knowledge"""
        # Simple implementation: append new knowledge
        new_formatted = self._format_domain_knowledge(new_knowledge)
        return f"{existing}; {new_formatted}"

    def _infer_preferences_from_task(self, task: Task) -> Dict[str, Any]:
        """Infer user preferences from task parameters"""
        preferences = {}
        
        # Check task parameters for preference hints
        if "style" in task.parameters:
            preferences["output_style"] = task.parameters["style"]
        
        if "length" in task.parameters:
            length_value = task.parameters["length"]
            if isinstance(length_value, str):
                if "short" in length_value.lower() or "brief" in length_value.lower():
                    preferences["verbosity"] = "low"
                elif "detailed" in length_value.lower() or "comprehensive" in length_value.lower():
                    preferences["verbosity"] = "high"
        
        # Infer from task description
        description_lower = task.description.lower()
        if "creative" in description_lower or "imaginative" in description_lower:
            preferences["creativity_level"] = "high"
        
        if "professional" in description_lower or "formal" in description_lower:
            preferences["formality"] = "high"
        
        if "simple" in description_lower or "basic" in description_lower:
            preferences["complexity"] = "low"
        elif "advanced" in description_lower or "sophisticated" in description_lower:
            preferences["complexity"] = "high"
        
        return preferences

    def _estimate_task_complexity(self, task: Task) -> Optional[str]:
        """Estimate the complexity level of a task"""
        # Base complexity by task type
        complexity_base = {
            TaskType.GENERATE_TEXT: "medium",
            TaskType.CREATIVE_WRITING: "high",
            TaskType.CODE_GENERATION: "high",
            TaskType.ANALYZE: "high",
            TaskType.SUMMARIZE: "low",
            TaskType.TRANSLATE: "medium",
            TaskType.QUESTION_ANSWERING: "low"
        }
        
        base_complexity = complexity_base.get(task.type, "medium")
        
        # Adjust based on description complexity
        description_lower = task.description.lower()
        complexity_indicators = {
            "high": ["complex", "sophisticated", "advanced", "comprehensive", "detailed", "thorough"],
            "low": ["simple", "basic", "brief", "quick", "straightforward"]
        }
        
        for level, indicators in complexity_indicators.items():
            if any(indicator in description_lower for indicator in indicators):
                return level
        
        return base_complexity

    def _estimate_processing_time(self, task: Task) -> Optional[str]:
        """Estimate processing time category"""
        # Base time estimates by task type
        time_estimates = {
            TaskType.QUESTION_ANSWERING: "quick",
            TaskType.SUMMARIZE: "quick", 
            TaskType.TRANSLATE: "medium",
            TaskType.GENERATE_TEXT: "medium",
            TaskType.CREATIVE_WRITING: "long",
            TaskType.CODE_GENERATION: "long",
            TaskType.ANALYZE: "long"
        }
        
        return time_estimates.get(task.type, "medium")

    def _generate_domain_tags(self, task: Task) -> List[str]:
        """Generate relevant domain tags for the task"""
        tags = []
        
        # Add task type as primary tag
        tags.append(task.type.value)
        
        # Extract domain from task description
        description_lower = task.description.lower()
        
        domain_keywords = {
            "technology": ["tech", "software", "programming", "code", "algorithm", "data"],
            "science": ["scientific", "research", "experiment", "analysis", "study"],
            "business": ["business", "marketing", "finance", "management", "strategy"],
            "education": ["education", "learning", "teaching", "academic", "study"],
            "creative": ["creative", "art", "design", "story", "narrative", "fiction"],
            "health": ["health", "medical", "healthcare", "medicine", "wellness"],
            "legal": ["legal", "law", "court", "regulation", "compliance"]
        }
        
        for domain, keywords in domain_keywords.items():
            if any(keyword in description_lower for keyword in keywords):
                tags.append(domain)
        
        return tags

    def _generate_quality_expectations(self, task: Task) -> Dict[str, str]:
        """Generate quality expectations for the task"""
        expectations = {}
        
        # Base expectations by task type
        if task.type == TaskType.CREATIVE_WRITING:
            expectations = {
                "originality": "high",
                "engagement": "required",
                "coherence": "essential"
            }
        elif task.type == TaskType.CODE_GENERATION:
            expectations = {
                "correctness": "critical",
                "readability": "high",
                "efficiency": "important"
            }
        elif task.type == TaskType.ANALYZE:
            expectations = {
                "accuracy": "critical",
                "objectivity": "required",
                "thoroughness": "high"
            }
        elif task.type == TaskType.SUMMARIZE:
            expectations = {
                "completeness": "required",
                "clarity": "essential",
                "conciseness": "important"
            }
        
        return expectations

    def _validate_context(self, context: Context) -> Dict[str, Any]:
        """Validate context quality and completeness"""
        warnings = []
        debug_info = {}
        
        # Check context completeness
        completeness_score = 0.0
        
        if context.conversation_history:
            completeness_score += self.quality_indicators["conversation_history"]
            debug_info["has_conversation_history"] = True
        
        if context.user_preferences:
            completeness_score += self.quality_indicators["user_preferences"]
            debug_info["preference_count"] = len(context.user_preferences)
        
        if context.domain_knowledge:
            completeness_score += self.quality_indicators["domain_knowledge"]
            debug_info["has_domain_knowledge"] = True
        
        if context.external_data:
            completeness_score += self.quality_indicators["external_data"]
            debug_info["external_data_keys"] = list(context.external_data.keys())
        
        debug_info["completeness_score"] = completeness_score
        
        # Generate warnings for low completeness
        if completeness_score < 0.3:
            warnings.append("Context is sparse - may affect output quality")
        
        if not context.user_preferences:
            warnings.append("No user preferences specified - using defaults")
        
        # Check for potential issues
        if context.conversation_history and len(context.conversation_history) > 20:
            warnings.append("Long conversation history may affect processing performance")
        
        return {
            "warnings": warnings,
            "debug": debug_info
        }

    def get_context_quality_score(self, context: Context) -> float:
        """Calculate a quality score for the context"""
        score = 0.0
        
        # Score each component
        if context.conversation_history:
            # Score based on history length and recency
            history_score = min(len(context.conversation_history) / 10, 1.0)
            score += history_score * self.quality_indicators["conversation_history"]
        
        if context.user_preferences:
            # Score based on number of preferences
            prefs_score = min(len(context.user_preferences) / 5, 1.0)
            score += prefs_score * self.quality_indicators["user_preferences"]
        
        if context.domain_knowledge:
            # Score based on knowledge length (proxy for detail)
            knowledge_score = min(len(context.domain_knowledge) / 200, 1.0)
            score += knowledge_score * self.quality_indicators["domain_knowledge"]
        
        if context.external_data:
            # Score based on external data richness
            data_score = min(len(context.external_data) / 3, 1.0)
            score += data_score * self.quality_indicators["external_data"]
        
        return min(score, 1.0)
