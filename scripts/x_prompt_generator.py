#!/usr/bin/env python3
"""
/x: Enterprise Command System - Prompt Generator Module
Generates structured, engineered prompts for Claude.
"""

from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

import yaml


def load_commands_config() -> dict:
    """Load commands configuration from YAML file."""
    locations = [
        Path(__file__).parent.parent / "config" / "commands.yaml",  # Development
        Path.home() / ".claude" / "config" / "x" / "commands.yaml",  # Production
    ]

    for config_path in locations:
        if config_path.exists():
            with open(config_path, "r", encoding="utf-8") as f:
                return yaml.safe_load(f)

    return {"commands": {}, "defaults": {}}


def get_command_config(command: str, config: Optional[dict] = None) -> dict:
    """Get configuration for a specific command."""
    if config is None:
        config = load_commands_config()

    commands = config.get("commands", {})
    alias_map = config.get("alias_map", {})

    # Resolve alias if needed
    resolved_command = alias_map.get(command, command)

    # Get command config with defaults
    defaults = config.get("defaults", {})
    command_config = commands.get(resolved_command, {})

    # Merge defaults with command-specific config
    merged = {**defaults, **command_config}
    merged["name"] = resolved_command

    return merged


def get_command_guidelines(command: str) -> str:
    """Get command-specific development guidelines."""
    guidelines = {
        "dotnet": """
## .NET Development Guidelines
- Follow C# naming conventions (PascalCase for public, _camelCase for private)
- Use async/await for all I/O operations
- Implement proper error handling with Result pattern or exceptions
- Add XML documentation for public APIs
- Use nullable reference types
- Prefer records for DTOs
- Follow SOLID principles
""",
        "angular": """
## Angular Development Guidelines
- Use standalone components (no NgModules for new components)
- Implement OnPush change detection strategy
- Use signals for reactive state management
- Follow Angular style guide for file naming
- Use @if/@for/@switch control flow (not *ngIf/*ngFor)
- Implement proper error handling in services
- Add accessibility attributes (ARIA)
""",
        "design": """
## Design Guidelines
- Start with user needs and use cases analysis
- Consider scalability and maintainability from the start
- Document all trade-offs and decisions
- Provide clear implementation roadmap
- Include success criteria and validation approach
- Consider security implications
""",
        "test": """
## Testing Guidelines
- Follow AAA pattern (Arrange, Act, Assert)
- Test behavior, not implementation details
- Use meaningful test names (Method_Scenario_ExpectedResult)
- Include edge cases and error scenarios
- Aim for high coverage on critical paths
- Keep tests independent and isolated
""",
        "analyze": """
## Analysis Guidelines
- Provide evidence-based findings
- Quantify issues where possible (complexity metrics, performance numbers)
- Prioritize findings by severity and impact
- Include actionable recommendations
- Consider root causes, not just symptoms
""",
        "research": """
## Research Guidelines
- Use multiple authoritative sources
- Verify information across sources
- Note confidence levels for findings
- Include publication dates and relevance
- Summarize key takeaways
- Identify gaps requiring further research
""",
    }

    return guidelines.get(command, "")


def format_complexity_section(complexity: Dict[str, Any]) -> str:
    """Format complexity analysis for output."""
    factors = complexity.get("factors", {})
    matched = complexity.get("matched", {})

    section = f"""### Complexity Analysis
- **Score**: {complexity.get('score', 0)}/10
- **Level**: {complexity.get('level', 'medium')}
- **Token Budget**: {complexity.get('token_budget', 8000):,}

**Factor Breakdown**:
- Scope: {factors.get('scope', 0)}
- Domain: {factors.get('domain', 0)}
- Patterns: {factors.get('patterns', 0)}
- Keywords: {factors.get('keywords', 0)}
"""

    if matched.get("patterns"):
        section += f"\n**Matched Patterns**: {', '.join(matched['patterns'])}"

    if matched.get("keywords"):
        section += f"\n**Matched Keywords**: {', '.join(matched['keywords'])}"

    return section


