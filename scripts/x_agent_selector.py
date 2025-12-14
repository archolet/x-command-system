#!/usr/bin/env python3
"""
/x: Enterprise Command System - Agent Selector Module
Keyword-based dynamic agent selection for specialized task routing.

Agents are selected based on:
1. Prompt keywords matching agent expertise
2. Command-agent affinity (e.g., /x:dotnet -> dotnet-expert)
3. Complexity-based support agent addition
4. Explicit flags for agent override
"""

from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import yaml


def load_agent_config() -> dict:
    """Load agent selection configuration from YAML file."""
    locations = [
        Path(__file__).parent.parent / "config" / "agent_selection.yaml",  # Development
        Path.home() / ".claude" / "config" / "x" / "agent_selection.yaml",  # Production
    ]

    for config_path in locations:
        if config_path.exists():
            with open(config_path, "r", encoding="utf-8") as f:
                return yaml.safe_load(f)

    return get_default_config()


def get_default_config() -> dict:
    """Return default agent selection configuration."""
    return {
        "agents": {
            "dotnet-expert": {
                "description": "Production-ready .NET code with C#, ASP.NET Core, EF Core, Blazor",
                "triggers": {
                    "keywords": [
                        "c#",
                        "csharp",
                        "asp.net",
                        "aspnet",
                        "efcore",
                        "entity framework",
                        "blazor",
                        "dotnet",
                        ".net",
                        "minimal api",
                        "controller",
                        "razor",
                        "nuget",
                        "migration",
                        "dbcontext",
                        "linq",
                        "xunit",
                        "middleware",
                    ],
                    "commands": ["dotnet", "net", "cs", "csharp"],
                    "file_patterns": [
                        "*.cs",
                        "*.csproj",
                        "*.razor",
                        "Program.cs",
                        "appsettings.json",
                    ],
                },
                "weight": 0.9,
                "category": "backend",
            },
            "angular-expert": {
                "description": "Angular/TypeScript frontend with signals, standalone components, modern patterns",
                "triggers": {
                    "keywords": [
                        "angular",
                        "typescript",
                        "component",
                        "service",
                        "directive",
                        "pipe",
                        "rxjs",
                        "signal",
                        "ngrx",
                        "observable",
                        "module",
                        "routing",
                        "template",
                        "standalone",
                        "inject",
                        "lifecycle",
                        "zone",
                    ],
                    "commands": ["angular", "ng", "ts", "typescript"],
                    "file_patterns": [
                        "*.component.ts",
                        "angular.json",
                        "*.module.ts",
                        "*.service.ts",
                    ],
                },
                "weight": 0.9,
                "category": "frontend",
            },
            "frontend-architect": {
                "description": "UI/UX design, Tailwind CSS, responsive layouts, accessibility",
                "triggers": {
                    "keywords": [
                        "ui",
                        "ux",
                        "design",
                        "tailwind",
                        "css",
                        "style",
                        "layout",
                        "responsive",
                        "animation",
                        "accessibility",
                        "a11y",
                        "theme",
                        "color",
                        "font",
                        "grid",
                        "flexbox",
                        "card",
                        "button",
                        "form",
                    ],
                    "commands": ["design", "ui"],
                    "file_patterns": ["*.css", "*.scss", "tailwind.config.*"],
                },
                "weight": 0.85,
                "category": "frontend",
            },
            "backend-architect": {
                "description": "API design, system architecture, database design, microservices",
                "triggers": {
                    "keywords": [
                        "architecture",
                        "api",
                        "microservice",
                        "database",
                        "schema",
                        "endpoint",
                        "rest",
                        "graphql",
                        "grpc",
                        "message queue",
                        "caching",
                        "redis",
                        "sql",
                        "nosql",
                        "scaling",
                        "load balancing",
                    ],
                    "commands": ["design", "arch", "architecture"],
                    "file_patterns": [],
                },
                "weight": 0.85,
                "category": "backend",
            },
            "security-engineer": {
                "description": "Authentication, authorization, JWT, security auditing, OWASP",
                "triggers": {
                    "keywords": [
                        "auth",
                        "authentication",
                        "authorization",
                        "jwt",
                        "token",
                        "security",
                        "owasp",
                        "vulnerability",
                        "encryption",
                        "hash",
                        "password",
                        "identity",
                        "oauth",
                        "oidc",
                        "cors",
                        "csrf",
                        "xss",
                        "sql injection",
                        "permission",
                        "role",
                        "claim",
                    ],
                    "commands": ["security", "auth"],
                    "file_patterns": [],
                },
                "weight": 0.95,  # High priority for security
                "category": "security",
            },
            "test-orchestrator": {
                "description": "Test strategy, unit tests, integration tests, E2E, coverage",
                "triggers": {
                    "keywords": [
                        "test",
                        "testing",
                        "unit test",
                        "integration",
                        "e2e",
                        "coverage",
                        "mock",
                        "stub",
                        "spy",
                        "assertion",
                        "jest",
                        "xunit",
                        "playwright",
                        "cypress",
                        "tdd",
                        "bdd",
                        "spec",
                    ],
                    "commands": ["test", "spec", "t"],
                    "file_patterns": ["*.test.*", "*.spec.*", "**/tests/**"],
                },
                "weight": 0.9,
                "category": "quality",
            },
            "deep-research-agent": {
                "description": "Deep research, investigation, analysis, documentation lookup",
                "triggers": {
                    "keywords": [
                        "research",
                        "investigate",
                        "explore",
                        "discover",
                        "analyze",
                        "document",
                        "learn",
                        "understand",
                        "compare",
                        "evaluate",
                        "study",
                        "review",
                        "audit",
                        "assess",
                    ],
                    "commands": ["research", "investigate", "r"],
                    "file_patterns": [],
                },
                "weight": 0.8,
                "category": "research",
            },
            "fullstack-coordinator": {
                "description": "Full-stack coordination, API contracts, frontend-backend integration",
                "triggers": {
                    "keywords": [
                        "fullstack",
                        "full-stack",
                        "integration",
                        "api contract",
                        "frontend backend",
                        "end-to-end",
                        "sync",
                        "coordinate",
                    ],
                    "commands": [],
                    "file_patterns": [],
                },
                "weight": 0.75,
                "category": "coordination",
            },
        },
        "selection": {
            "max_agents": 3,
            "activation_threshold": 0.4,
            "weights": {
                "keyword_match": 0.25,
                "command_affinity": 0.5,
                "file_pattern": 0.3,
                "complexity_bonus": 0.15,
            },
        },
        "command_agent_map": {
            # Direct command to primary agent mapping
            "dotnet": "dotnet-expert",
            "net": "dotnet-expert",
            "cs": "dotnet-expert",
            "csharp": "dotnet-expert",
            "angular": "angular-expert",
            "ng": "angular-expert",
            "ts": "angular-expert",
            "typescript": "angular-expert",
            "design": "frontend-architect",  # Default to frontend for design
            "ui": "frontend-architect",
            "test": "test-orchestrator",
            "spec": "test-orchestrator",
            "research": "deep-research-agent",
            "investigate": "deep-research-agent",
            "analyze": "backend-architect",  # Analysis goes to architect
            "security": "security-engineer",
            "auth": "security-engineer",
        },
        "support_rules": {
            # When primary is X, consider adding Y as support
            "dotnet-expert": ["backend-architect", "security-engineer"],
            "angular-expert": ["frontend-architect", "test-orchestrator"],
            "frontend-architect": ["angular-expert"],
            "backend-architect": ["security-engineer", "dotnet-expert"],
            "security-engineer": ["backend-architect"],
            "test-orchestrator": ["dotnet-expert", "angular-expert"],
        },
    }


