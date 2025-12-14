#!/usr/bin/env python3
"""
/x: Enterprise Command System - Plan Trigger Module
Generates plan mode output that triggers Claude's plan mode behavior.
"""

from datetime import datetime
from typing import Any, Dict, List


def generate_plan_header(command: str, complexity: Dict[str, Any]) -> str:
    """Generate the plan mode header."""
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    score = complexity.get("score", 0)
    level = complexity.get("level", "medium")

    # Determine emoji based on complexity level
    level_emoji = {
        "low": "🟢",
        "medium": "🟡",
        "high": "🟠",
        "critical": "🔴",
    }
    emoji = level_emoji.get(level, "🟡")

    return f"""╔══════════════════════════════════════════════════════════════════╗
║  /x:{command} - Plan Mode Activated
║  {emoji} Complexity: {score}/10 ({level})
║  ⏰ {timestamp}
╚══════════════════════════════════════════════════════════════════╝"""


def format_analysis_summary(complexity: Dict[str, Any], mcps: Dict[str, Any]) -> str:
    """Format a compact analysis summary."""
    selected_mcps = mcps.get("selected", [])
    mcp_list = ", ".join(selected_mcps) if selected_mcps else "none"

    factors = complexity.get("factors", {})

    return f"""
┌─ Analysis Summary ─────────────────────────────────────────────────┐
│ Complexity: {complexity.get('score', 0)}/10 ({complexity.get('level', 'medium')})
│ MCPs: {mcp_list}
│ Token Budget: {complexity.get('token_budget', 8000):,}
│ Factors: scope={factors.get('scope', 0)}, domain={factors.get('domain', 0)}, patterns={factors.get('patterns', 0)}
└────────────────────────────────────────────────────────────────────┘"""


def format_mcp_details(mcps: Dict[str, Any]) -> str:
    """Format detailed MCP selection information."""
    selected = mcps.get("selected", [])
    reasoning = mcps.get("reasoning", {})
    scores = mcps.get("scores", {})

    if not selected:
        return ""

    lines = ["", "📡 **Selected MCPs**:"]
    for mcp in selected:
        score = scores.get(mcp, 0)
        reason = reasoning.get(mcp, "Auto-selected")
        lines.append(f"  • {mcp} (score: {score:.2f}) - {reason}")

    return "\n".join(lines)


def format_agent_details(agents: Dict[str, Any]) -> str:
    """Format agent selection information."""
    primary = agents.get("primary")
    support = agents.get("support", [])
    dispatch_mode = agents.get("dispatch_mode", "single")
    reasoning = agents.get("reasoning", {})

    if not primary:
        return ""

    lines = ["", "🤖 **Agent Assignment**:"]

    # Primary agent
    primary_reason = reasoning.get(primary, "Auto-selected")
    lines.append(f"  ★ Primary: {primary} - {primary_reason}")

    # Support agents
    if support:
        lines.append("  ○ Support:")
        for agent in support:
            agent_reason = reasoning.get(agent, "Support role")
            lines.append(f"    • {agent} - {agent_reason}")

    # Dispatch mode
    mode_emoji = "⚡" if dispatch_mode == "parallel" else "→"
    lines.append(f"  {mode_emoji} Dispatch: {dispatch_mode}")

    return "\n".join(lines)


def format_skills_section(skills: Dict[str, Any]) -> str:
    """Format available skills information."""
    skill_list = skills.get("skills", [])
    count = skills.get("count", 0)

    if count == 0:
        return ""

    lines = ["", "🎯 **Available Skills**:"]

    for skill in skill_list[:5]:  # Show max 5 skills
        name = skill.get("name", "unknown")
        desc_lines = skill.get("description", "").strip().split("\n")
        short_desc = desc_lines[0][:60] if desc_lines else ""
        tools = skill.get("allowed_tools", [])
        tools_str = ", ".join(tools[:3]) + ("..." if len(tools) > 3 else "")

        lines.append(f"  • {name}: {short_desc}")
        lines.append(f"    Tools: [{tools_str}]")

    if count > 5:
        lines.append(f"  ... and {count - 5} more skills")

    return "\n".join(lines)


def format_request_section(original: str, english: str, was_translated: bool) -> str:
    """Format the request section."""
    if was_translated and original.lower() != english.lower():
        return f"""
📝 **Request**:
  Original: {original}
  English:  {english}"""
    else:
        return f"""
📝 **Request**: {english}"""


def generate_claude_instructions(
    command: str, complexity: Dict[str, Any], agents: Dict[str, Any] = None
) -> str:
    """Generate instructions for Claude in plan mode."""
    level = complexity.get("level", "medium")
    agents = agents or {}

    # Adjust analysis depth based on complexity
    analysis_instruction = {
        "low": "Provide a brief plan with key implementation steps.",
        "medium": "Create a detailed implementation plan with clear phases.",
        "high": "Perform deep analysis. Break down into phases with validation gates.",
        "critical": "Maximum analysis depth. Consider all edge cases and risks.",
    }

    # Build dispatch instructions if agents are assigned
    dispatch_section = ""
    if agents.get("primary"):
        dispatch_mode = agents.get("dispatch_mode", "single")
        primary = agents.get("primary")
        support = agents.get("support", [])

        if dispatch_mode == "parallel" and support:
            dispatch_section = f"""
**Dispatch Commands** (Parallel Mode):
  ⚡ "go" / "execute" → Launch {primary} + support agents in parallel
  🎯 "go primary" → Only execute with {primary}
  📦 "go sequential" → Execute agents one by one
"""
        else:
            dispatch_section = f"""
**Agent Execution**:
  🎯 Primary agent: {primary}
"""

    return f"""
─────────────────────────────────────────────────────────────────────
**Claude Instructions** (Plan Mode Active):

1. {analysis_instruction.get(level, analysis_instruction['medium'])}
2. Present the plan to the user in a clear, structured format
3. Wait for user approval before making ANY code changes
4. If clarification needed, ask questions first

**Approval Commands**:
  ✅ "execute", "go", "proceed", "evet" → Start implementation
  ✏️  "modify [changes]" → Adjust the plan
  ❌ "cancel", "abort", "iptal" → Exit plan mode
{dispatch_section}
─────────────────────────────────────────────────────────────────────"""


