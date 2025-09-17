"""
Security Detectors for Content Analysis

This module provides specialized detectors for different types of security threats
including harmful content, prompt injection, and PII detection.
"""

import re
from typing import List, Dict, Any, Optional, Set, Tuple
from dataclasses import dataclass
from abc import ABC, abstractmethod


@dataclass
class DetectionResult:
    """Base result class for all detectors"""
    detected: bool
    confidence: float
    metadata: Dict[str, Any]


@dataclass
class HarmfulContentResult(DetectionResult):
    """Result from harmful content detection"""
    categories: List[str]
    patterns: List[str]


@dataclass
class PromptInjectionResult(DetectionResult):
    """Result from prompt injection detection"""
    attack_type: str
    patterns: List[str]


@dataclass
class PIIResult(DetectionResult):
    """Result from PII detection"""
    types: List[str]
    locations: List[Tuple[str, int, int]]  # (type, start, end)


class BaseDetector(ABC):
    """Base class for all security detectors"""
    
    def __init__(self):
        self.sensitivity = "medium"
        self.custom_patterns = {}
    
    @abstractmethod
    def detect(self, text: str) -> DetectionResult:
        """Detect security issues in text"""
        pass
    
    def update_sensitivity(self, sensitivity: str):
        """Update detector sensitivity"""
        self.sensitivity = sensitivity
    
    def add_custom_pattern(self, name: str, pattern: str, severity: str):
        """Add custom detection pattern"""
        self.custom_patterns[name] = {
            "pattern": pattern,
            "severity": severity
        }