def calculate_agent_score(
    agent_name: str,
    agent_config: dict,
    prompt: str,
    command: str,
    cwd: str,
    selection_weights: dict,
    command_agent_map: dict,
) -> Tuple[float, List[str]]:
    """
    Calculate relevance score for an agent.

    Returns:
        Tuple of (score, list of matching reasons)
    """
    triggers = agent_config.get("triggers", {})
    score = 0.0
    reasons = []
    prompt_lower = prompt.lower()

    # 1. Check command affinity (highest priority)
    if command_agent_map.get(command) == agent_name:
        score += selection_weights.get("command_affinity", 0.5)
        reasons.append(f"Command affinity: /x:{command}")

    # 2. Check keywords
    keywords = triggers.get("keywords", [])
    matched_keywords = [kw for kw in keywords if kw in prompt_lower]
    if matched_keywords:
        keyword_score = len(matched_keywords) * selection_weights.get(
            "keyword_match", 0.25
        )
        score += min(keyword_score, 0.6)  # Cap keyword contribution
        reasons.append(f"Keywords: {', '.join(matched_keywords[:3])}")

    # 3. Check command triggers (agent can handle these commands)
    command_triggers = triggers.get("commands", [])
    if command in command_triggers:
        score += selection_weights.get("command_affinity", 0.5) * 0.5
        reasons.append(f"Command trigger: {command}")

    # 4. Check file patterns (if cwd provided)
    file_patterns = triggers.get("file_patterns", [])
    if file_patterns and cwd:
        matched_patterns = check_file_patterns(file_patterns, cwd)
        if matched_patterns:
            score += selection_weights.get("file_pattern", 0.3)
            reasons.append("File pattern match")

    # Apply agent weight
    agent_weight = agent_config.get("weight", 1.0)
    score *= agent_weight

    return score, reasons


