#!/usr/bin/env python3
"""
/x: Enterprise Command System - Main Prompt Router
Intercepts UserPromptSubmit and processes /x: commands.

Exit Codes:
- 0: Continue execution (pass to Claude)
- 2: Block and show plan (user approval required)
"""

import json
import os
import re
import sys
from pathlib import Path
from typing import Any, Dict, Optional, Tuple

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent))

# Add lib directory to path for SDK imports
sys.path.insert(0, str(Path(__file__).parent / "lib"))

from x_agent_selector import select_agents
from x_complexity_analyzer import analyze_complexity
from x_mcp_selector import select_mcps
from x_plan_trigger import generate_approval_check, generate_plan_output
from x_prompt_generator import generate_engineered_prompt, load_commands_config
from x_question_generator import (
    QuestionSet,
    format_clarification_output,
    generate_questions,
)
from x_skill_loader import load_skills
from x_translator import detect_language, extract_keywords, translate_to_english
from x_vagueness_detector import VaguenessResult, detect_vagueness, load_question_config

# SDK imports (optional - SDK may not be installed)
try:
    from lib.x_sdk_executor import get_sdk_executor, SDK_AVAILABLE
    from lib.x_sdk_hooks import register_all_hooks
except ImportError:
    SDK_AVAILABLE = False


def parse_command(prompt: str) -> Optional[Dict[str, Any]]:
    """
    Parse /x:command prompt format.

    Supports:
    - /x:command prompt
    - /x:command prompt --flags

    Args:
        prompt: Raw user prompt

    Returns:
        Parsed command dict or None if not a /x: command
    """
    # Check if it's a /x: command
    if not prompt.strip().startswith("/x:"):
        return None

    # Extract command and rest
    match = re.match(r"^/x:(\w+)\s*(.*)?$", prompt.strip(), re.DOTALL)
    if not match:
        return None

    command = match.group(1).lower()
    user_prompt = match.group(2) or ""

    # Extract flags from prompt
    flags = re.findall(r"--[\w-]+", user_prompt)
    clean_prompt = re.sub(r"\s*--[\w-]+", "", user_prompt).strip()

    return {
        "command": command,
        "user_prompt": clean_prompt,
        "flags": flags,
        "original": prompt,
        "raw_prompt": user_prompt,
    }


def resolve_command_alias(command: str, config: dict) -> str:
    """Resolve command alias to actual command name."""
    alias_map = config.get("alias_map", {})
    return alias_map.get(command, command)


def validate_command(command: str, config: dict) -> Tuple[bool, str]:
    """
    Validate that command exists in configuration.

    Returns:
        Tuple of (is_valid, error_message)
    """
    commands = config.get("commands", {})
    alias_map = config.get("alias_map", {})

    resolved = alias_map.get(command, command)
    if resolved in commands:
        return True, ""

    # Build suggestion list
    available = list(commands.keys())
    return False, f"Unknown command '/x:{command}'. Available: {', '.join(available)}"


