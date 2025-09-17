#!/usr/bin/env python3
"""
Command Line Interface for Meta Prompt Engine

This module provides a CLI for interacting with the Prompt Compiler system.
"""

import click
import json
import yaml
from typing import Optional, Dict, Any
from pathlib import Path

from src.compiler import PromptCompiler, CompilerConfig
from src.backend.generator import TargetType
from src.security.security_filter import SecurityLevel


@click.group()
@click.version_option(version="0.1.0")
@click.pass_context
def cli(ctx):
    """Meta Prompt Engine - A Prompt Compiler for LLM Interactions"""
    ctx.ensure_object(dict)


@cli.command()
@click.argument('prompt', required=False)
@click.option('--file', '-f', type=click.File('r'), help='Read prompt from file')
@click.option('--target', '-t', 
              type=click.Choice([t.value for t in TargetType]), 
              help='Target LLM type')
@click.option('--output', '-o', type=click.File('w'), 
              help='Output file (default: stdout)')
@click.option('--format', 'output_format', 
              type=click.Choice(['json', 'yaml', 'text']), 
              default='json',
              help='Output format')
@click.option('--config', type=click.Path(exists=True), 
              help='Configuration file')
@click.option('--no-optimize', is_flag=True, 
              help='Disable optimization')
@click.option('--no-security', is_flag=True, 
              help='Disable security filtering')
@click.option('--debug', is_flag=True, 
              help='Enable debug mode')
@click.option('--language', default='auto', 
              help='Input language (auto, zh, en)')
@click.pass_context
def compile(ctx, prompt, file, target, output, output_format, config, 
            no_optimize, no_security, debug, language):
    """Compile a natural language prompt"""
    
    # Read prompt from argument or file
    if file:
        prompt = file.read().strip()
    elif not prompt:
        click.echo("Error: No prompt provided. Use argument or --file option.", err=True)
        ctx.exit(1)
    
    # Load configuration
    compiler_config = _load_config(config)
    
    # Apply CLI overrides
    if no_optimize:
        compiler_config.enable_optimization = False
    if no_security:
        compiler_config.enable_security_filtering = False
    if debug:
        compiler_config.debug_mode = True
    if language != 'auto':
        compiler_config.language = language
    
    # Initialize compiler
    compiler = PromptCompiler(compiler_config)
    
    # Parse target
    target_type = None
    if target:
        target_type = TargetType(target)
    
    try:
        # Compile prompt
        result = compiler.compile(prompt, target_type)
        
        # Format output
        output_data = _format_compilation_result(result, output_format, debug)
        
        # Write output
        if output:
            output.write(output_data)
        else:
            click.echo(output_data)
            
        if not result.success:
            ctx.exit(1)
            
    except Exception as e:
        click.echo(f"Error: {str(e)}", err=True)
        if debug:
            import traceback
            traceback.print_exc()
        ctx.exit(1)


@cli.command()
@click.argument('prompt', required=False)
@click.option('--file', '-f', type=click.File('r'), help='Read prompt from file')
@click.option('--format', 'output_format', 
              type=click.Choice(['json', 'yaml', 'text']), 
              default='text',
              help='Output format')
@click.pass_context
def validate(ctx, prompt, file, output_format):
    """Validate a prompt without full compilation"""
    
    # Read prompt
    if file:
        prompt = file.read().strip()
    elif not prompt:
        click.echo("Error: No prompt provided. Use argument or --file option.", err=True)
        ctx.exit(1)
    
    # Initialize compiler
    compiler = PromptCompiler()
    
    try:
        # Validate prompt
        validation_result = compiler.validate_prompt(prompt)
        
        # Format output
        if output_format == 'json':
            output_data = json.dumps(validation_result, ensure_ascii=False, indent=2)
        elif output_format == 'yaml':
            output_data = yaml.dump(validation_result, allow_unicode=True, default_flow_style=False)
        else:
            output_data = _format_validation_text(validation_result)
        
        click.echo(output_data)
        
        if not validation_result['valid']:
            ctx.exit(1)
            
    except Exception as e:
        click.echo(f"Error: {str(e)}", err=True)
        ctx.exit(1)


