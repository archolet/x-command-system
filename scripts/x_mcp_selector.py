#!/usr/bin/env python3
"""
/x: Enterprise Command System - MCP Selector Module
Dynamic MCP server selection based on prompt analysis.
"""

import glob as glob_module
from pathlib import Path
from typing import Any, Dict, List, Optional

import yaml


def load_mcp_config() -> dict:
    """Load MCP selection configuration from YAML file."""
    locations = [
        Path(__file__).parent.parent / "config" / "mcp_selection.yaml",  # Development
        Path.home() / ".claude" / "config" / "x" / "mcp_selection.yaml",  # Production
    ]

    for config_path in locations:
        if config_path.exists():
            with open(config_path, "r", encoding="utf-8") as f:
                return yaml.safe_load(f)

    return get_default_config()


def get_default_config() -> dict:
    """Return default MCP selection configuration."""
    return {
        "mcp_servers": {
            "sequential": {
                "triggers": {
                    "keywords": [
                        "analyze",
                        "debug",
                        "investigate",
                        "architecture",
                        "design",
                    ],
                    "flags": ["--think", "--think-hard", "--ultrathink", "--seq"],
                    "complexity_threshold": 4,
                },
                "weight": 0.9,
            },
            "context7": {
                "triggers": {
                    "keywords": [
                        "documentation",
                        "library",
                        "framework",
                        "pattern",
                        "API",
                    ],
                    "flags": ["--c7", "--context7", "--docs"],
                    "file_patterns": ["angular.json", "package.json", "*.csproj"],
                },
                "weight": 0.85,
            },
            "magic": {
                "triggers": {
                    "keywords": ["component", "ui", "design", "frontend", "animation"],
                    "flags": ["--magic", "--ui"],
                    "file_patterns": ["*.component.ts", "*.tsx"],
                },
                "weight": 0.8,
            },
            "playwright": {
                "triggers": {
                    "keywords": ["test", "e2e", "browser", "screenshot", "automation"],
                    "flags": ["--play", "--playwright", "--e2e"],
                },
                "weight": 0.9,
            },
        },
        "selection": {
            "activation_threshold": 0.3,
            "max_active": 3,
            "weights": {
                "keyword_match": 0.3,
                "flag_explicit": 1.0,
                "complexity_threshold": 0.2,
                "file_pattern": 0.4,
            },
        },
    }


def check_file_patterns(patterns: List[str], cwd: str) -> bool:
    """Check if any file patterns match in the current directory."""
    if not cwd or not Path(cwd).exists():
        return False

    for pattern in patterns:
        # Try both recursive and non-recursive search
        matches = glob_module.glob(f"{cwd}/**/{pattern}", recursive=True)
        if matches:
            return True
        matches = glob_module.glob(f"{cwd}/{pattern}")
        if matches:
            return True

    return False


def extract_flags(prompt: str) -> List[str]:
    """Extract flags from prompt string."""
    import re

    # Match --flag patterns
    flags = re.findall(r"--[\w-]+", prompt)
    return flags


def calculate_mcp_score(
    mcp_name: str,
    mcp_config: dict,
    prompt: str,
    complexity: Dict[str, Any],
    cwd: str,
    selection_weights: dict,
) -> float:
    """Calculate relevance score for an MCP server."""
    triggers = mcp_config.get("triggers", {})
    score = 0.0
    prompt_lower = prompt.lower()

    # Check keywords
    keywords = triggers.get("keywords", [])
    keyword_matches = sum(1 for kw in keywords if kw in prompt_lower)
    score += keyword_matches * selection_weights.get("keyword_match", 0.3)

    # Check explicit flags (highest priority)
    flags = triggers.get("flags", [])
    prompt_flags = extract_flags(prompt)
    flag_matches = sum(1 for f in flags if f in prompt_flags)
    score += flag_matches * selection_weights.get("flag_explicit", 1.0)

    # Check complexity threshold
    threshold = triggers.get("complexity_threshold", 0)
    if threshold > 0 and complexity.get("score", 0) >= threshold:
        score += selection_weights.get("complexity_threshold", 0.2)

    # Check file patterns
    patterns = triggers.get("file_patterns", [])
    if patterns and check_file_patterns(patterns, cwd):
        score += selection_weights.get("file_pattern", 0.4)

    # Apply server weight
    server_weight = mcp_config.get("weight", 1.0)
    score *= server_weight

    return score


