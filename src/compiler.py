"""
Main Prompt Compiler

This module provides the main PromptCompiler class that orchestrates the entire
compilation pipeline from natural language input to target-specific output.
"""

from typing import Dict, List, Any, Optional, Union
from dataclasses import dataclass
from datetime import datetime
import json

from .ir import IR
from .frontend import PromptParser
from .optimizer import PromptOptimizer
from .backend import BackendGenerator, TargetType
from .security import SecurityFilter


@dataclass
class CompilationResult:
    """Result of the complete compilation process"""
    success: bool
    target_prompt: Union[Dict[str, Any], str]
    ir: Optional[IR]
    target_type: TargetType
    metadata: Dict[str, Any]
    warnings: List[str]
    errors: List[str]
    performance_metrics: Dict[str, float]


@dataclass 
class CompilerConfig:
    """Configuration for the prompt compiler"""
    target: Optional[TargetType] = None
    enable_optimization: bool = True
    enable_security_filtering: bool = True
    enable_llm_optimization: bool = False
    language: str = "auto"
    debug_mode: bool = False
    max_optimization_passes: int = 3
    
    # Security settings
    block_harmful_content: bool = True
    block_prompt_injection: bool = True
    block_pii_leakage: bool = True
    
    # Performance settings
    enable_caching: bool = False
    timeout_seconds: float = 30.0