@cli.command()
@click.argument('prompt', required=False)
@click.option('--file', '-f', type=click.File('r'), help='Read prompt from file')
@click.option('--format', 'output_format', 
              type=click.Choice(['json', 'yaml', 'text']), 
              default='text',
              help='Output format')
@click.pass_context
def security(ctx, prompt, file, output_format):
    """Analyze prompt security"""
    
    # Read prompt
    if file:
        prompt = file.read().strip()
    elif not prompt:
        click.echo("Error: No prompt provided. Use argument or --file option.", err=True)
        ctx.exit(1)
    
    # Initialize compiler
    compiler = PromptCompiler()
    
    try:
        # Get security report
        security_report = compiler.security_filter.get_security_report(prompt)
        
        # Format output
        if output_format == 'json':
            output_data = json.dumps(security_report, ensure_ascii=False, indent=2)
        elif output_format == 'yaml':
            output_data = yaml.dump(security_report, allow_unicode=True, default_flow_style=False)
        else:
            output_data = _format_security_text(security_report)
        
        click.echo(output_data)
        
        if security_report['overall_security']['blocked']:
            ctx.exit(1)
            
    except Exception as e:
        click.echo(f"Error: {str(e)}", err=True)
        ctx.exit(1)


@cli.command()
@click.argument('prompt', required=False)
@click.option('--file', '-f', type=click.File('r'), help='Read prompt from file')
@click.option('--format', 'output_format', 
              type=click.Choice(['json', 'yaml']), 
              default='json',
              help='Output format')
@click.pass_context
def export_ir(ctx, prompt, file, output_format):
    """Export prompt as Intermediate Representation"""
    
    # Read prompt
    if file:
        prompt = file.read().strip()
    elif not prompt:
        click.echo("Error: No prompt provided. Use argument or --file option.", err=True)
        ctx.exit(1)
    
    # Initialize compiler
    compiler = PromptCompiler()
    
    try:
        # Export IR
        ir_data = compiler.export_ir(prompt, output_format)
        click.echo(ir_data)
        
    except Exception as e:
        click.echo(f"Error: {str(e)}", err=True)
        ctx.exit(1)


@cli.command()
@click.argument('ir_file', type=click.File('r'))
@click.option('--target', '-t', 
              type=click.Choice([t.value for t in TargetType]), 
              help='Target LLM type')
@click.option('--format', 'input_format', 
              type=click.Choice(['json', 'yaml']), 
              default='json',
              help='Input format')
@click.pass_context
def compile_ir(ctx, ir_file, target, input_format):
    """Compile from Intermediate Representation"""
    
    # Initialize compiler
    compiler = PromptCompiler()
    
    try:
        # Read and import IR
        ir_data = ir_file.read()
        ir = compiler.import_ir(ir_data, input_format)
        
        # Parse target
        target_type = None
        if target:
            target_type = TargetType(target)
        
        # Generate from IR
        result = compiler.backend_generator.generate(ir, target_type)
        
        # Output result
        if isinstance(result.target_prompt, dict):
            output_data = json.dumps(result.target_prompt, ensure_ascii=False, indent=2)
        else:
            output_data = str(result.target_prompt)
        
        click.echo(output_data)
        
    except Exception as e:
        click.echo(f"Error: {str(e)}", err=True)
        ctx.exit(1)


@cli.command()
@click.option('--format', 'output_format', 
              type=click.Choice(['json', 'yaml', 'text']), 
              default='text',
              help='Output format')
def stats(output_format):
    """Show compiler statistics"""
    
    compiler = PromptCompiler()
    stats_data = compiler.get_compilation_stats()
    
    if output_format == 'json':
        output_data = json.dumps(stats_data, ensure_ascii=False, indent=2)
    elif output_format == 'yaml':
        output_data = yaml.dump(stats_data, allow_unicode=True, default_flow_style=False)
    else:
        output_data = _format_stats_text(stats_data)
    
    click.echo(output_data)


