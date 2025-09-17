"""
Tokenizer for Prompt Preprocessing

This module provides tokenization and preprocessing capabilities for natural
language prompts, preparing them for semantic analysis.
"""

import re
import string
from typing import List, Dict, Tuple, Set
from dataclasses import dataclass


@dataclass
class Token:
    """Represents a single token with metadata"""
    text: str
    position: int
    token_type: str
    language: str
    is_keyword: bool = False
    confidence: float = 1.0


class PromptTokenizer:
    """
    Tokenizer for natural language prompts
    
    Provides preprocessing and tokenization services for both Chinese and English text,
    with special handling for prompt-specific patterns.
    """
    
    def __init__(self):
        # Chinese punctuation
        self.chinese_punctuation = '，。！？；：""''（）【】《》〈〉「」『』〔〕'
        
        # English punctuation
        self.english_punctuation = string.punctuation
        
        # Combined punctuation for splitting
        self.all_punctuation = self.chinese_punctuation + self.english_punctuation
        
        # Common stop words (basic set)
        self.stop_words = {
            "zh": {"的", "了", "在", "是", "我", "有", "和", "就", "不", "人", "都", "一", "一个", "上", "也", "很", "到", "说", "要", "去", "你", "会", "着", "没有", "看", "好", "自己", "这"},
            "en": {"the", "a", "an", "and", "or", "but", "in", "on", "at", "to", "for", "of", "with", "by", "is", "are", "was", "were", "be", "been", "have", "has", "had", "do", "does", "did", "will", "would", "could", "should"}
        }
        
        # Prompt-specific keywords (high importance for parsing)
        self.prompt_keywords = {
            "zh": {
                "tasks": {"写", "创作", "生成", "总结", "翻译", "分析", "解释", "回答"},
                "constraints": {"字", "词", "行", "段", "页", "不超过", "少于", "最多", "最少"},
                "styles": {"正式", "随意", "学术", "技术", "创意", "简洁", "详细"},
                "formats": {"列表", "表格", "json", "markdown", "代码"}
            },
            "en": {
                "tasks": {"write", "create", "generate", "summarize", "translate", "analyze", "explain", "answer"},
                "constraints": {"words", "characters", "lines", "pages", "maximum", "minimum", "less than", "more than"},
                "styles": {"formal", "informal", "academic", "technical", "creative", "concise", "detailed"},
                "formats": {"list", "table", "json", "markdown", "code"}
            }
        }

    def tokenize(self, text: str) -> List[Token]:
        """
        Tokenize text into a list of tokens with metadata
        
        Args:
            text: Input text to tokenize
            
        Returns:
            List of Token objects
        """
        # Detect primary language
        language = self._detect_language(text)
        
        # Normalize text
        normalized_text = self._normalize_text(text)
        
        # Split into raw tokens
        raw_tokens = self._split_text(normalized_text)
        
        # Create Token objects with metadata
        tokens = []
        position = 0
        
        for raw_token in raw_tokens:
            if raw_token.strip():  # Skip empty tokens
                token_type = self._classify_token(raw_token, language)
                is_keyword = self._is_prompt_keyword(raw_token, language)
                
                token = Token(
                    text=raw_token,
                    position=position,
                    token_type=token_type,
                    language=language,
                    is_keyword=is_keyword
                )
                tokens.append(token)
                position += 1
        
        return tokens

    def _detect_language(self, text: str) -> str:
        """Detect the primary language of the text"""
        chinese_chars = len(re.findall(r'[\u4e00-\u9fff]', text))
        total_chars = len(text)
        
        if total_chars == 0:
            return "en"
        
        chinese_ratio = chinese_chars / total_chars
        return "zh" if chinese_ratio > 0.3 else "en"

    def _normalize_text(self, text: str) -> str:
        """Normalize text for consistent processing"""
        # Convert to lowercase
        normalized = text.lower()
        
        # Normalize whitespace
        normalized = re.sub(r'\s+', ' ', normalized)
        
        # Strip leading/trailing whitespace
        normalized = normalized.strip()
        
        return normalized

    def _split_text(self, text: str) -> List[str]:
        """Split text into raw tokens"""
        # Create a pattern that splits on whitespace and punctuation but keeps punctuation
        pattern = f'([{re.escape(self.all_punctuation)}\\s]+)'
        
        # Split the text
        parts = re.split(pattern, text)
        
        # Filter out empty strings and whitespace-only strings
        tokens = []
        for part in parts:
            if part.strip():
                # If it's punctuation or whitespace, split further
                if re.match(f'^[{re.escape(self.all_punctuation)}\\s]+$', part):
                    # Split punctuation into individual tokens
                    punct_tokens = re.findall(f'[{re.escape(self.all_punctuation)}]', part)
                    tokens.extend(punct_tokens)
                else:
                    tokens.append(part.strip())
        
        return tokens

    def _classify_token(self, token: str, language: str) -> str:
        """Classify token type"""
        # Check if it's punctuation
        if token in self.all_punctuation:
            return "punctuation"
        
        # Check if it's a number
        if re.match(r'^\d+$', token):
            return "number"
        
        # Check if it's a stop word
        if language in self.stop_words and token in self.stop_words[language]:
            return "stopword"
        
        # Check for special patterns
        if re.match(r'^https?://', token):
            return "url"
        
        if re.match(r'^[\w.-]+@[\w.-]+\.\w+$', token):
            return "email"
        
        # Default to word
        return "word"

    def _is_prompt_keyword(self, token: str, language: str) -> bool:
        """Check if token is a prompt-specific keyword"""
        if language not in self.prompt_keywords:
            return False
        
        keywords = self.prompt_keywords[language]
        for category, keyword_set in keywords.items():
            if token in keyword_set:
                return True
        
        return False

    def get_keyword_tokens(self, tokens: List[Token]) -> List[Token]:
        """Extract only the prompt keyword tokens"""
        return [token for token in tokens if token.is_keyword]

    def get_content_tokens(self, tokens: List[Token]) -> List[Token]:
        """Extract content tokens (excluding stop words and punctuation)"""
        return [token for token in tokens if token.token_type not in ["stopword", "punctuation"]]

    def get_token_statistics(self, tokens: List[Token]) -> Dict[str, int]:
        """Get statistics about the tokens"""
        stats = {
            "total_tokens": len(tokens),
            "keyword_tokens": sum(1 for t in tokens if t.is_keyword),
            "content_tokens": sum(1 for t in tokens if t.token_type == "word"),
            "number_tokens": sum(1 for t in tokens if t.token_type == "number"),
            "punctuation_tokens": sum(1 for t in tokens if t.token_type == "punctuation"),
            "stopword_tokens": sum(1 for t in tokens if t.token_type == "stopword")
        }
        return stats

    def extract_phrases(self, tokens: List[Token], min_length: int = 2, max_length: int = 5) -> List[str]:
        """Extract meaningful phrases from tokens"""
        phrases = []
        content_tokens = self.get_content_tokens(tokens)
        
        # Generate n-grams of content tokens
        for i in range(len(content_tokens)):
            for length in range(min_length, min(max_length + 1, len(content_tokens) - i + 1)):
                phrase_tokens = content_tokens[i:i + length]
                phrase = " ".join(token.text for token in phrase_tokens)
                phrases.append(phrase)
        
        return phrases

    def get_language_distribution(self, tokens: List[Token]) -> Dict[str, float]:
        """Get distribution of languages in the tokens"""
        if not tokens:
            return {}
        
        lang_counts = {}
        for token in tokens:
            lang_counts[token.language] = lang_counts.get(token.language, 0) + 1
        
        total = len(tokens)
        return {lang: count / total for lang, count in lang_counts.items()}