def format_mcp_section(mcps: Dict[str, Any]) -> str:
    """Format MCP selection for output."""
    selected = mcps.get("selected", [])
    reasoning = mcps.get("reasoning", {})

    section = "### MCP Selection\n"

    for mcp in selected:
        reason = reasoning.get(mcp, "Auto-selected")
        section += f"- **{mcp}**: {reason}\n"

    if not selected:
        section += "- *No MCPs selected (simple task)*\n"

    return section


def generate_engineered_prompt(
    original: str,
    english: str,
    command: str,
    complexity: Dict[str, Any],
    mcps: Dict[str, Any],
    was_translated: bool = True,
    config: Optional[dict] = None,
) -> Dict[str, str]:
    """
    Generate a structured, engineered prompt.

    Args:
        original: Original user prompt
        english: English-translated prompt
        command: The /x: command being used
        complexity: Complexity analysis results
        mcps: MCP selection results
        was_translated: Whether translation occurred
        config: Optional commands configuration

    Returns:
        Dictionary with engineered prompt sections
    """
    command_config = get_command_config(command, config)
    guidelines = get_command_guidelines(command)

    # Build the engineered prompt
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M")

    header = f"""## /x:{command} Request
**Generated**: {timestamp}
**Command**: {command_config.get('description', command)}
"""

    # Request section
    request_section = "### Request\n"
    if was_translated and original != english:
        request_section += f"""**Original (Turkish)**:
> {original}

**Translated (English)**:
> {english}
"""
    else:
        request_section += f"""**Request**:
> {english}
"""

    # Complexity section
    complexity_section = format_complexity_section(complexity)

    # MCP section
    mcp_section = format_mcp_section(mcps)

    # Context section
    context_section = ""
    if command_config.get("agent"):
        agent = command_config["agent"]
        context_section = f"""### Agent Assignment
- **Primary**: {agent.get('primary', 'general')}
- **Support**: {', '.join(agent.get('support', []))}
"""

    # Guidelines section
    guidelines_section = guidelines if guidelines else ""

    # Execution section
    execution_section = """### Execution Instructions
1. Analyze the request thoroughly
2. Create a detailed implementation plan
3. Present the plan for user approval
4. Wait for user confirmation before implementing

**User Commands**:
- "execute" or "go" - Proceed with implementation
- "modify [changes]" - Adjust the plan
- "cancel" - Abort the operation
"""

    # Combine all sections
    full_prompt = f"""{header}
{request_section}
{complexity_section}
{mcp_section}
{context_section}
{guidelines_section}
{execution_section}
"""

    return {
        "full": full_prompt.strip(),
        "header": header.strip(),
        "request": request_section.strip(),
        "complexity": complexity_section.strip(),
        "mcps": mcp_section.strip(),
        "context": context_section.strip(),
        "guidelines": guidelines_section.strip(),
        "execution": execution_section.strip(),
        "command": command,
        "command_config": command_config,
    }


# CLI interface for testing
if __name__ == "__main__":
    import json
    import sys

    test_original = "profil kartı bileşeni oluştur"
    test_english = "create profile card component"
    test_complexity = {
        "score": 4.5,
        "level": "medium",
        "token_budget": 8000,
        "factors": {"scope": 2, "domain": 2, "patterns": 3, "keywords": 0},
        "matched": {"patterns": ["crud"], "keywords": []},
    }
    test_mcps = {
        "selected": ["context7", "magic"],
        "reasoning": {
            "context7": "Keywords: angular, component",
            "magic": "Keywords: component, ui",
        },
    }

    result = generate_engineered_prompt(
        original=test_original,
        english=test_english,
        command="angular",
        complexity=test_complexity,
        mcps=test_mcps,
        was_translated=True,
    )

    print(result["full"])