class PromptCompiler:
    """
    Main Prompt Compiler
    
    Orchestrates the complete compilation pipeline:
    1. Parse natural language prompt (Frontend)
    2. Optimize intermediate representation (Middle-end)
    3. Apply security filtering (Security layer)
    4. Generate target-specific output (Backend)
    
    Example:
        compiler = PromptCompiler()
        result = compiler.compile("写一个科幻短篇，1000字以内，风格像刘慈欣")
        print(result.target_prompt)
    """
    
    def __init__(self, config: Optional[CompilerConfig] = None):
        self.config = config or CompilerConfig()
        
        # Initialize components
        self.parser = PromptParser(language=self.config.language)
        self.optimizer = PromptOptimizer(enable_llm_optimization=self.config.enable_llm_optimization)
        self.backend_generator = BackendGenerator()
        self.security_filter = SecurityFilter()
        
        # Performance tracking
        self.compilation_stats = {
            "total_compilations": 0,
            "successful_compilations": 0,
            "average_time": 0.0,
            "cache_hits": 0
        }
        
        # Simple caching (in production, use Redis or similar)
        self._cache = {} if self.config.enable_caching else None

    def compile(self, prompt: str, target: Optional[TargetType] = None, 
                config_override: Optional[Dict[str, Any]] = None) -> CompilationResult:
        """
        Compile a natural language prompt into target-specific format
        
        Args:
            prompt: Natural language prompt to compile
            target: Target LLM type (uses config default if None)
            config_override: Temporary configuration overrides
            
        Returns:
            CompilationResult with compiled prompt and metadata
        """
        start_time = datetime.now()
        
        # Apply configuration overrides
        effective_config = self._apply_config_override(config_override)
        
        # Use target from parameter, config, or auto-select
        target = target or effective_config.target
        
        # Check cache first
        if self._cache is not None:
            cache_key = self._generate_cache_key(prompt, target, effective_config)
            if cache_key in self._cache:
                self.compilation_stats["cache_hits"] += 1
                cached_result = self._cache[cache_key]
                cached_result.metadata["cache_hit"] = True
                return cached_result
        
        # Initialize result tracking
        errors = []
        warnings = []
        metadata = {
            "compilation_timestamp": start_time.isoformat(),
            "compiler_version": "0.1.0",
            "config": effective_config.__dict__
        }
        
        try:
            # Stage 1: Frontend Parsing
            parse_start = datetime.now()
            parse_result = self.parser.parse(prompt)
            parse_time = (datetime.now() - parse_start).total_seconds()
            
            if not parse_result.success or parse_result.ir is None:
                errors.extend(parse_result.errors)
                warnings.extend(parse_result.warnings)
                return self._create_error_result(
                    "Parsing failed", target, metadata, errors, warnings, start_time
                )
            
            ir = parse_result.ir
            warnings.extend(parse_result.warnings)
            metadata["parse_time"] = parse_time
            metadata["parse_confidence"] = parse_result.confidence
            
            # Stage 2: Security Filtering (Pre-optimization)
            if effective_config.enable_security_filtering:
                security_start = datetime.now()
                security_result = self.security_filter.filter_input(prompt, ir)
                security_time = (datetime.now() - security_start).total_seconds()
                
                if security_result.blocked:
                    errors.append(f"Security filter blocked prompt: {security_result.reason}")
                    return self._create_error_result(
                        "Security filter blocked prompt", target, metadata, errors, warnings, start_time
                    )
                
                warnings.extend(security_result.warnings)
                metadata["security_time"] = security_time
                metadata["security_flags"] = security_result.flags
            
            # Stage 3: Optimization
            if effective_config.enable_optimization:
                optimization_start = datetime.now()
                optimization_result = self.optimizer.optimize(ir)
                optimization_time = (datetime.now() - optimization_start).total_seconds()
                
                ir = optimization_result.optimized_ir
                warnings.extend(optimization_result.warnings)
                metadata["optimization_time"] = optimization_time
                metadata["optimizations_applied"] = optimization_result.applied_optimizations
                metadata["improvement_score"] = optimization_result.improvement_score
            
            # Stage 4: Security Filtering (Post-optimization)
            if effective_config.enable_security_filtering:
                post_security_result = self.security_filter.filter_ir(ir)
                if post_security_result.blocked:
                    errors.append(f"Post-optimization security check failed: {post_security_result.reason}")
                    return self._create_error_result(
                        "Post-optimization security check failed", target, metadata, errors, warnings, start_time
                    )
                warnings.extend(post_security_result.warnings)
            
            # Stage 5: Backend Generation
            generation_start = datetime.now()
            generation_result = self.backend_generator.generate(ir, target)
            generation_time = (datetime.now() - generation_start).total_seconds()
            
            warnings.extend(generation_result.warnings)
            metadata.update(generation_result.metadata)
            metadata["generation_time"] = generation_time
            
            # Calculate total time
            total_time = (datetime.now() - start_time).total_seconds()
            
            # Create successful result
            result = CompilationResult(
                success=True,
                target_prompt=generation_result.target_prompt,
                ir=ir,
                target_type=generation_result.target_type,
                metadata=metadata,
                warnings=warnings,
                errors=errors,
                performance_metrics={
                    "total_time": total_time,
                    "parse_time": metadata.get("parse_time", 0),
                    "optimization_time": metadata.get("optimization_time", 0),
                    "security_time": metadata.get("security_time", 0),
                    "generation_time": generation_time
                }
            )
            
            # Cache the result
            if self._cache is not None:
                cache_key = self._generate_cache_key(prompt, target, effective_config)
                self._cache[cache_key] = result
            
            # Update statistics
            self._update_stats(True, total_time)
            
            return result
            
        except Exception as e:
            errors.append(f"Compilation failed with exception: {str(e)}")
            self._update_stats(False, (datetime.now() - start_time).total_seconds())
            return self._create_error_result(
                f"Internal error: {str(e)}", target, metadata, errors, warnings, start_time
            )

    def compile_batch(self, prompts: List[str], target: Optional[TargetType] = None) -> List[CompilationResult]:
        """
        Compile multiple prompts in batch
        
        Args:
            prompts: List of prompts to compile
            target: Target type for all prompts
            
        Returns:
            List of CompilationResults
        """
        results = []
        for prompt in prompts:
            result = self.compile(prompt, target)
            results.append(result)
        return results

    def validate_prompt(self, prompt: str) -> Dict[str, Any]:
        """
        Validate a prompt without full compilation
        
        Args:
            prompt: Prompt to validate
            
        Returns:
            Validation result dictionary
        """
        parse_result = self.parser.parse(prompt)
        
        validation = {
            "valid": parse_result.success,
            "confidence": parse_result.confidence,
            "warnings": parse_result.warnings,
            "errors": parse_result.errors
        }
        
        if parse_result.ir:
            validation["task_type"] = parse_result.ir.task.type.value
            validation["constraints_count"] = len(parse_result.ir.constraints)
            validation["has_style"] = parse_result.ir.style is not None
            
            # Security validation
            if self.config.enable_security_filtering:
                security_result = self.security_filter.filter_input(prompt, parse_result.ir)
                validation["security_issues"] = security_result.blocked
                validation["security_flags"] = security_result.flags
        
        return validation

    def get_compilation_stats(self) -> Dict[str, Any]:
        """Get compilation performance statistics"""
        return self.compilation_stats.copy()

    def clear_cache(self):
        """Clear the compilation cache"""
        if self._cache is not None:
            self._cache.clear()

    def preview_optimization(self, prompt: str) -> Dict[str, Any]:
        """
        Preview what optimizations would be applied without full compilation
        
        Args:
            prompt: Prompt to analyze
            
        Returns:
            Dictionary with optimization preview
        """
        parse_result = self.parser.parse(prompt)
        if not parse_result.success or parse_result.ir is None:
            return {
                "success": False,
                "error": "Failed to parse prompt"
            }
        
        original_ir = parse_result.ir
        optimization_result = self.optimizer.optimize(original_ir)
        
        return {
            "success": True,
            "original_constraints": len(original_ir.constraints),
            "optimized_constraints": len(optimization_result.optimized_ir.constraints),
            "applied_optimizations": optimization_result.applied_optimizations,
            "improvement_score": optimization_result.improvement_score,
            "warnings": optimization_result.warnings,
            "before": {
                "task_description": original_ir.task.description,
                "constraints": [c.dict() for c in original_ir.constraints],
                "style": original_ir.style.dict() if original_ir.style else None
            },
            "after": {
                "task_description": optimization_result.optimized_ir.task.description,
                "constraints": [c.dict() for c in optimization_result.optimized_ir.constraints],
                "style": optimization_result.optimized_ir.style.dict() if optimization_result.optimized_ir.style else None
            }
        }

    def _apply_config_override(self, config_override: Optional[Dict[str, Any]]) -> CompilerConfig:
        """Apply temporary configuration overrides"""
        if not config_override:
            return self.config
        
        # Create a copy of current config
        new_config = CompilerConfig(**self.config.__dict__)
        
        # Apply overrides
        for key, value in config_override.items():
            if hasattr(new_config, key):
                setattr(new_config, key, value)
        
        return new_config

    def _generate_cache_key(self, prompt: str, target: Optional[TargetType], 
                          config: CompilerConfig) -> str:
        """Generate cache key for prompt compilation"""
        import hashlib
        
        cache_data = {
            "prompt": prompt,
            "target": target.value if target else None,
            "enable_optimization": config.enable_optimization,
            "enable_security_filtering": config.enable_security_filtering,
            "language": config.language
        }
        
        cache_string = json.dumps(cache_data, sort_keys=True)
        return hashlib.md5(cache_string.encode()).hexdigest()

    def _create_error_result(self, error_message: str, target: Optional[TargetType],
                           metadata: Dict[str, Any], errors: List[str], 
                           warnings: List[str], start_time: datetime) -> CompilationResult:
        """Create an error result"""
        total_time = (datetime.now() - start_time).total_seconds()
        
        return CompilationResult(
            success=False,
            target_prompt="",
            ir=None,
            target_type=target or TargetType.GENERIC,
            metadata=metadata,
            warnings=warnings,
            errors=errors,
            performance_metrics={
                "total_time": total_time,
                "parse_time": 0,
                "optimization_time": 0,
                "security_time": 0,
                "generation_time": 0
            }
        )

    def _update_stats(self, success: bool, time_taken: float):
        """Update compilation statistics"""
        self.compilation_stats["total_compilations"] += 1
        if success:
            self.compilation_stats["successful_compilations"] += 1
        
        # Update average time (simple moving average)
        current_avg = self.compilation_stats["average_time"]
        total_compilations = self.compilation_stats["total_compilations"]
        self.compilation_stats["average_time"] = (
            (current_avg * (total_compilations - 1) + time_taken) / total_compilations
        )

    def export_ir(self, prompt: str, format: str = "json") -> str:
        """
        Export the IR representation of a prompt
        
        Args:
            prompt: Prompt to parse
            format: Export format ("json", "yaml", "dict")
            
        Returns:
            Serialized IR representation
        """
        parse_result = self.parser.parse(prompt)
        if not parse_result.success or parse_result.ir is None:
            raise ValueError("Failed to parse prompt")
        
        ir_dict = parse_result.ir.to_dict()
        
        if format.lower() == "json":
            return json.dumps(ir_dict, ensure_ascii=False, indent=2)
        elif format.lower() == "yaml":
            import yaml
            return yaml.dump(ir_dict, allow_unicode=True, default_flow_style=False)
        elif format.lower() == "dict":
            return str(ir_dict)
        else:
            raise ValueError(f"Unsupported format: {format}")

    def import_ir(self, ir_data: str, format: str = "json") -> IR:
        """
        Import IR from serialized representation
        
        Args:
            ir_data: Serialized IR data
            format: Data format ("json", "yaml", "dict")
            
        Returns:
            IR object
        """
        if format.lower() == "json":
            ir_dict = json.loads(ir_data)
        elif format.lower() == "yaml":
            import yaml
            ir_dict = yaml.safe_load(ir_data)
        else:
            raise ValueError(f"Unsupported format: {format}")
        
        return IR.from_dict(ir_dict)
