#!/usr/bin/env python3
"""
Setup script for Meta Prompt Engine

This script provides installation and packaging for the Prompt Compiler system.
"""

from setuptools import setup, find_packages
import os

# Read the README file
def read_readme():
    readme_path = os.path.join(os.path.dirname(__file__), "README.md")
    if os.path.exists(readme_path):
        with open(readme_path, "r", encoding="utf-8") as f:
            return f.read()
    return "Meta Prompt Engine - A comprehensive Prompt Compiler system"

# Read requirements
def read_requirements():
    req_path = os.path.join(os.path.dirname(__file__), "requirements.txt")
    if os.path.exists(req_path):
        with open(req_path, "r", encoding="utf-8") as f:
            return [line.strip() for line in f if line.strip() and not line.startswith("#")]
    return []

setup(
    name="meta-prompt-engine",
    version="0.1.0",
    author="Meta Prompt Engine Team",
    author_email="team@metapromptengine.com",
    description="A comprehensive Prompt Compiler system for LLM interactions",
    long_description=read_readme(),
    long_description_content_type="text/markdown",
    url="https://github.com/your-org/meta-prompt-engine",
    packages=find_packages(),
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: Developers",
        "Intended Audience :: Science/Research",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Topic :: Software Development :: Libraries :: Python Modules",
        "Topic :: Scientific/Engineering :: Artificial Intelligence",
        "Topic :: Text Processing :: Linguistic",
    ],
    python_requires=">=3.8",
    install_requires=read_requirements(),
    extras_require={
        "dev": [
            "pytest>=7.0.0",
            "black>=23.0.0",
            "isort>=5.12.0",
            "mypy>=1.0.0",
            "flake8>=6.0.0",
        ],
        "nlp": [
            "spacy>=3.6.0",
            "zh-core-web-sm @ https://github.com/explosion/spacy-models/releases/download/zh_core_web_sm-3.6.0/zh_core_web_sm-3.6.0-py3-none-any.whl",
            "en-core-web-sm @ https://github.com/explosion/spacy-models/releases/download/en_core_web_sm-3.6.0/en_core_web_sm-3.6.0-py3-none-any.whl",
        ],
        "llm": [
            "openai>=1.0.0",
            "anthropic>=0.20.0",
        ]
    },
    entry_points={
        "console_scripts": [
            "prompt-compiler=cli:cli",
            "meta-prompt=cli:cli",
        ],
    },
    include_package_data=True,
    package_data={
        "": ["*.yaml", "*.json", "*.md"],
        "config": ["*.yaml"],
    },
    project_urls={
        "Bug Reports": "https://github.com/your-org/meta-prompt-engine/issues",
        "Source": "https://github.com/your-org/meta-prompt-engine",
        "Documentation": "https://meta-prompt-engine.readthedocs.io/",
    },
    keywords=[
        "prompt", "compiler", "llm", "ai", "natural-language-processing",
        "chatgpt", "claude", "prompt-engineering", "optimization", "security"
    ],
)
