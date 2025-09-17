#!/usr/bin/env python3
"""
Tests for the main PromptCompiler class

This module contains comprehensive tests for the core compilation functionality.
"""

import unittest
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.compiler import PromptCompiler, CompilerConfig
from src.backend.generator import TargetType
from src.security.security_filter import SecurityLevel
from src.ir import TaskType


class TestPromptCompiler(unittest.TestCase):
    """Test cases for PromptCompiler"""
    
    def setUp(self):
        """Set up test fixtures"""
        self.compiler = PromptCompiler()
        
    def test_basic_compilation(self):
        """Test basic prompt compilation"""
        prompt = "写一个简单的Python函数来计算斐波那契数列"
        result = self.compiler.compile(prompt)
        
        self.assertTrue(result.success)
        self.assertIsNotNone(result.target_prompt)
        self.assertIsNotNone(result.ir)
        self.assertEqual(result.ir.task.type, TaskType.CODE_GENERATION)
        
    def test_english_prompt(self):
        """Test English prompt compilation"""
        prompt = "Write a Python function to sort a list of numbers"
        result = self.compiler.compile(prompt)
        
        self.assertTrue(result.success)
        self.assertIsNotNone(result.target_prompt)
        
    def test_target_specific_compilation(self):
        """Test compilation for specific targets"""
        prompt = "创作一个关于未来的短篇故事"
        
        for target in [TargetType.OPENAI, TargetType.ANTHROPIC, TargetType.LOCAL_LLM]:
            with self.subTest(target=target):
                result = self.compiler.compile(prompt, target=target)
                self.assertTrue(result.success)
                self.assertEqual(result.target_type, target)
    
    def test_constraint_parsing(self):
        """Test constraint parsing and handling"""
        prompt = "写一个不超过200字的故事"
        result = self.compiler.compile(prompt)
        
        self.assertTrue(result.success)
        self.assertIsNotNone(result.ir)
        
        # Check for length constraint
        length_constraints = result.ir.get_constraints_by_type("length")
        self.assertGreater(len(length_constraints), 0)
        
    def test_style_detection(self):
        """Test style detection and processing"""
        prompt = "用刘慈欣的风格写一个科幻故事"
        result = self.compiler.compile(prompt)
        
        self.assertTrue(result.success)
        self.assertIsNotNone(result.ir.style)
        self.assertIsNotNone(result.ir.style.reference_author)
        
    def test_empty_prompt(self):
        """Test handling of empty prompt"""
        prompt = ""
        result = self.compiler.compile(prompt)
        
        self.assertFalse(result.success)
        self.assertGreater(len(result.errors), 0)
        
    def test_validation_only(self):
        """Test prompt validation without compilation"""
        prompt = "分析人工智能的发展趋势"
        validation_result = self.compiler.validate_prompt(prompt)
        
        self.assertTrue(validation_result['valid'])
        self.assertGreater(validation_result['confidence'], 0.5)
        self.assertEqual(validation_result['task_type'], TaskType.ANALYZE.value)
        
    def test_batch_compilation(self):
        """Test batch compilation"""
        prompts = [
            "写一个Python函数",
            "翻译这句话：Hello World",
            "分析市场趋势"
        ]
        
        results = self.compiler.compile_batch(prompts)
        
        self.assertEqual(len(results), 3)
        for result in results:
            self.assertTrue(result.success)
            
    def test_ir_export_import(self):
        """Test IR export and import functionality"""
        prompt = "创建一个数据分析报告"
        
        # Export IR
        ir_json = self.compiler.export_ir(prompt, format="json")
        self.assertIsInstance(ir_json, str)
        self.assertGreater(len(ir_json), 0)
        
        # Import IR
        ir = self.compiler.import_ir(ir_json, format="json")
        self.assertIsNotNone(ir)
        self.assertEqual(ir.original_prompt, prompt)
        
    def test_configuration_override(self):
        """Test configuration override functionality"""
        prompt = "写一个技术文档"
        
        # Test with optimization disabled
        result = self.compiler.compile(prompt, config_override={"enable_optimization": False})
        self.assertTrue(result.success)
        
        # Test with different target
        result = self.compiler.compile(prompt, config_override={"target": "local_llm"})
        self.assertTrue(result.success)
        
    def test_compilation_stats(self):
        """Test compilation statistics tracking"""
        initial_stats = self.compiler.get_compilation_stats()
        
        # Perform some compilations
        prompts = ["测试1", "测试2", "测试3"]
        for prompt in prompts:
            self.compiler.compile(prompt)
            
        final_stats = self.compiler.get_compilation_stats()
        
        self.assertGreater(final_stats['total_compilations'], initial_stats['total_compilations'])
        self.assertGreaterEqual(final_stats['successful_compilations'], initial_stats['successful_compilations'])


class TestCompilerConfig(unittest.TestCase):
    """Test cases for CompilerConfig"""
    
    def test_default_config(self):
        """Test default configuration"""
        config = CompilerConfig()
        
        self.assertTrue(config.enable_optimization)
        self.assertTrue(config.enable_security_filtering)
        self.assertFalse(config.enable_llm_optimization)
        self.assertEqual(config.language, "auto")
        
    def test_custom_config(self):
        """Test custom configuration"""
        config = CompilerConfig(
            enable_optimization=False,
            security_level=SecurityLevel.HIGH,
            language="zh",
            debug_mode=True
        )
        
        self.assertFalse(config.enable_optimization)
        self.assertEqual(config.security_level, SecurityLevel.HIGH)
        self.assertEqual(config.language, "zh")
        self.assertTrue(config.debug_mode)
        
    def test_config_with_compiler(self):
        """Test using custom config with compiler"""
        config = CompilerConfig(enable_optimization=False)
        compiler = PromptCompiler(config)
        
        prompt = "写一个简单的例子"
        result = compiler.compile(prompt)
        
        self.assertTrue(result.success)
        # Optimization should be disabled
        self.assertEqual(len(result.metadata.get('optimizations_applied', [])), 0)


if __name__ == '__main__':
    unittest.main()