def check_combination_triggers(
    prompt: str, combination: dict, selected_mcps: List[str]
) -> bool:
    """Check if a combination pattern should be activated."""
    prompt_lower = prompt.lower()

    # Check for explicit trigger
    trigger = combination.get("trigger", "")
    if trigger and trigger in prompt:
        return True

    # Check for indicators
    indicators = combination.get("indicators", [])
    for indicator in indicators:
        # Handle AND conditions
        if " AND " in indicator:
            parts = indicator.split(" AND ")
            if all(p.lower() in prompt_lower for p in parts):
                return True
        elif indicator.lower() in prompt_lower:
            return True

    return False


def select_mcps(
    prompt: str,
    command: str,
    complexity: Dict[str, Any],
    cwd: str = "",
    config: Optional[dict] = None,
) -> Dict[str, Any]:
    """
    Dynamically select MCP servers based on prompt analysis.

    Args:
        prompt: User's prompt (translated)
        command: The /x: command being used
        complexity: Complexity analysis results
        cwd: Current working directory
        config: Optional MCP configuration

    Returns:
        Dictionary with selected MCPs and reasoning
    """
    if config is None:
        config = load_mcp_config()

    servers = config.get("mcp_servers", {})
    selection = config.get("selection", {})
    combinations = config.get("combinations", {})

    selection_weights = selection.get("weights", {})
    activation_threshold = selection.get("activation_threshold", 0.3)
    max_active = selection.get("max_active", 3)

    # Calculate scores for each MCP
    scores = {}
    reasoning = {}

    for mcp_name, mcp_config in servers.items():
        score = calculate_mcp_score(
            mcp_name=mcp_name,
            mcp_config=mcp_config,
            prompt=prompt,
            complexity=complexity,
            cwd=cwd,
            selection_weights=selection_weights,
        )

        if score >= activation_threshold:
            scores[mcp_name] = score
            reasoning[mcp_name] = build_reasoning(mcp_config, prompt, complexity, cwd)

    # Sort by score and select top MCPs
    sorted_mcps = sorted(scores.items(), key=lambda x: x[1], reverse=True)
    selected = [name for name, _ in sorted_mcps[:max_active]]

    # Check for combination patterns
    for combo_name, combo_config in combinations.items():
        if check_combination_triggers(prompt, combo_config, selected):
            combo_mcps = combo_config.get("mcps", [])
            # Add combination MCPs if not already selected
            for mcp in combo_mcps:
                if mcp not in selected and mcp in servers:
                    selected.append(mcp)
                    reasoning[mcp] = f"Added via '{combo_name}' combination"

    # Ensure at least sequential for complex tasks
    if complexity.get("score", 0) >= 4 and "sequential" not in selected:
        selected.insert(0, "sequential")
        reasoning["sequential"] = "Added due to high complexity score"

    # Cap at max_active
    selected = selected[:max_active]

    return {
        "selected": selected,
        "scores": {k: round(v, 2) for k, v in scores.items()},
        "reasoning": {k: v for k, v in reasoning.items() if k in selected},
        "config": {
            "activation_threshold": activation_threshold,
            "max_active": max_active,
        },
    }


def build_reasoning(
    mcp_config: dict, prompt: str, complexity: Dict[str, Any], cwd: str
) -> str:
    """Build human-readable reasoning for MCP selection."""
    reasons = []
    triggers = mcp_config.get("triggers", {})
    prompt_lower = prompt.lower()

    # Check what triggered the selection
    keywords = triggers.get("keywords", [])
    matched_keywords = [kw for kw in keywords if kw in prompt_lower]
    if matched_keywords:
        reasons.append(f"Keywords: {', '.join(matched_keywords[:3])}")

    flags = triggers.get("flags", [])
    prompt_flags = extract_flags(prompt)
    matched_flags = [f for f in flags if f in prompt_flags]
    if matched_flags:
        reasons.append(f"Flags: {', '.join(matched_flags)}")

    threshold = triggers.get("complexity_threshold", 0)
    if threshold > 0 and complexity.get("score", 0) >= threshold:
        reasons.append(f"Complexity >= {threshold}")

    patterns = triggers.get("file_patterns", [])
    if patterns and check_file_patterns(patterns, cwd):
        reasons.append("File pattern match")

    return "; ".join(reasons) if reasons else "Default selection"


# CLI interface for testing
if __name__ == "__main__":
    import json
    import sys

    test_prompt = "create a login component with authentication --think"
    test_complexity = {"score": 5.5, "level": "medium"}

    if len(sys.argv) > 1:
        test_prompt = " ".join(sys.argv[1:])

    result = select_mcps(
        prompt=test_prompt, command="angular", complexity=test_complexity, cwd="."
    )

    print(json.dumps(result, indent=2))
