#!/usr/bin/env python3
"""
/x: Enterprise Command System - Complexity Analyzer Module
Multi-factor complexity scoring for prompts.
"""

import re
from pathlib import Path
from typing import Dict, Any, Optional, List
import yaml
import glob as glob_module


def load_complexity_config() -> dict:
    """Load complexity configuration from YAML file."""
    locations = [
        Path(__file__).parent.parent / "config" / "complexity.yaml",  # Development
        Path.home() / ".claude" / "config" / "x" / "complexity.yaml",  # Production
    ]

    for config_path in locations:
        if config_path.exists():
            with open(config_path, "r", encoding="utf-8") as f:
                return yaml.safe_load(f)

    # Return default config if not found
    return get_default_config()


def get_default_config() -> dict:
    """Return default complexity configuration."""
    return {
        "factors": {
            "scope": {
                "single_file": 1,
                "single_directory": 2,
                "multiple_directories": 4,
                "full_project": 6,
                "multi_project": 8,
            },
            "domain": {
                "ui_only": 2,
                "backend_only": 3,
                "database": 4,
                "fullstack": 5,
                "infrastructure": 6,
            },
            "patterns": {
                "crud": 2,
                "authentication": 5,
                "authorization": 4,
                "caching": 4,
                "real_time": 5,
                "file_upload": 3,
                "payment": 6,
            },
            "keywords": {
                "simple": -1,
                "basic": -1,
                "complex": 2,
                "advanced": 2,
                "enterprise": 3,
                "refactor": 2,
                "migrate": 3,
            },
        },
        "weights": {"scope": 0.30, "domain": 0.30, "patterns": 0.25, "keywords": 0.15},
        "thresholds": {"low": 3, "medium": 5, "high": 7, "critical": 9},
        "normalization": {
            "min_score": 1,
            "max_score": 10,
            "pattern_cap": 6,
            "keyword_cap": 3,
        },
    }


def analyze_scope(prompt: str, cwd: str, config: dict) -> int:
    """Analyze scope-based complexity."""
    factors = config.get("factors", {}).get("scope", {})
    patterns = factors.get("patterns", {})

    prompt_lower = prompt.lower()

    # Check patterns in order of specificity
    for scope_level in [
        "multi_project",
        "full_project",
        "multiple_directories",
        "single_directory",
        "single_file",
    ]:
        scope_patterns = patterns.get(scope_level, [])
        for pattern in scope_patterns:
            if pattern in prompt_lower:
                return factors.get(scope_level, 2)

    # Analyze actual file structure if cwd provided
    if cwd and Path(cwd).exists():
        # Count directories that would be affected
        # This is a heuristic based on prompt content
        if "project" in prompt_lower or "proje" in prompt_lower:
            return factors.get("full_project", 6)
        elif "folder" in prompt_lower or "klasör" in prompt_lower:
            return factors.get("multiple_directories", 4)

    # Default to single directory
    return factors.get("single_directory", 2)


def analyze_domain(prompt: str, command: str, config: dict) -> int:
    """Analyze domain-based complexity."""
    factors = config.get("factors", {}).get("domain", {})
    command_map = factors.get("command_map", {})

    # Check command mapping first
    if command in command_map:
        domain_type = command_map[command]
        return factors.get(domain_type, 3)

    prompt_lower = prompt.lower()

    # Detect domain from keywords
    domain_keywords = {
        "ui_only": ["ui", "component", "frontend", "style", "css", "html", "template"],
        "backend_only": [
            "api",
            "service",
            "controller",
            "backend",
            "server",
            "endpoint",
        ],
        "database": ["database", "sql", "migration", "entity", "table", "query", "db"],
        "fullstack": ["full-stack", "fullstack", "frontend AND backend", "both"],
        "infrastructure": ["docker", "kubernetes", "ci/cd", "deploy", "infrastructure"],
        "security": ["auth", "security", "jwt", "token", "encryption", "permission"],
    }

    for domain, keywords in domain_keywords.items():
        for keyword in keywords:
            if keyword in prompt_lower:
                return factors.get(domain, 3)

    return 3  # Default middle ground


