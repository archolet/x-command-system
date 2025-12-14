#!/usr/bin/env python3
"""
/x: Enterprise Command System - Skill Loader Module
Loads and manages SKILL.md files for Claude auto-selection.

Skills are loaded from:
1. ~/.claude/skills/x/ (project-specific skills)
2. Additional paths can be configured

SKILL.md Format:
---
name: skill-name
description: |
  What the skill does and WHEN to use it.
  This is critical for Claude's auto-selection.
allowed-tools:
  - Read
  - Grep
  - Glob
---
# Skill Content
"""

import re
from pathlib import Path
from typing import Any, Dict, List, Optional

import yaml


# Default skill directory
DEFAULT_SKILL_DIR = Path.home() / ".claude" / "skills" / "x"


def get_skill_directories() -> List[Path]:
    """Get list of directories to search for skills."""
    directories = [
        DEFAULT_SKILL_DIR,
        Path(__file__).parent.parent / "skills",  # Development skills
    ]
    return [d for d in directories if d.exists()]


def parse_skill_frontmatter(content: str) -> Optional[Dict[str, Any]]:
    """
    Parse YAML frontmatter from SKILL.md content.

    Args:
        content: Full file content

    Returns:
        Parsed frontmatter dict or None if invalid
    """
    # Match YAML frontmatter between --- delimiters
    pattern = r"^---\s*\n(.*?)\n---"
    match = re.match(pattern, content, re.DOTALL)

    if not match:
        return None

    try:
        frontmatter = yaml.safe_load(match.group(1))
        return frontmatter if isinstance(frontmatter, dict) else None
    except yaml.YAMLError:
        return None


def validate_skill(skill: Dict[str, Any]) -> tuple[bool, str]:
    """
    Validate skill definition.

    Args:
        skill: Parsed skill dictionary

    Returns:
        Tuple of (is_valid, error_message)
    """
    # Required fields
    if "name" not in skill:
        return False, "Missing required field: name"

    if "description" not in skill:
        return False, "Missing required field: description"

    # Name validation
    name = skill.get("name", "")
    if not re.match(r"^[a-z0-9-]+$", name):
        return (
            False,
            f"Invalid name format: {name} (must be lowercase, numbers, hyphens)",
        )

    if len(name) > 64:
        return False, f"Name too long: {len(name)} chars (max 64)"

    # Description validation
    description = skill.get("description", "")
    if len(description) > 1024:
        return False, f"Description too long: {len(description)} chars (max 1024)"

    return True, ""


def load_skill_file(skill_path: Path) -> Optional[Dict[str, Any]]:
    """
    Load a single SKILL.md file.

    Args:
        skill_path: Path to SKILL.md file

    Returns:
        Skill definition dict or None if invalid
    """
    try:
        content = skill_path.read_text(encoding="utf-8")
        frontmatter = parse_skill_frontmatter(content)

        if not frontmatter:
            return None

        is_valid, error = validate_skill(frontmatter)
        if not is_valid:
            print(f"Warning: Invalid skill at {skill_path}: {error}")
            return None

        # Add metadata
        frontmatter["_path"] = str(skill_path)
        frontmatter["_directory"] = str(skill_path.parent)

        # Normalize key names (YAML uses hyphens, Python prefers underscores)
        if "allowed-tools" in frontmatter:
            frontmatter["allowed_tools"] = frontmatter.pop("allowed-tools")

        # Extract markdown content (after frontmatter)
        content_match = re.sub(r"^---\s*\n.*?\n---\s*\n?", "", content, flags=re.DOTALL)
        frontmatter["_content"] = content_match.strip()

        return frontmatter

    except Exception as e:
        print(f"Warning: Failed to load skill from {skill_path}: {e}")
        return None


def discover_skills(directories: Optional[List[Path]] = None) -> List[Dict[str, Any]]:
    """
    Discover all skills from skill directories.

    Args:
        directories: List of directories to search (uses defaults if None)

    Returns:
        List of skill definitions
    """
    if directories is None:
        directories = get_skill_directories()

    skills = []
    seen_names = set()

    for directory in directories:
        if not directory.exists():
            continue

        # Find all SKILL.md files
        for skill_path in directory.rglob("SKILL.md"):
            skill = load_skill_file(skill_path)
            if skill:
                name = skill.get("name")
                if name not in seen_names:
                    skills.append(skill)
                    seen_names.add(name)

    return skills