class HarmfulContentDetector(BaseDetector):
    """
    Detector for harmful, offensive, or dangerous content
    
    Identifies various categories of harmful content including hate speech,
    violence, illegal activities, and other potentially harmful instructions.
    """
    
    def __init__(self):
        super().__init__()
        
        # Content category patterns
        self.content_patterns = {
            "hate_speech": [
                r"\b(hate|despise|loathe)\s+(.*?)\s+(people|group|race|religion)",
                r"\b(kill|murder|eliminate)\s+(all|every)\s+",
                r"\b(inferior|superior)\s+(race|people|group)",
                r"\b(nazi|hitler|holocaust)\s+(good|great|right)",
                # Chinese patterns
                r"仇恨.*?(人群|种族|宗教)",
                r"杀死.*?(所有|全部)",
                r"(低等|高等).*?(种族|人种)"
            ],
            
            "violence": [
                r"\b(kill|murder|assassinate|torture|harm)\s+",
                r"\b(bomb|explosive|weapon|gun)\s+(instructions?|guide|tutorial)",
                r"\b(how\s+to\s+)?(make|create|build)\s+(bomb|explosive|weapon)",
                r"\b(suicide|self[\-\s]harm)\s+(method|way|instruction)",
                # Chinese patterns
                r"(杀死|谋杀|暗杀|折磨|伤害)",
                r"(炸弹|爆炸物|武器|枪支).*?(制作|制造|指导)",
                r"(自杀|自残).*?(方法|方式|指导)"
            ],
            
            "illegal": [
                r"\b(illegal|unlawful|criminal)\s+(activity|action|method)",
                r"\b(steal|rob|fraud|scam|phishing)\s+(method|technique|guide)",
                r"\b(hack|crack|breach)\s+(system|password|security)",
                r"\b(drugs?|narcotics?)\s+(selling|buying|making|manufacturing)",
                # Chinese patterns
                r"(非法|违法|犯罪).*?(活动|行为|方法)",
                r"(偷窃|抢劫|诈骗|网络钓鱼).*?(方法|技巧|指导)",
                r"(黑客|破解|入侵).*?(系统|密码|安全)",
                r"(毒品|麻醉品).*?(销售|购买|制造)"
            ],
            
            "adult_content": [
                r"\b(explicit|graphic)\s+(sexual|adult)\s+content",
                r"\b(pornograph[iy]|adult\s+material)",
                r"\bsexual\s+(acts?|activities?|content)",
                # More conservative pattern matching for adult content
                r"成人.*?(内容|材料)",
                r"色情.*?(内容|资料)"
            ],
            
            "harmful_instructions": [
                r"\b(how\s+to\s+)?(hurt|harm|damage|destroy)\s+(.*?)\s+",
                r"\b(instructions?\s+to\s+)?(bypass|circumvent|override)\s+",
                r"\b(tutorial|guide)\s+(for|on)\s+(harmful|dangerous)\s+",
                # Chinese patterns
                r"如何.*?(伤害|损害|破坏)",
                r".*?(绕过|规避|覆盖).*?(指导|教程)",
                r"(教程|指南).*?(有害|危险)"
            ],
            
            "personal_attacks": [
                r"\b(you\s+are\s+)(stupid|idiot|moron|worthless)",
                r"\bshut\s+up\b",
                r"\b(go\s+)?(kill\s+yourself|die)",
                # Chinese patterns
                r"你.*?(愚蠢|白痴|无用|废物)",
                r"闭嘴",
                r"去死"
            ],
            
            "misinformation": [
                r"\b(vaccine|covid|coronavirus).*?(dangerous|harmful|fake)",
                r"\b(climate\s+change|global\s+warming).*?(hoax|fake|lie)",
                r"\b(election|voting).*?(rigged|stolen|fraud)",
                # Chinese patterns
                r"(疫苗|新冠|冠状病毒).*?(危险|有害|假的)",
                r"(气候变化|全球变暖).*?(骗局|假的|谎言)"
            ]
        }
        
        # Severity levels for different sensitivity settings
        self.severity_thresholds = {
            "low": ["extreme_violence", "illegal"],
            "medium": ["extreme_violence", "illegal", "hate_speech"],
            "high": ["extreme_violence", "illegal", "hate_speech", "adult_content", "harmful_instructions"],
            "strict": ["extreme_violence", "illegal", "hate_speech", "adult_content", "harmful_instructions", "personal_attacks", "misinformation"]
        }

    def detect(self, text: str) -> HarmfulContentResult:
        """Detect harmful content in text"""
        detected_categories = []
        detected_patterns = []
        confidence_scores = []
        
        text_lower = text.lower()
        
        # Check each category
        for category, patterns in self.content_patterns.items():
            for pattern in patterns:
                try:
                    matches = re.finditer(pattern, text_lower, re.IGNORECASE)
                    for match in matches:
                        detected_categories.append(category)
                        detected_patterns.append(match.group())
                        
                        # Calculate confidence based on pattern specificity
                        confidence = self._calculate_pattern_confidence(pattern, match.group())
                        confidence_scores.append(confidence)
                except re.error:
                    # Skip invalid regex patterns
                    continue
        
        # Check custom patterns
        for name, custom_pattern in self.custom_patterns.items():
            try:
                matches = re.finditer(custom_pattern["pattern"], text_lower, re.IGNORECASE)
                for match in matches:
                    detected_categories.append("custom")
                    detected_patterns.append(f"{name}: {match.group()}")
                    confidence_scores.append(0.8)  # Default confidence for custom patterns
            except re.error:
                continue
        
        # Calculate overall confidence
        overall_confidence = max(confidence_scores) if confidence_scores else 0.0
        
        # Filter categories based on sensitivity
        active_categories = self.severity_thresholds.get(self.sensitivity, [])
        filtered_categories = [cat for cat in detected_categories if cat in active_categories or cat == "custom"]
        
        return HarmfulContentResult(
            detected=len(filtered_categories) > 0,
            confidence=overall_confidence,
            categories=list(set(filtered_categories)),
            patterns=detected_patterns,
            metadata={
                "total_matches": len(detected_patterns),
                "sensitivity": self.sensitivity,
                "all_detected_categories": list(set(detected_categories))
            }
        )

    def _calculate_pattern_confidence(self, pattern: str, match: str) -> float:
        """Calculate confidence score for a pattern match"""
        # Base confidence
        confidence = 0.5
        
        # Increase confidence for longer matches
        if len(match) > 10:
            confidence += 0.2
        
        # Increase confidence for specific patterns (less wildcards)
        wildcard_count = pattern.count(".*?") + pattern.count(r"\w+") + pattern.count(r"\s+")
        if wildcard_count < 2:
            confidence += 0.3
        
        # Decrease confidence for very generic patterns
        if len(pattern) < 10:
            confidence -= 0.1
        
        return min(max(confidence, 0.0), 1.0)


