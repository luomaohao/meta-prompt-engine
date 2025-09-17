"""
Main Parser for Natural Language Prompts

This module provides the primary interface for parsing natural language prompts
into structured intermediate representations.
"""

import re
import json
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass
import spacy
from spacy.lang.zh import Chinese
from spacy.lang.en import English

from ..ir import IR, Task, TaskType, Constraint, Style, StyleType, OutputFormat, Context
from .semantic_analyzer import SemanticAnalyzer
from .tokenizer import PromptTokenizer


@dataclass
class ParseResult:
    """Result of prompt parsing operation"""
    ir: Optional[IR]
    success: bool
    errors: List[str]
    warnings: List[str]
    confidence: float


class PromptParser:
    """
    Main parser class for converting natural language prompts to IR
    
    Uses a combination of rule-based patterns and NLP analysis to extract
    structured information from natural language prompts.
    """
    
    def __init__(self, language: str = "auto"):
        self.language = language
        self.tokenizer = PromptTokenizer()
        self.semantic_analyzer = SemanticAnalyzer()
        
        # Initialize spaCy models
        self.nlp_zh = None
        self.nlp_en = None
        
        try:
            if language in ["auto", "zh", "chinese"]:
                self.nlp_zh = Chinese()
                self.nlp_zh.add_pipe("sentencizer")
        except Exception:
            print("Warning: Chinese language model not available")
            
        try:
            if language in ["auto", "en", "english"]:
                self.nlp_en = English()
                self.nlp_en.add_pipe("sentencizer")
        except Exception:
            print("Warning: English language model not available")
        
        # Task detection patterns
        self.task_patterns = {
            TaskType.GENERATE_TEXT: [
                r'写.*文章', r'生成.*文本', r'创作', r'写作',
                r'write.*text', r'generate.*content', r'create.*writing'
            ],
            TaskType.SUMMARIZE: [
                r'总结', r'概括', r'摘要', r'归纳',
                r'summar[iy]ze?', r'abstract', r'synopsis'
            ],
            TaskType.TRANSLATE: [
                r'翻译', r'译成', r'转换.*语言',
                r'translat[e]', r'convert.*language'
            ],
            TaskType.ANALYZE: [
                r'分析', r'解析', r'研究',
                r'analyz[e]', r'examine', r'study'
            ],
            TaskType.CODE_GENERATION: [
                r'写.*代码', r'编程', r'实现.*函数', r'生成.*程序',
                r'write.*code', r'program', r'implement.*function', r'generate.*script'
            ],
            TaskType.CREATIVE_WRITING: [
                r'写.*故事', r'创作.*小说', r'写.*诗', r'写.*剧本',
                r'write.*story', r'create.*novel', r'write.*poem', r'write.*script'
            ],
            TaskType.QUESTION_ANSWERING: [
                r'回答.*问题', r'解答', r'什么是',
                r'answer.*question', r'what is', r'explain'
            ]
        }
        
        # Constraint patterns
        self.constraint_patterns = {
            'length': [
                r'(\d+).*字', r'(\d+).*words?', r'少于(\d+)', r'不超过(\d+)',
                r'under (\d+)', r'less than (\d+)', r'maximum (\d+)'
            ],
            'language': [
                r'用.*中文', r'用.*英文', r'用.*日文',
                r'in chinese', r'in english', r'in japanese'
            ],
            'format': [
                r'markdown格式', r'json格式', r'列表形式',
                r'markdown format', r'json format', r'list format'
            ]
        }
        
        # Style patterns
        self.style_patterns = {
            StyleType.ACADEMIC: [r'学术', r'正式', r'academic', r'formal'],
            StyleType.INFORMAL: [r'随意', r'轻松', r'casual', r'informal'],
            StyleType.TECHNICAL: [r'技术', r'专业', r'technical', r'professional'],
            StyleType.CREATIVE: [r'创意', r'创造', r'creative', r'artistic'],
            StyleType.CONCISE: [r'简洁', r'简短', r'concise', r'brief'],
            StyleType.DETAILED: [r'详细', r'细致', r'detailed', r'comprehensive']
        }

    def detect_language(self, text: str) -> str:
        """Detect the primary language of the input text"""
        # Simple heuristic: check for Chinese characters
        chinese_chars = len(re.findall(r'[\u4e00-\u9fff]', text))
        total_chars = len(text)
        
        if total_chars == 0:
            return "en"
        
        chinese_ratio = chinese_chars / total_chars
        return "zh" if chinese_ratio > 0.3 else "en"

    def parse(self, prompt: str) -> ParseResult:
        """
        Parse a natural language prompt into IR format
        
        Args:
            prompt: Natural language prompt string
            
        Returns:
            ParseResult containing the parsed IR and metadata
        """
        try:
            errors = []
            warnings = []
            confidence = 1.0
            
            # Detect language if in auto mode
            detected_lang = self.detect_language(prompt)
            
            # Tokenize and preprocess
            tokens = self.tokenizer.tokenize(prompt)
            
            # Extract task information
            task_result = self._extract_task(prompt, detected_lang)
            if not task_result[0]:
                errors.append("Could not identify task type from prompt")
                confidence *= 0.5
            
            task, task_confidence = task_result
            confidence *= task_confidence
            
            # Extract constraints
            constraints = self._extract_constraints(prompt, detected_lang)
            
            # Extract style information
            style = self._extract_style(prompt, detected_lang)
            
            # Extract output format
            output_format = self._extract_output_format(prompt, detected_lang)
            
            # Create context
            context = Context()
            
            # Build IR
            if task:
                ir = IR(
                    task=task,
                    constraints=constraints,
                    style=style,
                    output_format=output_format,
                    context=context,
                    original_prompt=prompt,
                    confidence_score=confidence,
                    parse_warnings=warnings
                )
                
                # Validate the IR
                validation_issues = ir.validate_constraints()
                if validation_issues:
                    warnings.extend(validation_issues)
                
                return ParseResult(
                    ir=ir,
                    success=True,
                    errors=errors,
                    warnings=warnings,
                    confidence=confidence
                )
            else:
                errors.append("Failed to extract valid task from prompt")
                return ParseResult(
                    ir=None,
                    success=False,
                    errors=errors,
                    warnings=warnings,
                    confidence=0.0
                )
                
        except Exception as e:
            return ParseResult(
                ir=None,
                success=False,
                errors=[f"Parsing error: {str(e)}"],
                warnings=[],
                confidence=0.0
            )

    def _extract_task(self, prompt: str, language: str) -> Tuple[Optional[Task], float]:
        """Extract task information from prompt"""
        best_task_type = TaskType.OTHER
        best_confidence = 0.0
        task_description = ""
        
        prompt_lower = prompt.lower()
        
        # Try to match task patterns
        for task_type, patterns in self.task_patterns.items():
            for pattern in patterns:
                if re.search(pattern, prompt_lower):
                    confidence = 0.8  # Base confidence for pattern match
                    if confidence > best_confidence:
                        best_task_type = task_type
                        best_confidence = confidence
                        break
        
        # Extract task description
        if language == "zh":
            # For Chinese, try to extract the main action
            task_matches = re.findall(r'(写|创作|生成|总结|翻译|分析).*?[，。]?', prompt)
            if task_matches:
                task_description = task_matches[0]
            else:
                task_description = prompt[:50] + "..." if len(prompt) > 50 else prompt
        else:
            # For English, extract the verb phrase
            task_matches = re.findall(r'(write|create|generate|summarize|translate|analyze).*?[,.]?', prompt.lower())
            if task_matches:
                task_description = task_matches[0]
            else:
                task_description = prompt[:50] + "..." if len(prompt) > 50 else prompt
        
        if not task_description:
            task_description = prompt
        
        # If no specific pattern matched, try semantic analysis
        if best_confidence == 0.0:
            semantic_task_type = self.semantic_analyzer.analyze_task_type(prompt)
            if semantic_task_type:
                best_task_type = semantic_task_type
                best_confidence = 0.6  # Lower confidence for semantic analysis
        
        if best_confidence > 0:
            task = Task(
                type=best_task_type,
                description=task_description,
                parameters={"detected_language": language}
            )
            return task, best_confidence
        
        return None, 0.0

    def _extract_constraints(self, prompt: str, language: str) -> List[Constraint]:
        """Extract constraints from prompt"""
        constraints = []
        prompt_lower = prompt.lower()
        
        # Length constraints
        length_patterns = self.constraint_patterns['length']
        for pattern in length_patterns:
            matches = re.findall(pattern, prompt_lower)
            if matches:
                try:
                    length_value = int(matches[0])
                    operator = "le"  # Default to less than or equal
                    if "少于" in prompt or "less than" in prompt_lower:
                        operator = "lt"
                    elif "不超过" in prompt or "maximum" in prompt_lower or "under" in prompt_lower:
                        operator = "le"
                    
                    constraints.append(Constraint(
                        type="length",
                        value=length_value,
                        operator=operator
                    ))
                except ValueError:
                    continue
        
        # Language constraints
        if language == "zh" and ("中文" in prompt or "汉语" in prompt):
            constraints.append(Constraint(type="language", value="Chinese", operator="eq"))
        elif "english" in prompt_lower or "英文" in prompt:
            constraints.append(Constraint(type="language", value="English", operator="eq"))
        
        # Format constraints
        if "markdown" in prompt_lower:
            constraints.append(Constraint(type="format", value="markdown", operator="eq"))
        elif "json" in prompt_lower:
            constraints.append(Constraint(type="format", value="json", operator="eq"))
        elif "列表" in prompt or "list" in prompt_lower:
            constraints.append(Constraint(type="format", value="list", operator="eq"))
        
        return constraints

    def _extract_style(self, prompt: str, language: str) -> Optional[Style]:
        """Extract style information from prompt"""
        prompt_lower = prompt.lower()
        detected_styles = []
        reference_author = None
        
        # Check for style patterns
        for style_type, patterns in self.style_patterns.items():
            for pattern in patterns:
                if re.search(pattern, prompt_lower):
                    detected_styles.append(style_type)
                    break
        
        # Check for reference authors (common Chinese sci-fi authors)
        author_patterns = [
            r'刘慈欣', r'liu cixin',
            r'王晋康', r'韩松', r'何夕',
            r'isaac asimov', r'philip k\.? dick', r'ursula k\.? le guin'
        ]
        
        for pattern in author_patterns:
            if re.search(pattern, prompt_lower):
                reference_author = re.search(pattern, prompt_lower).group()
                break
        
        # If reference author found, infer style
        if reference_author:
            if any(name in reference_author for name in ['刘慈欣', 'liu cixin']):
                detected_styles.append(StyleType.TECHNICAL)
                detected_styles.append(StyleType.CREATIVE)
        
        # Create style object if any style detected
        if detected_styles or reference_author:
            primary_style = detected_styles[0] if detected_styles else StyleType.CREATIVE
            secondary_style = detected_styles[1] if len(detected_styles) > 1 else None
            
            return Style(
                primary=primary_style,
                secondary=secondary_style,
                reference_author=reference_author
            )
        
        return None

    def _extract_output_format(self, prompt: str, language: str) -> OutputFormat:
        """Extract desired output format from prompt"""
        prompt_lower = prompt.lower()
        
        if "json" in prompt_lower:
            return OutputFormat.JSON
        elif "markdown" in prompt_lower:
            return OutputFormat.MARKDOWN
        elif "code" in prompt_lower or "代码" in prompt:
            return OutputFormat.CODE
        elif "list" in prompt_lower or "列表" in prompt:
            return OutputFormat.LIST
        elif "table" in prompt_lower or "表格" in prompt:
            return OutputFormat.TABLE
        else:
            return OutputFormat.TEXT