def get_skill_by_name(
    name: str, skills: Optional[List[Dict[str, Any]]] = None
) -> Optional[Dict[str, Any]]:
    """
    Get a skill by name.

    Args:
        name: Skill name to find
        skills: Optional pre-loaded skills list

    Returns:
        Skill definition or None
    """
    if skills is None:
        skills = discover_skills()

    for skill in skills:
        if skill.get("name") == name:
            return skill

    return None


def filter_skills_by_tools(
    skills: List[Dict[str, Any]], required_tools: List[str]
) -> List[Dict[str, Any]]:
    """
    Filter skills that have access to specific tools.

    Args:
        skills: List of skill definitions
        required_tools: Tools that must be in allowed_tools

    Returns:
        Filtered list of skills
    """
    filtered = []
    for skill in skills:
        allowed = skill.get("allowed_tools", [])
        # "*" means all tools allowed
        if "*" in allowed or all(tool in allowed for tool in required_tools):
            filtered.append(skill)
    return filtered


def format_skills_for_output(skills: List[Dict[str, Any]]) -> str:
    """
    Format skills list for plan output display.

    Args:
        skills: List of skill definitions

    Returns:
        Formatted string
    """
    if not skills:
        return "No skills available"

    lines = ["**Available Skills**:"]
    for skill in skills:
        name = skill.get("name", "unknown")
        description = skill.get("description", "No description")
        # Truncate description for display
        short_desc = description.split("\n")[0][:80]
        if len(description) > 80:
            short_desc += "..."

        allowed_tools = skill.get("allowed_tools", [])
        tools_str = ", ".join(allowed_tools[:3])
        if len(allowed_tools) > 3:
            tools_str += f" +{len(allowed_tools) - 3} more"

        lines.append(f"  - `{name}`: {short_desc}")
        lines.append(f"    Tools: {tools_str}")

    return "\n".join(lines)


def load_skills() -> Dict[str, Any]:
    """
    Main function to load all skills and return summary.

    Returns:
        Dictionary with skills list and metadata
    """
    directories = get_skill_directories()
    skills = discover_skills(directories)

    return {
        "skills": skills,
        "count": len(skills),
        "directories": [str(d) for d in directories],
        "names": [s.get("name") for s in skills],
    }


def ensure_skill_directory() -> Path:
    """
    Ensure the default skill directory exists.

    Returns:
        Path to skill directory
    """
    DEFAULT_SKILL_DIR.mkdir(parents=True, exist_ok=True)
    return DEFAULT_SKILL_DIR


def create_skill_template(name: str, description: str, allowed_tools: List[str]) -> str:
    """
    Create a SKILL.md template content.

    Args:
        name: Skill name
        description: Skill description
        allowed_tools: List of allowed tools

    Returns:
        SKILL.md content
    """
    tools_yaml = "\n".join(f"  - {tool}" for tool in allowed_tools)

    return f"""---
name: {name}
description: |
  {description}
allowed-tools:
{tools_yaml}
---

# {name.replace("-", " ").title()}

## What It Does
[Describe what this skill does]

## When To Use
[Describe when Claude should use this skill]

## Examples

### Example 1
[Input and expected output]

## Limitations
[What this skill cannot or should not do]
"""


# CLI interface for testing
if __name__ == "__main__":
    import json
    import sys

    if len(sys.argv) > 1 and sys.argv[1] == "--create":
        # Create skill directory and template
        skill_dir = ensure_skill_directory()
        print(f"Skill directory: {skill_dir}")

        if len(sys.argv) > 2:
            skill_name = sys.argv[2]
            skill_path = skill_dir / skill_name / "SKILL.md"
            skill_path.parent.mkdir(parents=True, exist_ok=True)

            template = create_skill_template(
                name=skill_name,
                description="Describe what this skill does",
                allowed_tools=["Read", "Grep", "Glob"],
            )
            skill_path.write_text(template, encoding="utf-8")
            print(f"Created: {skill_path}")
    else:
        # List skills
        result = load_skills()
        print("=" * 50)
        print("Skill Loader")
        print("=" * 50)
        print(json.dumps(result, indent=2, default=str))
        print("\n" + "=" * 50)
        print("Formatted Output")
        print("=" * 50)
        print(format_skills_for_output(result["skills"]))