def analyze_patterns(prompt: str, config: dict) -> int:
    """Analyze pattern-based complexity (additive)."""
    factors = config.get("factors", {}).get("patterns", {})
    normalization = config.get("normalization", {})
    pattern_cap = normalization.get("pattern_cap", 6)

    prompt_lower = prompt.lower()
    score = 0
    matched_patterns = []

    for pattern, value in factors.items():
        # Skip non-numeric values (like nested dicts)
        if not isinstance(value, (int, float)):
            continue

        # Check if pattern exists in prompt
        # Handle underscore patterns (e.g., file_upload -> file upload)
        pattern_variants = [
            pattern,
            pattern.replace("_", " "),
            pattern.replace("_", "-"),
        ]

        for variant in pattern_variants:
            if variant in prompt_lower:
                score += value
                matched_patterns.append(pattern)
                break

    # Cap the pattern score
    return min(score, pattern_cap), matched_patterns


def analyze_keywords(prompt: str, config: dict) -> int:
    """Analyze keyword modifiers (additive/subtractive)."""
    factors = config.get("factors", {}).get("keywords", {})
    normalization = config.get("normalization", {})
    keyword_cap = normalization.get("keyword_cap", 3)

    prompt_lower = prompt.lower()
    modifier = 0
    matched_keywords = []

    for keyword, value in factors.items():
        if not isinstance(value, (int, float)):
            continue

        # Check variants
        keyword_variants = [keyword, keyword.replace("_", " ")]

        for variant in keyword_variants:
            if variant in prompt_lower:
                modifier += value
                matched_keywords.append(keyword)
                break

    # Cap the modifier (both positive and negative)
    return max(-keyword_cap, min(modifier, keyword_cap)), matched_keywords


def determine_level(score: float, config: dict) -> str:
    """Determine complexity level from score."""
    thresholds = config.get("thresholds", {})

    if score < thresholds.get("low", 3):
        return "low"
    elif score < thresholds.get("medium", 5):
        return "medium"
    elif score < thresholds.get("high", 7):
        return "high"
    else:
        return "critical"


def analyze_complexity(
    prompt: str, command: str, cwd: str = "", config: Optional[dict] = None
) -> Dict[str, Any]:
    """
    Analyze prompt complexity and return detailed score breakdown.

    Args:
        prompt: The user's prompt (translated to English)
        command: The /x: command being used
        cwd: Current working directory for file analysis
        config: Optional complexity configuration

    Returns:
        Dictionary with score, level, and factor breakdown
    """
    if config is None:
        config = load_complexity_config()

    weights = config.get("weights", {})
    normalization = config.get("normalization", {})

    # Analyze each factor
    scope_score = analyze_scope(prompt, cwd, config)
    domain_score = analyze_domain(prompt, command, config)
    pattern_score, matched_patterns = analyze_patterns(prompt, config)
    keyword_modifier, matched_keywords = analyze_keywords(prompt, config)

    # Calculate weighted score
    raw_score = (
        scope_score * weights.get("scope", 0.3)
        + domain_score * weights.get("domain", 0.3)
        + pattern_score * weights.get("patterns", 0.25)
        + keyword_modifier * weights.get("keywords", 0.15)
    )

    # Normalize to min-max range
    min_score = normalization.get("min_score", 1)
    max_score = normalization.get("max_score", 10)
    final_score = max(min_score, min(max_score, raw_score))

    # Determine level
    level = determine_level(final_score, config)

    # Get level details
    levels = config.get("levels", {})
    level_config = levels.get(level, {})

    return {
        "score": round(final_score, 1),
        "level": level,
        "description": level_config.get("description", ""),
        "token_budget": level_config.get("token_budget", 8000),
        "mcp_count": level_config.get("mcp_count", 2),
        "factors": {
            "scope": scope_score,
            "domain": domain_score,
            "patterns": pattern_score,
            "keywords": keyword_modifier,
        },
        "matched": {"patterns": matched_patterns, "keywords": matched_keywords},
        "raw_score": round(raw_score, 2),
    }


# CLI interface for testing
if __name__ == "__main__":
    import sys
    import json

    if len(sys.argv) > 1:
        test_prompt = " ".join(sys.argv[1:])
    else:
        test_prompt = "create authentication service with JWT and refresh tokens for enterprise application"

    result = analyze_complexity(prompt=test_prompt, command="dotnet", cwd=".")

    print(json.dumps(result, indent=2))