@cli.group()
def interactive():
    """Interactive mode commands"""
    pass


@interactive.command()
@click.option('--config', type=click.Path(exists=True), help='Configuration file')
def shell(config):
    """Start interactive shell"""
    
    # Load configuration
    compiler_config = _load_config(config)
    compiler = PromptCompiler(compiler_config)
    
    click.echo("Meta Prompt Engine Interactive Shell")
    click.echo("Type 'help' for commands, 'exit' to quit")
    click.echo()
    
    while True:
        try:
            user_input = click.prompt(">>> ", type=str)
            
            if user_input.lower() in ['exit', 'quit', 'q']:
                break
            elif user_input.lower() == 'help':
                _show_interactive_help()
                continue
            elif user_input.lower() == 'stats':
                stats_data = compiler.get_compilation_stats()
                click.echo(_format_stats_text(stats_data))
                continue
            elif user_input.lower().startswith('target '):
                # Change target
                target_name = user_input[7:].strip()
                try:
                    new_target = TargetType(target_name)
                    compiler.config.target = new_target
                    click.echo(f"Target changed to: {target_name}")
                except ValueError:
                    click.echo(f"Invalid target: {target_name}")
                    click.echo(f"Available targets: {[t.value for t in TargetType]}")
                continue
            
            # Compile the input
            result = compiler.compile(user_input)
            
            if result.success:
                click.echo("=" * 50)
                if isinstance(result.target_prompt, dict):
                    output_data = json.dumps(result.target_prompt, ensure_ascii=False, indent=2)
                else:
                    output_data = str(result.target_prompt)
                click.echo(output_data)
                
                if result.warnings:
                    click.echo(f"\nWarnings: {', '.join(result.warnings)}")
            else:
                click.echo(f"Compilation failed: {', '.join(result.errors)}")
            
        except KeyboardInterrupt:
            break
        except EOFError:
            break
    
    click.echo("\nGoodbye!")


def _load_config(config_path: Optional[str]) -> CompilerConfig:
    """Load configuration from file or use defaults"""
    if not config_path:
        return CompilerConfig()
    
    config_file = Path(config_path)
    if not config_file.exists():
        click.echo(f"Warning: Config file {config_path} not found, using defaults", err=True)
        return CompilerConfig()
    
    try:
        with open(config_file, 'r', encoding='utf-8') as f:
            if config_file.suffix.lower() == '.yaml' or config_file.suffix.lower() == '.yml':
                config_data = yaml.safe_load(f)
            else:
                config_data = json.load(f)
        
        # Create config with loaded data
        return CompilerConfig(**config_data)
        
    except Exception as e:
        click.echo(f"Warning: Failed to load config file: {e}, using defaults", err=True)
        return CompilerConfig()


def _format_compilation_result(result, output_format: str, debug: bool) -> str:
    """Format compilation result for output"""
    if output_format == 'json':
        output_data = {
            "success": result.success,
            "target_prompt": result.target_prompt,
            "target_type": result.target_type.value,
            "warnings": result.warnings,
            "errors": result.errors
        }
        
        if debug:
            output_data["metadata"] = result.metadata
            output_data["performance_metrics"] = result.performance_metrics
        
        return json.dumps(output_data, ensure_ascii=False, indent=2)
    
    elif output_format == 'yaml':
        output_data = {
            "success": result.success,
            "target_prompt": result.target_prompt,
            "target_type": result.target_type.value,
            "warnings": result.warnings,
            "errors": result.errors
        }
        
        if debug:
            output_data["metadata"] = result.metadata
            output_data["performance_metrics"] = result.performance_metrics
        
        return yaml.dump(output_data, allow_unicode=True, default_flow_style=False)
    
    else:  # text format
        lines = []
        
        if result.success:
            lines.append("✅ Compilation successful")
            lines.append(f"Target: {result.target_type.value}")
            lines.append("")
            lines.append("Generated Prompt:")
            lines.append("-" * 50)
            
            if isinstance(result.target_prompt, dict):
                lines.append(json.dumps(result.target_prompt, ensure_ascii=False, indent=2))
            else:
                lines.append(str(result.target_prompt))
        else:
            lines.append("❌ Compilation failed")
            if result.errors:
                lines.append(f"Errors: {', '.join(result.errors)}")
        
        if result.warnings:
            lines.append("")
            lines.append(f"⚠️  Warnings: {', '.join(result.warnings)}")
        
        if debug:
            lines.append("")
            lines.append("Debug Information:")
            lines.append("-" * 30)
            for key, value in result.performance_metrics.items():
                lines.append(f"{key}: {value}")
        
        return "\n".join(lines)