def generate_plan_output(
    engineered: Dict[str, str],
    complexity: Dict[str, Any],
    mcps: Dict[str, Any],
    agents: Dict[str, Any] = None,
    skills: Dict[str, Any] = None,
    command: str = "",
    original: str = "",
    english: str = "",
    was_translated: bool = False,
) -> str:
    """
    Generate the complete plan mode output.

    This output will be shown to the user and instructs Claude
    to enter plan mode for the request.

    Args:
        engineered: Engineered prompt sections
        complexity: Complexity analysis results
        mcps: MCP selection results
        agents: Agent selection results (primary, support, dispatch_mode)
        skills: Available skills data
        command: The /x: command
        original: Original user prompt
        english: English-translated prompt
        was_translated: Whether translation occurred

    Returns:
        Complete plan mode output string
    """
    agents = agents or {}
    skills = skills or {}

    # Build the output
    header = generate_plan_header(command, complexity)
    summary = format_analysis_summary(complexity, mcps)
    mcp_details = format_mcp_details(mcps)
    agent_details = format_agent_details(agents)
    skills_section = format_skills_section(skills)

    # Use provided values or extract from engineered
    request = format_request_section(
        original or engineered.get("request", ""),
        english or engineered.get("request", ""),
        was_translated,
    )

    instructions = generate_claude_instructions(command, complexity, agents)

    # Combine into system-reminder format
    output = f"""<system-reminder>
{header}
{summary}
{request}
{mcp_details}
{agent_details}
{skills_section}

{engineered.get('guidelines', '')}
{instructions}

**Engineered Prompt Context**:
{engineered.get('full', '')}

</system-reminder>"""

    return output.strip()


def generate_approval_check(user_input: str) -> Dict[str, Any]:
    """
    Check if user input indicates plan approval.

    Args:
        user_input: User's response to plan

    Returns:
        Dictionary with action and any modifications
    """
    input_lower = user_input.lower().strip()

    # Approval keywords (English and Turkish)
    approval_keywords = [
        "execute",
        "go",
        "proceed",
        "yes",
        "evet",
        "tamam",
        "ok",
        "başla",
        "start",
        "devam",
        "continue",
        "onay",
        "approve",
    ]

    # Cancel keywords
    cancel_keywords = [
        "cancel",
        "abort",
        "stop",
        "no",
        "hayır",
        "iptal",
        "vazgeç",
        "dur",
    ]

    # Modification keywords
    modify_keywords = ["modify", "change", "update", "değiştir", "düzelt", "ayarla"]

    # Check for approval
    for keyword in approval_keywords:
        if input_lower == keyword or input_lower.startswith(keyword + " "):
            return {"action": "execute", "approved": True}

    # Check for cancellation
    for keyword in cancel_keywords:
        if input_lower == keyword or input_lower.startswith(keyword + " "):
            return {"action": "cancel", "approved": False}

    # Check for modification
    for keyword in modify_keywords:
        if input_lower.startswith(keyword):
            # Extract modification details
            modification = input_lower.replace(keyword, "").strip()
            return {"action": "modify", "approved": False, "modification": modification}

    # Default: treat as additional context or question
    return {"action": "clarify", "approved": False, "input": user_input}


# CLI interface for testing
if __name__ == "__main__":
    import sys

    test_engineered = {
        "full": "Test engineered prompt content",
        "guidelines": "## Angular Guidelines\n- Use standalone components",
        "request": "create profile card component",
    }
    test_complexity = {
        "score": 5.5,
        "level": "medium",
        "token_budget": 8000,
        "factors": {"scope": 2, "domain": 3, "patterns": 2, "keywords": 0},
    }
    test_mcps = {
        "selected": ["context7", "magic"],
        "scores": {"context7": 0.85, "magic": 0.72},
        "reasoning": {
            "context7": "Keywords: angular, component",
            "magic": "Keywords: component, ui",
        },
    }
    test_agents = {
        "primary": "angular-expert",
        "support": ["frontend-architect"],
        "dispatch_mode": "parallel",
        "reasoning": {
            "angular-expert": "Keywords: angular, component, typescript",
            "frontend-architect": "UI/UX design support",
        },
    }
    test_skills = {
        "count": 4,
        "names": ["code-review", "test-generator", "api-validator", "doc-generator"],
        "skills": [
            {
                "name": "code-review",
                "description": "Kod kalitesi ve best practices kontrolü yapar.",
                "allowed_tools": ["Read", "Grep", "Glob"],
            },
            {
                "name": "test-generator",
                "description": "Test dosyaları oluşturur ve test stratejisi önerir.",
                "allowed_tools": ["Read", "Grep", "Glob", "Write"],
            },
        ],
    }

    output = generate_plan_output(
        engineered=test_engineered,
        complexity=test_complexity,
        mcps=test_mcps,
        agents=test_agents,
        skills=test_skills,
        command="angular",
        original="profil kartı bileşeni oluştur",
        english="create profile card component",
        was_translated=True,
    )

    print(output)

    print("\n--- Testing approval check ---")
    test_inputs = ["execute", "go", "cancel", "modify add validation", "what about X?"]
    for inp in test_inputs:
        result = generate_approval_check(inp)
        print(f"'{inp}' -> {result}")
