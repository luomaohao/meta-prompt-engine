"""
Intermediate Representation (IR) for the Prompt Compiler

This module defines the core data structures for representing parsed and optimized prompts
in a standardized, language-agnostic format.
"""

from typing import Dict, List, Optional, Any, Union
from enum import Enum
from pydantic import BaseModel, Field, validator
from datetime import datetime


class TaskType(str, Enum):
    """Enumeration of supported task types"""
    GENERATE_TEXT = "generate_text"
    SUMMARIZE = "summarize"
    TRANSLATE = "translate" 
    ANALYZE = "analyze"
    CODE_GENERATION = "code_generation"
    QUESTION_ANSWERING = "question_answering"
    CREATIVE_WRITING = "creative_writing"
    CLASSIFICATION = "classification"
    EXTRACTION = "extraction"
    CONVERSATION = "conversation"
    OTHER = "other"


class OutputFormat(str, Enum):
    """Enumeration of output formats"""
    TEXT = "text"
    JSON = "json"
    MARKDOWN = "markdown"
    CODE = "code"
    LIST = "list"
    TABLE = "table"
    XML = "xml"
    YAML = "yaml"


class StyleType(str, Enum):
    """Enumeration of writing/response styles"""
    FORMAL = "formal"
    INFORMAL = "informal"
    ACADEMIC = "academic"
    TECHNICAL = "technical"
    CREATIVE = "creative"
    CONVERSATIONAL = "conversational"
    PROFESSIONAL = "professional"
    CONCISE = "concise"
    DETAILED = "detailed"
    FRIENDLY = "friendly"


class Constraint(BaseModel):
    """Represents a constraint on the prompt execution"""
    type: str = Field(..., description="Type of constraint (length, format, style, etc.)")
    value: Union[str, int, float, bool] = Field(..., description="Constraint value")
    operator: str = Field(default="eq", description="Constraint operator (eq, lt, gt, le, ge, in, not_in)")
    
    class Config:
        schema_extra = {
            "examples": [
                {"type": "length", "value": 200, "operator": "le"},
                {"type": "language", "value": "Chinese", "operator": "eq"},
                {"type": "format", "value": "markdown", "operator": "eq"}
            ]
        }


class Context(BaseModel):
    """Represents contextual information for the prompt"""
    conversation_history: List[Dict[str, str]] = Field(default_factory=list)
    user_preferences: Dict[str, Any] = Field(default_factory=dict)
    domain_knowledge: Optional[str] = None
    external_data: Optional[Dict[str, Any]] = None
    timestamp: datetime = Field(default_factory=datetime.now)


class Task(BaseModel):
    """Represents the main task to be executed"""
    type: TaskType
    description: str
    input_data: Optional[Union[str, Dict[str, Any]]] = None
    parameters: Dict[str, Any] = Field(default_factory=dict)
    
    @validator('description')
    def description_not_empty(cls, v):
        if not v or not v.strip():
            raise ValueError('Task description cannot be empty')
        return v.strip()


class Style(BaseModel):
    """Represents the desired style for the output"""
    primary: StyleType
    secondary: Optional[StyleType] = None
    reference_author: Optional[str] = None
    reference_work: Optional[str] = None
    custom_instructions: Optional[str] = None


class IR(BaseModel):
    """
    Intermediate Representation of a parsed prompt
    
    This is the core data structure that represents a prompt after parsing
    and before optimization/generation.
    """
    # Core components
    task: Task
    constraints: List[Constraint] = Field(default_factory=list)
    style: Optional[Style] = None
    output_format: OutputFormat = OutputFormat.TEXT
    
    # Context and metadata
    context: Optional[Context] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)
    
    # Processing information
    original_prompt: str
    confidence_score: float = Field(default=1.0, ge=0.0, le=1.0)
    parse_warnings: List[str] = Field(default_factory=list)
    
    # Optimization tracking
    optimization_applied: List[str] = Field(default_factory=list)
    version: str = Field(default="1.0")
    
    class Config:
        schema_extra = {
            "example": {
                "task": {
                    "type": "creative_writing",
                    "description": "Write a sci-fi short story",
                    "parameters": {"genre": "science fiction", "length": "short"}
                },
                "constraints": [
                    {"type": "length", "value": 1000, "operator": "le"},
                    {"type": "language", "value": "Chinese", "operator": "eq"}
                ],
                "style": {
                    "primary": "creative",
                    "reference_author": "Liu Cixin"
                },
                "output_format": "text",
                "original_prompt": "帮我写一个科幻短篇，1000字以内，风格像刘慈欣",
                "confidence_score": 0.95
            }
        }
    
    def add_constraint(self, constraint_type: str, value: Any, operator: str = "eq") -> None:
        """Add a new constraint to the IR"""
        constraint = Constraint(type=constraint_type, value=value, operator=operator)
        self.constraints.append(constraint)
    
    def get_constraints_by_type(self, constraint_type: str) -> List[Constraint]:
        """Get all constraints of a specific type"""
        return [c for c in self.constraints if c.type == constraint_type]
    
    def has_constraint(self, constraint_type: str) -> bool:
        """Check if IR has a constraint of specific type"""
        return any(c.type == constraint_type for c in self.constraints)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert IR to dictionary format"""
        return self.dict()
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'IR':
        """Create IR instance from dictionary"""
        return cls(**data)
    
    def validate_constraints(self) -> List[str]:
        """Validate all constraints and return any issues"""
        issues = []
        
        # Check for conflicting constraints
        length_constraints = self.get_constraints_by_type("length")
        if len(length_constraints) > 1:
            # Check for conflicts like length <= 100 and length >= 200
            min_vals = [c.value for c in length_constraints if c.operator in ["ge", "gt"]]
            max_vals = [c.value for c in length_constraints if c.operator in ["le", "lt"]]
            if min_vals and max_vals and max(min_vals) > min(max_vals):
                issues.append("Conflicting length constraints detected")
        
        return issues
    
    def optimize_flag(self, optimization_name: str) -> None:
        """Mark that an optimization has been applied"""
        if optimization_name not in self.optimization_applied:
            self.optimization_applied.append(optimization_name)