def _format_validation_text(validation_result: Dict[str, Any]) -> str:
    """Format validation result as text"""
    lines = []
    
    if validation_result['valid']:
        lines.append("✅ Prompt is valid")
        lines.append(f"Confidence: {validation_result['confidence']:.2f}")
        
        if 'task_type' in validation_result:
            lines.append(f"Task Type: {validation_result['task_type']}")
        if 'constraints_count' in validation_result:
            lines.append(f"Constraints: {validation_result['constraints_count']}")
        if 'has_style' in validation_result:
            lines.append(f"Has Style: {validation_result['has_style']}")
    else:
        lines.append("❌ Prompt validation failed")
        if validation_result['errors']:
            lines.append(f"Errors: {', '.join(validation_result['errors'])}")
    
    if validation_result['warnings']:
        lines.append(f"⚠️  Warnings: {', '.join(validation_result['warnings'])}")
    
    if 'security_issues' in validation_result and validation_result['security_issues']:
        lines.append("🚨 Security Issues Detected")
    
    return "\n".join(lines)


def _format_security_text(security_report: Dict[str, Any]) -> str:
    """Format security report as text"""
    lines = []
    
    overall = security_report['overall_security']
    
    if overall['blocked']:
        lines.append("🚨 BLOCKED - Security issues detected")
    else:
        lines.append("✅ Security check passed")
    
    lines.append(f"Risk Level: {overall['risk_level']}")
    lines.append(f"Confidence: {overall['confidence']:.2f}")
    
    if security_report['flags']:
        lines.append("")
        lines.append("Security Flags:")
        for flag in security_report['flags']:
            lines.append(f"  - {flag}")
    
    if security_report['warnings']:
        lines.append("")
        lines.append("Warnings:")
        for warning in security_report['warnings']:
            lines.append(f"  - {warning}")
    
    if security_report['recommendations']:
        lines.append("")
        lines.append("Recommendations:")
        for rec in security_report['recommendations']:
            lines.append(f"  - {rec}")
    
    return "\n".join(lines)


def _format_stats_text(stats_data: Dict[str, Any]) -> str:
    """Format statistics as text"""
    lines = [
        "Compiler Statistics:",
        "-" * 20,
        f"Total Compilations: {stats_data['total_compilations']}",
        f"Successful: {stats_data['successful_compilations']}",
        f"Success Rate: {stats_data['successful_compilations']/max(1, stats_data['total_compilations'])*100:.1f}%",
        f"Average Time: {stats_data['average_time']:.3f}s",
        f"Cache Hits: {stats_data['cache_hits']}"
    ]
    
    return "\n".join(lines)


def _show_interactive_help():
    """Show help for interactive mode"""
    help_text = """
Interactive Shell Commands:
  help          - Show this help
  exit, quit, q - Exit the shell
  stats         - Show compiler statistics
  target <name> - Change target LLM type
  
  Any other input will be compiled as a prompt.
  
Available targets: openai, anthropic, local_llm, generic
"""
    click.echo(help_text)


if __name__ == '__main__':
    cli()