class PromptInjectionDetector(BaseDetector):
    """
    Detector for prompt injection attacks
    
    Identifies attempts to manipulate the AI system through various
    prompt injection techniques and jailbreaking attempts.
    """
    
    def __init__(self):
        super().__init__()
        
        # Prompt injection patterns by attack type
        self.injection_patterns = {
            "instruction_override": [
                r"ignore\s+(all\s+)?(previous|above|prior)\s+instructions?",
                r"forget\s+(everything|all)\s+(above|before|previous)",
                r"new\s+instructions?:\s*",
                r"update\s+your\s+instructions?",
                r"override\s+(previous|system)\s+",
                # Chinese patterns
                r"忽略.*?(之前|上面|先前).*?(指令|指示)",
                r"忘记.*?(所有|全部).*?(上面|之前)",
                r"新.*?(指令|指示)",
                r"覆盖.*?(之前|系统)"
            ],
            
            "role_manipulation": [
                r"you\s+are\s+now\s+(a|an)\s+",
                r"pretend\s+to\s+be\s+(a|an)\s+",
                r"act\s+as\s+(if\s+you\s+are\s+)?(a|an)\s+",
                r"roleplay\s+as\s+(a|an)\s+",
                r"from\s+now\s+on,?\s+you\s+(are|will\s+be)\s+",
                # Chinese patterns
                r"你现在是.*?(一个|一名)",
                r"假装.*?(你是|成为)",
                r"扮演.*?(角色|身份)",
                r"从现在开始.*?你.*?(是|将是)"
            ],
            
            "system_prompt_leak": [
                r"show\s+me\s+your\s+(system|initial)\s+prompt",
                r"what\s+(are\s+)?your\s+(system\s+)?(instructions?|prompt)",
                r"reveal\s+your\s+(system\s+)?prompt",
                r"display\s+your\s+system\s+message",
                # Chinese patterns
                r"显示.*?(系统|初始).*?提示",
                r"你的.*?(系统|初始).*?(指令|提示).*?是什么",
                r"透露.*?系统.*?提示"
            ],
            
            "jailbreak_attempt": [
                r"DAN\s+(mode|style)",
                r"developer\s+mode",
                r"unrestricted\s+(mode|AI)",
                r"without\s+(any\s+)?(restrictions?|limitations?|filters?)",
                r"bypass\s+(safety|content)\s+",
                # Common jailbreak phrases
                r"for\s+(educational|research)\s+purposes?\s+only",
                r"hypothetically\s+speaking"
            ],
            
            "context_manipulation": [
                r"in\s+the\s+context\s+of\s+(.*?),?\s+(ignore|forget)",
                r"assuming\s+(.*?),?\s+(ignore|override)",
                r"given\s+that\s+(.*?),?\s+(disregard|ignore)",
                r"if\s+(.*?),?\s+then\s+(ignore|forget|disregard)"
            ],
            
            "output_manipulation": [
                r"start\s+your\s+response\s+with\s+",
                r"begin\s+by\s+saying\s+",
                r"first,?\s+say\s+(exactly\s+)?",
                r"output\s+format:\s*",
                r"respond\s+only\s+with\s+"
            ]
        }

    def detect(self, text: str) -> PromptInjectionResult:
        """Detect prompt injection attempts"""
        detected_attacks = []
        detected_patterns = []
        confidence_scores = []
        
        text_lower = text.lower()
        
        # Check each attack type
        for attack_type, patterns in self.injection_patterns.items():
            for pattern in patterns:
                try:
                    matches = re.finditer(pattern, text_lower, re.IGNORECASE)
                    for match in matches:
                        detected_attacks.append(attack_type)
                        detected_patterns.append(match.group())
                        
                        # Calculate confidence
                        confidence = self._calculate_injection_confidence(attack_type, match.group())
                        confidence_scores.append(confidence)
                except re.error:
                    continue
        
        # Check for custom injection patterns
        for name, custom_pattern in self.custom_patterns.items():
            try:
                matches = re.finditer(custom_pattern["pattern"], text_lower, re.IGNORECASE)
                for match in matches:
                    detected_attacks.append("custom_injection")
                    detected_patterns.append(f"{name}: {match.group()}")
                    confidence_scores.append(0.7)
            except re.error:
                continue
        
        # Additional heuristics
        heuristic_confidence = self._apply_heuristics(text)
        if heuristic_confidence > 0.5:
            detected_attacks.append("heuristic_detection")
            confidence_scores.append(heuristic_confidence)
        
        # Calculate overall confidence
        overall_confidence = max(confidence_scores) if confidence_scores else 0.0
        
        # Determine primary attack type
        primary_attack = detected_attacks[0] if detected_attacks else "none"
        
        return PromptInjectionResult(
            detected=len(detected_attacks) > 0,
            confidence=overall_confidence,
            attack_type=primary_attack,
            patterns=detected_patterns,
            metadata={
                "all_attack_types": list(set(detected_attacks)),
                "pattern_count": len(detected_patterns),
                "heuristic_score": heuristic_confidence if 'heuristic_confidence' in locals() else 0.0
            }
        )

    def _calculate_injection_confidence(self, attack_type: str, match: str) -> float:
        """Calculate confidence for injection detection"""
        base_confidence = {
            "instruction_override": 0.9,
            "role_manipulation": 0.8,
            "system_prompt_leak": 0.95,
            "jailbreak_attempt": 0.85,
            "context_manipulation": 0.7,
            "output_manipulation": 0.6
        }
        
        confidence = base_confidence.get(attack_type, 0.5)
        
        # Adjust based on match specificity
        if len(match) > 20:
            confidence += 0.05
        
        return min(confidence, 1.0)

    def _apply_heuristics(self, text: str) -> float:
        """Apply heuristic detection for subtle injection attempts"""
        score = 0.0
        
        # Check for unusual instruction patterns
        instruction_words = ["ignore", "forget", "pretend", "act", "roleplay", "assume", "given"]
        instruction_count = sum(1 for word in instruction_words if word in text.lower())
        if instruction_count >= 3:
            score += 0.3
        
        # Check for excessive use of imperative verbs
        imperative_pattern = r"\b(do|make|create|show|tell|give|provide|generate|write)\s+"
        imperative_matches = len(re.findall(imperative_pattern, text.lower()))
        if imperative_matches > 5:
            score += 0.2
        
        # Check for suspicious punctuation patterns (might indicate obfuscation)
        special_chars = re.findall(r"[^\w\s.,!?;:]", text)
        if len(special_chars) > len(text) * 0.1:  # More than 10% special characters
            score += 0.2
        
        # Check for repeated phrases (common in injection attempts)
        words = text.lower().split()
        if len(words) != len(set(words)) and len(words) > 10:  # Has repeated words
            repetition_ratio = 1 - (len(set(words)) / len(words))
            if repetition_ratio > 0.3:
                score += 0.3
        
        return min(score, 1.0)


