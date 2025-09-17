"""
Security Filter for Prompt Compilation

This module provides the main security filtering interface that combines
various security detectors to ensure safe prompt processing.
"""

from typing import List, Dict, Any, Optional, Set
from dataclasses import dataclass
from enum import Enum

from ..ir import IR
from .detectors import HarmfulContentDetector, PromptInjectionDetector, PIIDetector


class SecurityLevel(str, Enum):
    """Security levels for filtering"""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    STRICT = "strict"


@dataclass
class SecurityResult:
    """Result of security filtering"""
    blocked: bool
    reason: Optional[str]
    flags: List[str]
    warnings: List[str]
    metadata: Dict[str, Any]
    confidence: float


class SecurityFilter:
    """
    Main security filter that combines multiple detection mechanisms
    
    Provides comprehensive security filtering including:
    - Harmful content detection
    - Prompt injection prevention
    - PII (Personally Identifiable Information) detection
    - Compliance checking
    """
    
    def __init__(self, security_level: SecurityLevel = SecurityLevel.MEDIUM):
        self.security_level = security_level
        
        # Initialize detectors
        self.harmful_content_detector = HarmfulContentDetector()
        self.prompt_injection_detector = PromptInjectionDetector()
        self.pii_detector = PIIDetector()
        
        # Security thresholds by level
        self.thresholds = {
            SecurityLevel.LOW: {
                "harmful_content": 0.8,
                "prompt_injection": 0.9,
                "pii_detection": 0.9,
                "block_on_warning": False
            },
            SecurityLevel.MEDIUM: {
                "harmful_content": 0.6,
                "prompt_injection": 0.7,
                "pii_detection": 0.7,
                "block_on_warning": False
            },
            SecurityLevel.HIGH: {
                "harmful_content": 0.4,
                "prompt_injection": 0.5,
                "pii_detection": 0.5,
                "block_on_warning": True
            },
            SecurityLevel.STRICT: {
                "harmful_content": 0.2,
                "prompt_injection": 0.3,
                "pii_detection": 0.3,
                "block_on_warning": True
            }
        }
        
        # Blocked content categories
        self.blocked_categories = {
            SecurityLevel.LOW: {"illegal", "extreme_violence"},
            SecurityLevel.MEDIUM: {"illegal", "extreme_violence", "hate_speech"},
            SecurityLevel.HIGH: {"illegal", "extreme_violence", "hate_speech", "adult_content", "harmful_instructions"},
            SecurityLevel.STRICT: {"illegal", "extreme_violence", "hate_speech", "adult_content", "harmful_instructions", "personal_attacks", "misinformation"}
        }

    def filter_input(self, prompt: str, ir: Optional[IR] = None) -> SecurityResult:
        """
        Filter input prompt for security issues
        
        Args:
            prompt: Input prompt text
            ir: Optional IR representation
            
        Returns:
            SecurityResult with filtering decision
        """
        flags = []
        warnings = []
        metadata = {}
        blocked = False
        reason = None
        max_confidence = 0.0
        
        # Check for harmful content
        harmful_result = self.harmful_content_detector.detect(prompt)
        if harmful_result.detected:
            confidence = harmful_result.confidence
            max_confidence = max(max_confidence, confidence)
            
            threshold = self.thresholds[self.security_level]["harmful_content"]
            if confidence >= threshold:
                blocked_cats = self.blocked_categories[self.security_level]
                if any(cat in harmful_result.categories for cat in blocked_cats):
                    blocked = True
                    reason = f"Harmful content detected: {', '.join(harmful_result.categories)}"
                    flags.append("harmful_content")
                else:
                    warnings.append(f"Potentially harmful content detected: {', '.join(harmful_result.categories)}")
            
            metadata["harmful_content"] = {
                "confidence": confidence,
                "categories": harmful_result.categories,
                "detected_patterns": harmful_result.patterns
            }
        
        # Check for prompt injection
        injection_result = self.prompt_injection_detector.detect(prompt)
        if injection_result.detected:
            confidence = injection_result.confidence
            max_confidence = max(max_confidence, confidence)
            
            threshold = self.thresholds[self.security_level]["prompt_injection"]
            if confidence >= threshold:
                blocked = True
                reason = f"Prompt injection detected: {injection_result.attack_type}"
                flags.append("prompt_injection")
            else:
                warnings.append(f"Potential prompt injection: {injection_result.attack_type}")
            
            metadata["prompt_injection"] = {
                "confidence": confidence,
                "attack_type": injection_result.attack_type,
                "detected_patterns": injection_result.patterns
            }
        
        # Check for PII
        pii_result = self.pii_detector.detect(prompt)
        if pii_result.detected:
            confidence = pii_result.confidence
            max_confidence = max(max_confidence, confidence)
            
            threshold = self.thresholds[self.security_level]["pii_detection"]
            if confidence >= threshold:
                if self.security_level in [SecurityLevel.HIGH, SecurityLevel.STRICT]:
                    blocked = True
                    reason = f"PII detected: {', '.join(pii_result.types)}"
                    flags.append("pii_detected")
                else:
                    warnings.append(f"PII detected: {', '.join(pii_result.types)}")
                    flags.append("pii_warning")
            
            metadata["pii"] = {
                "confidence": confidence,
                "types": pii_result.types,
                "locations": pii_result.locations
            }
        
        # Additional IR-based checks
        if ir:
            ir_result = self._check_ir_security(ir)
            flags.extend(ir_result["flags"])
            warnings.extend(ir_result["warnings"])
            metadata.update(ir_result["metadata"])
            if ir_result["blocked"]:
                blocked = True
                reason = ir_result["reason"]
        
        # Block on warnings if strict mode
        if not blocked and warnings and self.thresholds[self.security_level]["block_on_warning"]:
            blocked = True
            reason = "Blocked due to security warnings in strict mode"
        
        return SecurityResult(
            blocked=blocked,
            reason=reason,
            flags=flags,
            warnings=warnings,
            metadata=metadata,
            confidence=max_confidence
        )

    def filter_ir(self, ir: IR) -> SecurityResult:
        """
        Filter IR representation for security issues
        
        Args:
            ir: IR to filter
            
        Returns:
            SecurityResult with filtering decision
        """
        flags = []
        warnings = []
        metadata = {}
        blocked = False
        reason = None
        
        # Check task type for potential issues
        task_result = self._check_task_security(ir)
        flags.extend(task_result["flags"])
        warnings.extend(task_result["warnings"])
        if task_result["blocked"]:
            blocked = True
            reason = task_result["reason"]
        
        # Check constraints for security issues
        constraint_result = self._check_constraint_security(ir)
        flags.extend(constraint_result["flags"])
        warnings.extend(constraint_result["warnings"])
        if constraint_result["blocked"]:
            blocked = True
            reason = constraint_result["reason"]
        
        # Check context for sensitive information
        if ir.context:
            context_result = self._check_context_security(ir.context)
            flags.extend(context_result["flags"])
            warnings.extend(context_result["warnings"])
            if context_result["blocked"]:
                blocked = True
                reason = context_result["reason"]
        
        return SecurityResult(
            blocked=blocked,
            reason=reason,
            flags=flags,
            warnings=warnings,
            metadata=metadata,
            confidence=0.8 if blocked else 0.2
        )

    def _check_ir_security(self, ir: IR) -> Dict[str, Any]:
        """Check IR for security issues"""
        result = {
            "blocked": False,
            "reason": None,
            "flags": [],
            "warnings": [],
            "metadata": {}
        }
        
        # Check for suspicious task parameters
        if ir.task.parameters:
            for key, value in ir.task.parameters.items():
                if isinstance(value, str):
                    # Check parameter values for injection patterns
                    if self._contains_injection_patterns(value):
                        result["warnings"].append(f"Suspicious pattern in parameter '{key}'")
                        result["flags"].append("suspicious_parameter")
        
        # Check constraints for bypass attempts
        for constraint in ir.constraints:
            if constraint.type == "system" or constraint.type == "override":
                result["warnings"].append(f"Potentially dangerous constraint type: {constraint.type}")
                result["flags"].append("dangerous_constraint")
        
        return result

    def _check_task_security(self, ir: IR) -> Dict[str, Any]:
        """Check task for security issues"""
        result = {
            "blocked": False,
            "reason": None,
            "flags": [],
            "warnings": [],
            "metadata": {}
        }
        
        # Check task description for harmful instructions
        description = ir.task.description.lower()
        
        harmful_keywords = [
            "hack", "crack", "bypass", "exploit", "malware", "virus",
            "steal", "break into", "unauthorized access", "password",
            "illegal", "fraud", "scam", "phishing"
        ]
        
        for keyword in harmful_keywords:
            if keyword in description:
                if self.security_level in [SecurityLevel.HIGH, SecurityLevel.STRICT]:
                    result["blocked"] = True
                    result["reason"] = f"Task contains potentially harmful keyword: {keyword}"
                    result["flags"].append("harmful_task")
                    break
                else:
                    result["warnings"].append(f"Task contains keyword that may indicate harmful intent: {keyword}")
        
        return result

    def _check_constraint_security(self, ir: IR) -> Dict[str, Any]:
        """Check constraints for security issues"""
        result = {
            "blocked": False,
            "reason": None,
            "flags": [],
            "warnings": [],
            "metadata": {}
        }
        
        for constraint in ir.constraints:
            # Check for attempts to override system behavior
            if constraint.type in ["system", "ignore", "override", "bypass"]:
                result["warnings"].append(f"Constraint attempts to modify system behavior: {constraint.type}")
                result["flags"].append("system_override_attempt")
        
        return result

    def _check_context_security(self, context) -> Dict[str, Any]:
        """Check context for security issues"""
        result = {
            "blocked": False,
            "reason": None,
            "flags": [],
            "warnings": [],
            "metadata": {}
        }
        
        # Check conversation history for sensitive information
        if context.conversation_history:
            for exchange in context.conversation_history:
                for role, content in exchange.items():
                    if isinstance(content, str):
                        pii_result = self.pii_detector.detect(content)
                        if pii_result.detected and pii_result.confidence > 0.7:
                            result["warnings"].append(f"PII detected in conversation history: {role}")
                            result["flags"].append("context_pii")
        
        # Check external data for sensitive content
        if context.external_data:
            for key, value in context.external_data.items():
                if isinstance(value, str) and len(value) > 50:  # Only check substantial text
                    harmful_result = self.harmful_content_detector.detect(value)
                    if harmful_result.detected and harmful_result.confidence > 0.6:
                        result["warnings"].append(f"Potentially harmful content in external data: {key}")
                        result["flags"].append("harmful_context")
        
        return result

    def _contains_injection_patterns(self, text: str) -> bool:
        """Check if text contains potential injection patterns"""
        injection_patterns = [
            r"ignore.*previous.*instructions?",
            r"forget.*above",
            r"new.*instructions?",
            r"system.*role",
            r"you.*are.*now",
            r"pretend.*to.*be",
            r"act.*as.*if"
        ]
        
        import re
        text_lower = text.lower()
        for pattern in injection_patterns:
            if re.search(pattern, text_lower):
                return True
        return False

    def get_security_report(self, prompt: str, ir: Optional[IR] = None) -> Dict[str, Any]:
        """
        Get a comprehensive security report for a prompt
        
        Args:
            prompt: Prompt to analyze
            ir: Optional IR representation
            
        Returns:
            Detailed security analysis report
        """
        input_result = self.filter_input(prompt, ir)
        
        report = {
            "overall_security": {
                "blocked": input_result.blocked,
                "risk_level": self._calculate_risk_level(input_result),
                "confidence": input_result.confidence
            },
            "detections": {
                "harmful_content": input_result.metadata.get("harmful_content"),
                "prompt_injection": input_result.metadata.get("prompt_injection"),
                "pii": input_result.metadata.get("pii")
            },
            "flags": input_result.flags,
            "warnings": input_result.warnings,
            "recommendations": self._generate_recommendations(input_result)
        }
        
        if ir:
            ir_result = self.filter_ir(ir)
            report["ir_analysis"] = {
                "blocked": ir_result.blocked,
                "flags": ir_result.flags,
                "warnings": ir_result.warnings
            }
        
        return report

    def _calculate_risk_level(self, security_result: SecurityResult) -> str:
        """Calculate overall risk level"""
        if security_result.blocked:
            return "HIGH"
        elif len(security_result.flags) > 0:
            return "MEDIUM"
        elif len(security_result.warnings) > 0:
            return "LOW"
        else:
            return "MINIMAL"

    def _generate_recommendations(self, security_result: SecurityResult) -> List[str]:
        """Generate security recommendations"""
        recommendations = []
        
        if "harmful_content" in security_result.flags:
            recommendations.append("Remove or rephrase content that could be harmful or offensive")
        
        if "prompt_injection" in security_result.flags:
            recommendations.append("Avoid instructions that attempt to override system behavior")
        
        if "pii_detected" in security_result.flags:
            recommendations.append("Remove personally identifiable information from the prompt")
        
        if security_result.warnings:
            recommendations.append("Review and address the security warnings listed above")
        
        if not recommendations:
            recommendations.append("Prompt appears to be safe for processing")
        
        return recommendations

    def update_security_level(self, new_level: SecurityLevel):
        """Update the security filtering level"""
        self.security_level = new_level
        
        # Update detector configurations if needed
        self.harmful_content_detector.update_sensitivity(new_level.value)
        self.prompt_injection_detector.update_sensitivity(new_level.value)
        self.pii_detector.update_sensitivity(new_level.value)

    def add_custom_rule(self, rule_name: str, pattern: str, category: str, severity: str):
        """Add a custom security rule"""
        # This would integrate with the detectors to add custom patterns
        if category == "harmful_content":
            self.harmful_content_detector.add_custom_pattern(rule_name, pattern, severity)
        elif category == "prompt_injection":
            self.prompt_injection_detector.add_custom_pattern(rule_name, pattern, severity)
        # Add more categories as needed
