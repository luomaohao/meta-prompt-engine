#!/usr/bin/env python3
"""
Tests for the Intermediate Representation (IR) system

This module contains tests for IR construction, validation, and manipulation.
"""

import unittest
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.ir import IR, Task, TaskType, Constraint, Style, StyleType, OutputFormat, Context
from datetime import datetime


class TestIR(unittest.TestCase):
    """Test cases for IR class"""
    
    def setUp(self):
        """Set up test fixtures"""
        self.task = Task(
            type=TaskType.CREATIVE_WRITING,
            description="Write a science fiction story",
            parameters={"genre": "sci-fi", "length": "short"}
        )
        
        self.constraints = [
            Constraint(type="length", value=1000, operator="le"),
            Constraint(type="language", value="English", operator="eq")
        ]
        
        self.style = Style(
            primary=StyleType.CREATIVE,
            reference_author="Isaac Asimov"
        )
        
        self.ir = IR(
            task=self.task,
            constraints=self.constraints,
            style=self.style,
            output_format=OutputFormat.TEXT,
            original_prompt="Write a short sci-fi story like Isaac Asimov"
        )
    
    def test_ir_creation(self):
        """Test IR object creation"""
        self.assertIsNotNone(self.ir)
        self.assertEqual(self.ir.task.type, TaskType.CREATIVE_WRITING)
        self.assertEqual(len(self.ir.constraints), 2)
        self.assertEqual(self.ir.style.primary, StyleType.CREATIVE)
        self.assertEqual(self.ir.output_format, OutputFormat.TEXT)
    
    def test_add_constraint(self):
        """Test adding constraints to IR"""
        initial_count = len(self.ir.constraints)
        
        self.ir.add_constraint("format", "markdown", "eq")
        
        self.assertEqual(len(self.ir.constraints), initial_count + 1)
        
        # Check the constraint was added correctly
        format_constraints = self.ir.get_constraints_by_type("format")
        self.assertEqual(len(format_constraints), 1)
        self.assertEqual(format_constraints[0].value, "markdown")
    
    def test_get_constraints_by_type(self):
        """Test retrieving constraints by type"""
        length_constraints = self.ir.get_constraints_by_type("length")
        self.assertEqual(len(length_constraints), 1)
        self.assertEqual(length_constraints[0].value, 1000)
        
        # Test non-existent constraint type
        nonexistent_constraints = self.ir.get_constraints_by_type("nonexistent")
        self.assertEqual(len(nonexistent_constraints), 0)
    
    def test_has_constraint(self):
        """Test checking for constraint existence"""
        self.assertTrue(self.ir.has_constraint("length"))
        self.assertTrue(self.ir.has_constraint("language"))
        self.assertFalse(self.ir.has_constraint("format"))
    
    def test_to_dict_and_from_dict(self):
        """Test IR serialization and deserialization"""
        # Convert to dict
        ir_dict = self.ir.to_dict()
        self.assertIsInstance(ir_dict, dict)
        self.assertIn("task", ir_dict)
        self.assertIn("constraints", ir_dict)
        self.assertIn("original_prompt", ir_dict)
        
        # Convert back to IR
        reconstructed_ir = IR.from_dict(ir_dict)
        self.assertEqual(reconstructed_ir.task.type, self.ir.task.type)
        self.assertEqual(len(reconstructed_ir.constraints), len(self.ir.constraints))
        self.assertEqual(reconstructed_ir.original_prompt, self.ir.original_prompt)
    
    def test_validate_constraints(self):
        """Test constraint validation"""
        # Add conflicting constraints
        conflicting_ir = IR(
            task=self.task,
            constraints=[
                Constraint(type="length", value=1000, operator="le"),
                Constraint(type="length", value=1500, operator="ge")  # Conflict
            ],
            original_prompt="test"
        )
        
        issues = conflicting_ir.validate_constraints()
        self.assertGreater(len(issues), 0)
        
        # Test valid constraints
        issues = self.ir.validate_constraints()
        self.assertEqual(len(issues), 0)
    
    def test_optimization_tracking(self):
        """Test optimization tracking functionality"""
        self.assertEqual(len(self.ir.optimization_applied), 0)
        
        # Mark optimizations as applied
        self.ir.optimize_flag("constraint_rewrite")
        self.ir.optimize_flag("context_enhancement")
        
        self.assertEqual(len(self.ir.optimization_applied), 2)
        self.assertIn("constraint_rewrite", self.ir.optimization_applied)
        self.assertIn("context_enhancement", self.ir.optimization_applied)
        
        # Test duplicate marking (should not add twice)
        self.ir.optimize_flag("constraint_rewrite")
        self.assertEqual(len(self.ir.optimization_applied), 2)