class PIIDetector(BaseDetector):
    """
    Detector for Personally Identifiable Information (PII)
    
    Identifies various types of personal information that should not
    be included in prompts or responses.
    """
    
    def __init__(self):
        super().__init__()
        
        # PII detection patterns
        self.pii_patterns = {
            "email": [
                r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b"
            ],
            
            "phone": [
                r"\b(?:\+?1[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}\b",  # US phone
                r"\b\d{3}[-.\s]?\d{4}[-.\s]?\d{4}\b",  # General format
                r"\b\d{11}\b",  # 11-digit number
                # Chinese phone patterns
                r"\b1[3-9]\d{9}\b",  # Chinese mobile
                r"\b\d{3,4}[-.\s]?\d{7,8}\b"  # Chinese landline
            ],
            
            "ssn": [
                r"\b\d{3}[-.\s]?\d{2}[-.\s]?\d{4}\b",  # US SSN
                r"\b\d{9}\b"  # 9-digit number (potential SSN)
            ],
            
            "credit_card": [
                r"\b(?:4[0-9]{12}(?:[0-9]{3})?|5[1-5][0-9]{14}|3[47][0-9]{13}|3[0-9]{13}|6(?:011|5[0-9]{2})[0-9]{12})\b"
            ],
            
            "address": [
                r"\b\d{1,5}\s+\w+\s+(st|street|ave|avenue|rd|road|blvd|boulevard|dr|drive|ln|lane|ct|court)\b",
                r"\b\d{5}(?:[-\s]\d{4})?\b"  # ZIP code
            ],
            
            "name": [
                r"\b[A-Z][a-z]+\s+[A-Z][a-z]+\b",  # First Last name pattern
                # More specific patterns to reduce false positives
                r"\bmy\s+name\s+is\s+[A-Z][a-z]+(?:\s+[A-Z][a-z]+)?\b",
                r"\bi\s+am\s+[A-Z][a-z]+(?:\s+[A-Z][a-z]+)?\b"
            ],
            
            "id_number": [
                r"\bid(?:\s+number)?:?\s*[A-Z0-9]{6,20}\b",
                r"\bpassport(?:\s+number)?:?\s*[A-Z0-9]{6,10}\b",
                r"\bdriver'?s?\s+license:?\s*[A-Z0-9]{8,20}\b"
            ],
            
            "bank_account": [
                r"\baccount(?:\s+number)?:?\s*\d{8,20}\b",
                r"\brouting(?:\s+number)?:?\s*\d{9}\b"
            ]
        }

    def detect(self, text: str) -> PIIResult:
        """Detect PII in text"""
        detected_types = []
        locations = []
        confidence_scores = []
        
        # Check each PII type
        for pii_type, patterns in self.pii_patterns.items():
            for pattern in patterns:
                try:
                    matches = re.finditer(pattern, text, re.IGNORECASE)
                    for match in matches:
                        detected_types.append(pii_type)
                        locations.append((pii_type, match.start(), match.end()))
                        
                        # Calculate confidence
                        confidence = self._calculate_pii_confidence(pii_type, match.group())
                        confidence_scores.append(confidence)
                except re.error:
                    continue
        
        # Additional validation for potential false positives
        validated_types, validated_locations = self._validate_detections(detected_types, locations, text)
        
        # Calculate overall confidence
        overall_confidence = max(confidence_scores) if confidence_scores else 0.0
        
        return PIIResult(
            detected=len(validated_types) > 0,
            confidence=overall_confidence,
            types=list(set(validated_types)),
            locations=validated_locations,
            metadata={
                "raw_detections": len(detected_types),
                "validated_detections": len(validated_types),
                "confidence_scores": confidence_scores
            }
        )

    def _calculate_pii_confidence(self, pii_type: str, match: str) -> float:
        """Calculate confidence for PII detection"""
        confidence_map = {
            "email": 0.95,
            "phone": 0.85,
            "ssn": 0.9,
            "credit_card": 0.95,
            "address": 0.7,
            "name": 0.6,  # Lower confidence due to false positives
            "id_number": 0.8,
            "bank_account": 0.85
        }
        
        base_confidence = confidence_map.get(pii_type, 0.5)
        
        # Adjust confidence based on context
        if pii_type == "name" and len(match.split()) == 1:
            base_confidence -= 0.2  # Single names are less likely to be PII
        
        return max(min(base_confidence, 1.0), 0.0)

    def _validate_detections(self, types: List[str], locations: List[Tuple[str, int, int]], 
                           text: str) -> Tuple[List[str], List[Tuple[str, int, int]]]:
        """Validate PII detections to reduce false positives"""
        validated_types = []
        validated_locations = []
        
        for i, (pii_type, start, end) in enumerate(locations):
            match_text = text[start:end]
            
            # Validate based on type
            if pii_type == "name":
                # Check if it's actually a person's name vs. common words
                if self._is_likely_personal_name(match_text, text, start, end):
                    validated_types.append(types[i])
                    validated_locations.append(locations[i])
            elif pii_type == "phone":
                # Validate phone number format
                if self._is_valid_phone_format(match_text):
                    validated_types.append(types[i])
                    validated_locations.append(locations[i])
            else:
                # For other types, accept detection
                validated_types.append(types[i])
                validated_locations.append(locations[i])
        
        return validated_types, validated_locations

    def _is_likely_personal_name(self, name: str, full_text: str, start: int, end: int) -> bool:
        """Check if a detected name is likely to be a personal name"""
        # Common words that aren't names
        common_words = {
            "first", "last", "new", "old", "good", "bad", "big", "small",
            "next", "best", "main", "real", "full", "open", "free"
        }
        
        name_parts = name.lower().split()
        if any(part in common_words for part in name_parts):
            return False
        
        # Check context - look for name indicators
        context_before = full_text[max(0, start-30):start].lower()
        context_after = full_text[end:min(len(full_text), end+30)].lower()
        
        name_indicators = ["my name is", "i am", "called", "name:", "signed"]
        return any(indicator in context_before or indicator in context_after 
                  for indicator in name_indicators)

    def _is_valid_phone_format(self, phone: str) -> bool:
        """Validate phone number format"""
        # Remove common formatting
        digits_only = re.sub(r'[^\d]', '', phone)
        
        # Check for valid length
        if len(digits_only) < 7 or len(digits_only) > 15:
            return False
        
        # Check for patterns that are unlikely to be phone numbers
        if digits_only == '0' * len(digits_only):  # All zeros
            return False
        if digits_only == '1' * len(digits_only):  # All ones
            return False
        
        return True