def check_file_patterns(patterns: List[str], cwd: str) -> bool:
    """Check if any file patterns match in the current directory."""
    import glob as glob_module

    if not cwd or not Path(cwd).exists():
        return False

    for pattern in patterns:
        # Try recursive search
        matches = glob_module.glob(f"{cwd}/**/{pattern}", recursive=True)
        if matches:
            return True
        # Try direct match
        matches = glob_module.glob(f"{cwd}/{pattern}")
        if matches:
            return True

    return False


def get_support_agents(
    primary_agent: str,
    prompt: str,
    complexity: Dict[str, Any],
    agents_config: dict,
    support_rules: dict,
    selection_weights: dict,
) -> List[Tuple[str, str]]:
    """
    Determine support agents based on primary agent and context.

    Returns:
        List of (agent_name, reason) tuples
    """
    support_agents = []
    prompt_lower = prompt.lower()
    complexity_score = complexity.get("score", 0)

    # Get potential support agents for primary
    potential_supports = support_rules.get(primary_agent, [])

    for support_agent in potential_supports:
        agent_config = agents_config.get(support_agent, {})
        triggers = agent_config.get("triggers", {})
        keywords = triggers.get("keywords", [])

        # Check if support agent's keywords appear in prompt
        matched_keywords = [kw for kw in keywords if kw in prompt_lower]

        if matched_keywords:
            reason = f"Supporting {primary_agent}: {', '.join(matched_keywords[:2])}"
            support_agents.append((support_agent, reason))

    # Add security-engineer for high complexity if not already present
    if complexity_score >= 6:
        security_present = any(a == "security-engineer" for a, _ in support_agents)
        if not security_present and primary_agent != "security-engineer":
            # Check if security keywords exist
            security_keywords = ["auth", "security", "jwt", "password", "encryption"]
            if any(kw in prompt_lower for kw in security_keywords):
                support_agents.append(
                    ("security-engineer", "High complexity + security keywords")
                )

    return support_agents