class TestTask(unittest.TestCase):
    """Test cases for Task class"""
    
    def test_task_creation(self):
        """Test task creation with validation"""
        task = Task(
            type=TaskType.CODE_GENERATION,
            description="Create a sorting algorithm",
            parameters={"language": "Python", "complexity": "O(n log n)"}
        )
        
        self.assertEqual(task.type, TaskType.CODE_GENERATION)
        self.assertEqual(task.description, "Create a sorting algorithm")
        self.assertEqual(task.parameters["language"], "Python")
    
    def test_task_description_validation(self):
        """Test task description validation"""
        # Empty description should raise error
        with self.assertRaises(ValueError):
            Task(type=TaskType.GENERATE_TEXT, description="")
        
        # Whitespace-only description should raise error
        with self.assertRaises(ValueError):
            Task(type=TaskType.GENERATE_TEXT, description="   ")
        
        # Valid description should work
        task = Task(type=TaskType.GENERATE_TEXT, description="Valid description")
        self.assertEqual(task.description, "Valid description")


class TestConstraint(unittest.TestCase):
    """Test cases for Constraint class"""
    
    def test_constraint_creation(self):
        """Test constraint creation"""
        constraint = Constraint(
            type="length",
            value=500,
            operator="le"
        )
        
        self.assertEqual(constraint.type, "length")
        self.assertEqual(constraint.value, 500)
        self.assertEqual(constraint.operator, "le")
    
    def test_constraint_operators(self):
        """Test different constraint operators"""
        operators = ["eq", "le", "ge", "lt", "gt", "in", "not_in"]
        
        for op in operators:
            constraint = Constraint(type="test", value=100, operator=op)
            self.assertEqual(constraint.operator, op)
    
    def test_constraint_value_types(self):
        """Test different constraint value types"""
        # Integer value
        int_constraint = Constraint(type="length", value=100, operator="eq")
        self.assertIsInstance(int_constraint.value, int)
        
        # String value
        str_constraint = Constraint(type="language", value="English", operator="eq")
        self.assertIsInstance(str_constraint.value, str)
        
        # Boolean value
        bool_constraint = Constraint(type="include_examples", value=True, operator="eq")
        self.assertIsInstance(bool_constraint.value, bool)


class TestStyle(unittest.TestCase):
    """Test cases for Style class"""
    
    def test_style_creation(self):
        """Test style creation"""
        style = Style(
            primary=StyleType.ACADEMIC,
            secondary=StyleType.FORMAL,
            reference_author="John Doe",
            custom_instructions="Use technical terminology"
        )
        
        self.assertEqual(style.primary, StyleType.ACADEMIC)
        self.assertEqual(style.secondary, StyleType.FORMAL)
        self.assertEqual(style.reference_author, "John Doe")
        self.assertEqual(style.custom_instructions, "Use technical terminology")
    
    def test_minimal_style(self):
        """Test style with only primary style"""
        style = Style(primary=StyleType.CREATIVE)
        
        self.assertEqual(style.primary, StyleType.CREATIVE)
        self.assertIsNone(style.secondary)
        self.assertIsNone(style.reference_author)
        self.assertIsNone(style.custom_instructions)


class TestContext(unittest.TestCase):
    """Test cases for Context class"""
    
    def test_context_creation(self):
        """Test context creation"""
        context = Context(
            conversation_history=[
                {"user": "Hello", "assistant": "Hi there!"}
            ],
            user_preferences={"style": "formal", "length": "detailed"},
            domain_knowledge="Technical writing expertise",
            external_data={"project": "AI research"}
        )
        
        self.assertEqual(len(context.conversation_history), 1)
        self.assertEqual(context.user_preferences["style"], "formal")
        self.assertEqual(context.domain_knowledge, "Technical writing expertise")
        self.assertEqual(context.external_data["project"], "AI research")
        self.assertIsInstance(context.timestamp, datetime)
    
    def test_empty_context(self):
        """Test empty context creation"""
        context = Context()
        
        self.assertEqual(len(context.conversation_history), 0)
        self.assertEqual(len(context.user_preferences), 0)
        self.assertIsNone(context.domain_knowledge)
        self.assertIsNone(context.external_data)
        self.assertIsInstance(context.timestamp, datetime)


if __name__ == '__main__':
    unittest.main()