def process_prompt(
    prompt: str, session_id: str = "", cwd: str = ""
) -> Tuple[int, str, Dict[str, Any]]:
    """
    Process a /x: command prompt through the full pipeline.

    Args:
        prompt: Raw user prompt
        session_id: Current session ID
        cwd: Current working directory

    Returns:
        Tuple of (exit_code, output_message, metadata)
    """
    # Stage 0: Parse command
    parsed = parse_command(prompt)
    if not parsed:
        # Not a /x: command, continue normally
        return 0, "", {"type": "passthrough"}

    # Load configuration
    config = load_commands_config()

    # Resolve alias
    command = resolve_command_alias(parsed["command"], config)

    # Validate command
    is_valid, error_msg = validate_command(command, config)
    if not is_valid:
        return 2, f"Error: {error_msg}", {"type": "error", "error": error_msg}

    # ═══════════════════════════════════════════════════════════════════════════
    # PHASE 0: CLARIFICATION - Vagueness Detection & Question Generation
    # This phase runs BEFORE prompt engineering to ensure clarity
    # ═══════════════════════════════════════════════════════════════════════════

    # Check if --force or similar flags are present (bypass Phase 0)
    force_bypass = any(
        flag in parsed["flags"]
        for flag in ["--force", "-f", "--yq", "--no-questions", "--skip-clarify"]
    )

    if not force_bypass:
        # Load question configuration
        question_config = load_question_config()

        # Detect vagueness in user prompt
        vagueness_result = detect_vagueness(parsed["user_prompt"], question_config)

        # If prompt is vague and no bypass reason, generate questions
        if vagueness_result.is_vague and not vagueness_result.bypass_reason:
            # Generate contextual questions
            questions = generate_questions(
                vagueness_result, command=command, config=question_config
            )

            # Format output for user
            output = format_clarification_output(
                vagueness_result, questions, command=command
            )

            # Build metadata for clarification phase
            metadata = {
                "type": "clarification",
                "command": command,
                "original_command": parsed["command"],
                "original_prompt": parsed["user_prompt"],
                "vagueness_confidence": vagueness_result.confidence,
                "detected_domain": vagueness_result.detected_domain,
                "detected_tech_layer": vagueness_result.detected_tech_layer,
                "reasons": vagueness_result.reasons,
                "question_count": len(questions.questions),
                "questions": questions.questions,
                "session_id": session_id,
                "cwd": cwd,
            }

            # Exit 2 = Block and show questions
            return 2, output, metadata

    # ═══════════════════════════════════════════════════════════════════════════
    # PHASE 1: PROMPT ENGINEERING (Continues if not vague or bypassed)
    # ═══════════════════════════════════════════════════════════════════════════

    # Stage 1: Detect language and translate
    original_prompt = parsed["user_prompt"]
    source_lang = detect_language(original_prompt)
    english_prompt, was_translated = translate_to_english(original_prompt)

    # Stage 2: Analyze complexity
    complexity = analyze_complexity(
        prompt=english_prompt, command=command, cwd=cwd, config=None
    )

    # Stage 3: Select MCPs dynamically
    mcps = select_mcps(
        prompt=english_prompt,
        command=command,
        complexity=complexity,
        cwd=cwd,
        config=None,
    )

    # Stage 3.5: Select Agents dynamically
    agents = select_agents(
        prompt=english_prompt,
        command=command,
        complexity=complexity,
        cwd=cwd,
        config=None,
    )

    # Stage 3.6: Load available Skills
    skills_data = load_skills()

    # Check for explicit MCP flags
    for flag in parsed["flags"]:
        if flag in ["--seq", "--sequential", "--think", "--think-hard", "--ultrathink"]:
            if "sequential" not in mcps["selected"]:
                mcps["selected"].insert(0, "sequential")
                mcps["reasoning"]["sequential"] = f"Explicit {flag} flag"
            # Ultrathink also adds context7
            if flag == "--ultrathink" and "context7" not in mcps["selected"]:
                mcps["selected"].append("context7")
                mcps["reasoning"]["context7"] = "Ultrathink mode requires context7"
        elif flag in ["--c7", "--context7"]:
            if "context7" not in mcps["selected"]:
                mcps["selected"].append("context7")
                mcps["reasoning"]["context7"] = "Explicit --c7 flag"
        elif flag in ["--magic", "--ui"]:
            if "magic" not in mcps["selected"]:
                mcps["selected"].append("magic")
                mcps["reasoning"]["magic"] = "Explicit --magic flag"
        elif flag in ["--play", "--playwright"]:
            if "playwright" not in mcps["selected"]:
                mcps["selected"].append("playwright")
                mcps["reasoning"]["playwright"] = "Explicit --playwright flag"

    # Stage 4: Generate engineered prompt
    engineered = generate_engineered_prompt(
        original=original_prompt,
        english=english_prompt,
        command=command,
        complexity=complexity,
        mcps=mcps,
        was_translated=was_translated,
        config=config,
    )

    # Stage 5: Generate plan output
    plan_output = generate_plan_output(
        engineered=engineered,
        complexity=complexity,
        mcps=mcps,
        agents=agents,
        skills=skills_data,
        command=command,
        original=original_prompt,
        english=english_prompt,
        was_translated=was_translated,
    )

    # Build metadata
    metadata = {
        "type": "plan_mode",
        "command": command,
        "original_command": parsed["command"],
        "original_prompt": original_prompt,
        "english_prompt": english_prompt,
        "was_translated": was_translated,
        "source_language": source_lang,
        "complexity": complexity,
        "mcps": mcps,
        "agents": agents,
        "skills": {
            "count": skills_data.get("count", 0),
            "names": skills_data.get("names", []),
        },
        "flags": parsed["flags"],
        "keywords": extract_keywords(english_prompt),
        "session_id": session_id,
        "cwd": cwd,
    }

    # Exit code 2 = block and show plan
    return 2, plan_output, metadata


def handle_stdin() -> Dict[str, Any]:
    """Read and parse JSON input from stdin."""
    try:
        input_data = sys.stdin.read()
        if not input_data.strip():
            return {}
        return json.loads(input_data)
    except json.JSONDecodeError:
        return {}


def main():
    """
    Main entry point for UserPromptSubmit hook.

    Reads JSON from stdin, processes /x: commands,
    and outputs result to stderr (for user display).
    """
    # Read input from stdin
    input_data = handle_stdin()

    # SDK Hook Registration (if available)
    if SDK_AVAILABLE:
        try:
            executor = get_sdk_executor()
            register_all_hooks(executor)
        except Exception as e:
            print(f"WARNING: SDK hook registration failed: {e}", file=sys.stderr)

    # Extract fields
    prompt = input_data.get("prompt", input_data.get("message", ""))
    session_id = input_data.get("session_id", "")
    cwd = input_data.get("cwd", os.getcwd())

    # Handle empty prompt
    if not prompt:
        sys.exit(0)

    # Process the prompt
    exit_code, output, metadata = process_prompt(
        prompt=prompt, session_id=session_id, cwd=cwd
    )

    # Output to stderr (shown to user)
    if output:
        print(output, file=sys.stderr)

    # Output metadata to stdout (for hook system)
    if metadata.get("type") != "passthrough":
        print(json.dumps(metadata, indent=2, ensure_ascii=False))

    sys.exit(exit_code)


def check_approval(user_input: str) -> Dict[str, Any]:
    """
    Check if user input indicates plan approval.
    Exported for use by other modules.

    Args:
        user_input: User's response to plan

    Returns:
        Dictionary with action and approval status
    """
    return generate_approval_check(user_input)


# CLI interface for testing
if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="/x: Enterprise Command Router")
    parser.add_argument("--test", type=str, help="Test prompt directly")
    parser.add_argument("--cwd", type=str, default=".", help="Working directory")
    parser.add_argument("--check-approval", type=str, help="Check if input is approval")

    args = parser.parse_args()

    if args.check_approval:
        result = check_approval(args.check_approval)
        print(json.dumps(result, indent=2))
    elif args.test:
        exit_code, output, metadata = process_prompt(
            prompt=args.test, session_id="test-session", cwd=args.cwd
        )
        print(f"Exit Code: {exit_code}")
        print(f"\nOutput:\n{output}")
        print(f"\nMetadata:\n{json.dumps(metadata, indent=2, ensure_ascii=False)}")
    else:
        # Normal hook mode - read from stdin
        main()