def select_agents(
    prompt: str,
    command: str,
    complexity: Dict[str, Any],
    cwd: str = "",
    config: Optional[dict] = None,
) -> Dict[str, Any]:
    """
    Dynamically select agents based on prompt analysis.

    Args:
        prompt: User's prompt (translated to English)
        command: The /x: command being used
        complexity: Complexity analysis results
        cwd: Current working directory
        config: Optional agent configuration

    Returns:
        Dictionary with:
        - primary: Primary agent name
        - support: List of support agent names
        - scores: All agent scores
        - reasoning: Explanation for selections
        - dispatch_mode: "single" or "parallel"
    """
    if config is None:
        config = load_agent_config()

    agents = config.get("agents", {})
    selection = config.get("selection", {})
    command_agent_map = config.get("command_agent_map", {})
    support_rules = config.get("support_rules", {})

    selection_weights = selection.get("weights", {})
    activation_threshold = selection.get("activation_threshold", 0.4)
    max_agents = selection.get("max_agents", 3)

    # Calculate scores for each agent
    scores = {}
    all_reasons = {}

    for agent_name, agent_config in agents.items():
        score, reasons = calculate_agent_score(
            agent_name=agent_name,
            agent_config=agent_config,
            prompt=prompt,
            command=command,
            cwd=cwd,
            selection_weights=selection_weights,
            command_agent_map=command_agent_map,
        )

        if score > 0:
            scores[agent_name] = score
            all_reasons[agent_name] = reasons

    # Sort by score to find primary
    sorted_agents = sorted(scores.items(), key=lambda x: x[1], reverse=True)

    # Determine primary agent
    primary_agent = None
    primary_reason = []

    if sorted_agents and sorted_agents[0][1] >= activation_threshold:
        primary_agent = sorted_agents[0][0]
        primary_reason = all_reasons.get(primary_agent, [])
    else:
        # Fallback: Use command_agent_map
        primary_agent = command_agent_map.get(command, "deep-research-agent")
        primary_reason = [f"Fallback for command: {command}"]

    # Get support agents
    support_list = get_support_agents(
        primary_agent=primary_agent,
        prompt=prompt,
        complexity=complexity,
        agents_config=agents,
        support_rules=support_rules,
        selection_weights=selection_weights,
    )

    # Limit support agents
    support_agents = [agent for agent, _ in support_list[: max_agents - 1]]
    support_reasoning = {
        agent: reason for agent, reason in support_list[: max_agents - 1]
    }

    # Determine dispatch mode
    complexity_score = complexity.get("score", 0)
    dispatch_mode = (
        "parallel" if len(support_agents) > 0 and complexity_score >= 5 else "single"
    )

    return {
        "primary": primary_agent,
        "support": support_agents,
        "all_agents": [primary_agent] + support_agents,
        "scores": {k: round(v, 2) for k, v in scores.items()},
        "reasoning": {
            "primary": {
                "agent": primary_agent,
                "reasons": primary_reason,
            },
            "support": support_reasoning,
        },
        "dispatch_mode": dispatch_mode,
        "config": {
            "max_agents": max_agents,
            "activation_threshold": activation_threshold,
        },
    }


def format_agent_output(selection: Dict[str, Any]) -> str:
    """Format agent selection for plan output display."""
    lines = []

    # Primary agent
    primary = selection.get("primary", "unknown")
    primary_reasons = (
        selection.get("reasoning", {}).get("primary", {}).get("reasons", [])
    )
    lines.append(f"**Primary Agent**: `{primary}`")
    if primary_reasons:
        lines.append(f"  - {'; '.join(primary_reasons)}")

    # Support agents
    support = selection.get("support", [])
    support_reasoning = selection.get("reasoning", {}).get("support", {})
    if support:
        lines.append(f"**Support Agents**: {', '.join(f'`{a}`' for a in support)}")
        for agent in support:
            reason = support_reasoning.get(agent, "")
            if reason:
                lines.append(f"  - {agent}: {reason}")

    # Dispatch mode
    dispatch = selection.get("dispatch_mode", "single")
    lines.append(f"**Dispatch Mode**: {dispatch}")

    return "\n".join(lines)


# CLI interface for testing
if __name__ == "__main__":
    import json
    import sys

    test_prompt = "create a login component with JWT authentication"
    test_command = "angular"
    test_complexity = {"score": 6.0, "level": "high"}

    if len(sys.argv) > 1:
        test_prompt = " ".join(sys.argv[1:])

    result = select_agents(
        prompt=test_prompt,
        command=test_command,
        complexity=test_complexity,
        cwd=".",
    )

    print("=" * 50)
    print("Agent Selection Result")
    print("=" * 50)
    print(json.dumps(result, indent=2))
    print("\n" + "=" * 50)
    print("Formatted Output")
    print("=" * 50)
    print(format_agent_output(result))
