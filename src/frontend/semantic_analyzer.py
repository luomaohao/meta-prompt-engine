"""
Semantic Analyzer for Advanced Prompt Understanding

This module provides semantic analysis capabilities to understand the deeper
meaning and intent of prompts beyond simple pattern matching.
"""

import re
from typing import Optional, List, Dict, Any, Tuple
from enum import Enum

from ..ir import TaskType, StyleType


class IntentCategory(str, Enum):
    """Categories of user intent"""
    CREATIVE = "creative"
    ANALYTICAL = "analytical"
    INFORMATIONAL = "informational"
    INSTRUCTIONAL = "instructional"
    CONVERSATIONAL = "conversational"


class SemanticAnalyzer:
    """
    Semantic analyzer for understanding prompt intent and context
    
    Uses linguistic analysis and semantic rules to extract meaning
    from natural language prompts.
    """
    
    def __init__(self):
        # Semantic keyword mappings
        self.semantic_keywords = {
            TaskType.CREATIVE_WRITING: {
                "zh": ["故事", "小说", "诗歌", "剧本", "创作", "想象", "虚构", "文学", "叙述"],
                "en": ["story", "novel", "poem", "script", "creative", "fiction", "narrative", "literature", "tale"]
            },
            TaskType.SUMMARIZE: {
                "zh": ["总结", "概括", "摘要", "归纳", "简化", "提炼", "浓缩"],
                "en": ["summary", "summarize", "abstract", "condensed", "brief", "overview", "digest"]
            },
            TaskType.ANALYZE: {
                "zh": ["分析", "解析", "研究", "探讨", "调查", "检查", "评估", "审查"],
                "en": ["analyze", "analysis", "examine", "study", "investigate", "assess", "evaluate", "review"]
            },
            TaskType.CODE_GENERATION: {
                "zh": ["代码", "程序", "函数", "算法", "编程", "开发", "实现", "脚本"],
                "en": ["code", "program", "function", "algorithm", "programming", "development", "implement", "script"]
            },
            TaskType.TRANSLATE: {
                "zh": ["翻译", "译成", "转换", "改写", "转译"],
                "en": ["translate", "translation", "convert", "transform", "interpret"]
            },
            TaskType.QUESTION_ANSWERING: {
                "zh": ["什么是", "如何", "为什么", "哪里", "什么时候", "谁", "解释", "说明"],
                "en": ["what is", "how", "why", "where", "when", "who", "explain", "describe"]
            }
        }
        
        # Intent indicators
        self.intent_indicators = {
            IntentCategory.CREATIVE: {
                "zh": ["创意", "想象", "艺术", "美感", "灵感", "原创"],
                "en": ["creative", "imaginative", "artistic", "original", "inspiration", "innovative"]
            },
            IntentCategory.ANALYTICAL: {
                "zh": ["逻辑", "理性", "科学", "系统", "方法", "深入"],
                "en": ["logical", "rational", "scientific", "systematic", "methodical", "thorough"]
            },
            IntentCategory.INFORMATIONAL: {
                "zh": ["信息", "知识", "事实", "数据", "资料", "内容"],
                "en": ["information", "knowledge", "facts", "data", "content", "details"]
            }
        }
        
        # Context clues for better understanding
        self.context_clues = {
            "urgency": {
                "zh": ["急", "快", "马上", "立即", "尽快", "紧急"],
                "en": ["urgent", "quick", "immediately", "asap", "fast", "emergency"]
            },
            "quality": {
                "zh": ["高质量", "优质", "精品", "专业", "优秀", "完美"],
                "en": ["high quality", "professional", "excellent", "perfect", "premium", "top"]
            },
            "length": {
                "zh": ["详细", "简短", "长篇", "简洁", "完整"],
                "en": ["detailed", "brief", "lengthy", "concise", "complete"]
            }
        }

    def analyze_task_type(self, prompt: str) -> Optional[TaskType]:
        """
        Analyze prompt to determine the most likely task type
        
        Args:
            prompt: Input prompt text
            
        Returns:
            Most likely TaskType or None if unclear
        """
        prompt_lower = prompt.lower()
        language = self._detect_language(prompt)
        
        # Score each task type based on semantic keywords
        task_scores = {}
        
        for task_type, keywords_dict in self.semantic_keywords.items():
            score = 0
            keywords = keywords_dict.get(language, [])
            
            for keyword in keywords:
                if keyword in prompt_lower:
                    # Weight by keyword importance and length
                    weight = len(keyword) / len(prompt_lower)
                    score += weight
            
            if score > 0:
                task_scores[task_type] = score
        
        # Return the highest scoring task type
        if task_scores:
            return max(task_scores, key=task_scores.get)
        
        return None

    def analyze_intent(self, prompt: str) -> Tuple[IntentCategory, float]:
        """
        Analyze the overall intent category of the prompt
        
        Args:
            prompt: Input prompt text
            
        Returns:
            Tuple of (IntentCategory, confidence_score)
        """
        prompt_lower = prompt.lower()
        language = self._detect_language(prompt)
        
        intent_scores = {}
        
        for intent, keywords_dict in self.intent_indicators.items():
            score = 0
            keywords = keywords_dict.get(language, [])
            
            for keyword in keywords:
                if keyword in prompt_lower:
                    score += 1
            
            if score > 0:
                intent_scores[intent] = score / len(keywords)
        
        if intent_scores:
            best_intent = max(intent_scores, key=intent_scores.get)
            confidence = intent_scores[best_intent]
            return best_intent, confidence
        
        return IntentCategory.INFORMATIONAL, 0.5  # Default fallback

    def extract_semantic_constraints(self, prompt: str) -> Dict[str, Any]:
        """
        Extract semantic constraints that might not be explicitly stated
        
        Args:
            prompt: Input prompt text
            
        Returns:
            Dictionary of semantic constraints
        """
        constraints = {}
        prompt_lower = prompt.lower()
        language = self._detect_language(prompt)
        
        # Check for urgency indicators
        urgency_keywords = self.context_clues["urgency"].get(language, [])
        for keyword in urgency_keywords:
            if keyword in prompt_lower:
                constraints["urgency"] = "high"
                break
        
        # Check for quality indicators
        quality_keywords = self.context_clues["quality"].get(language, [])
        for keyword in quality_keywords:
            if keyword in prompt_lower:
                constraints["quality"] = "high"
                break
        
        # Check for length preferences
        length_keywords = self.context_clues["length"].get(language, [])
        for keyword in length_keywords:
            if keyword in prompt_lower:
                if keyword in ["详细", "detailed", "lengthy", "完整", "complete"]:
                    constraints["preferred_length"] = "detailed"
                elif keyword in ["简短", "brief", "简洁", "concise"]:
                    constraints["preferred_length"] = "concise"
                break
        
        return constraints

    def analyze_complexity(self, prompt: str) -> Tuple[str, float]:
        """
        Analyze the complexity level of the requested task
        
        Args:
            prompt: Input prompt text
            
        Returns:
            Tuple of (complexity_level, confidence)
        """
        prompt_lower = prompt.lower()
        
        # Complexity indicators
        high_complexity_indicators = [
            "复杂", "深入", "comprehensive", "detailed", "thorough", "advanced",
            "multiple", "various", "complex", "sophisticated", "elaborate"
        ]
        
        low_complexity_indicators = [
            "简单", "基础", "simple", "basic", "easy", "straightforward", 
            "brief", "quick", "short"
        ]
        
        high_score = sum(1 for indicator in high_complexity_indicators if indicator in prompt_lower)
        low_score = sum(1 for indicator in low_complexity_indicators if indicator in prompt_lower)
        
        if high_score > low_score:
            return "high", high_score / (high_score + low_score)
        elif low_score > high_score:
            return "low", low_score / (high_score + low_score)
        else:
            return "medium", 0.5

    def extract_domain_context(self, prompt: str) -> Optional[str]:
        """
        Extract the domain or field context from the prompt
        
        Args:
            prompt: Input prompt text
            
        Returns:
            Domain name if detected, None otherwise
        """
        prompt_lower = prompt.lower()
        
        # Domain keywords
        domains = {
            "technology": ["技术", "科技", "programming", "code", "software", "computer", "AI", "machine learning"],
            "science": ["科学", "物理", "化学", "生物", "science", "physics", "chemistry", "biology"],
            "business": ["商业", "企业", "管理", "business", "management", "marketing", "finance"],
            "literature": ["文学", "文学作品", "literature", "writing", "poetry", "novel"],
            "education": ["教育", "学习", "教学", "education", "learning", "teaching", "academic"],
            "health": ["健康", "医疗", "health", "medical", "medicine", "healthcare"],
            "law": ["法律", "legal", "law", "juridical", "court"],
            "art": ["艺术", "美术", "设计", "art", "design", "creative", "aesthetic"]
        }
        
        for domain, keywords in domains.items():
            for keyword in keywords:
                if keyword in prompt_lower:
                    return domain
        
        return None

    def _detect_language(self, text: str) -> str:
        """Simple language detection"""
        chinese_chars = len(re.findall(r'[\u4e00-\u9fff]', text))
        total_chars = len(text)
        
        if total_chars == 0:
            return "en"
        
        chinese_ratio = chinese_chars / total_chars
        return "zh" if chinese_ratio > 0.3 else "en"

    def get_semantic_summary(self, prompt: str) -> Dict[str, Any]:
        """
        Get a comprehensive semantic analysis summary
        
        Args:
            prompt: Input prompt text
            
        Returns:
            Dictionary with all semantic analysis results
        """
        task_type = self.analyze_task_type(prompt)
        intent, intent_confidence = self.analyze_intent(prompt)
        complexity, complexity_confidence = self.analyze_complexity(prompt)
        domain = self.extract_domain_context(prompt)
        constraints = self.extract_semantic_constraints(prompt)
        
        return {
            "task_type": task_type.value if task_type else None,
            "intent_category": intent.value,
            "intent_confidence": intent_confidence,
            "complexity_level": complexity,
            "complexity_confidence": complexity_confidence,
            "domain_context": domain,
            "semantic_constraints": constraints,
            "language": self._detect_language(prompt)
        }