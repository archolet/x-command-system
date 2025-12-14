#!/usr/bin/env python3
"""
/x: Enterprise Command System - Question Generator Module.

Generates contextual clarifying questions based on vagueness detection results.
Part of Phase 0 (Clarification) in the /x: pipeline.
"""

from dataclasses import dataclass, field
from typing import Any

from x_vagueness_detector import VaguenessResult, load_question_config


@dataclass
class QuestionSet:
    """Set of questions to ask the user."""

    questions: list[str] = field(default_factory=list)
    header: str = ""
    footer: str = ""
    bypass_instruction: str = ""

    def format_output(self) -> str:
        """
        Format questions for display to user.

        Returns:
            Formatted string with header, numbered questions, and footer
        """
        if not self.questions:
            return ""

        lines = [self.header, ""]

        for i, question in enumerate(self.questions, 1):
            lines.append(f"{i}. {question}")

        lines.append("")
        lines.append(self.footer)

        return "\n".join(lines)

    def to_dict(self) -> dict[str, Any]:
        """
        Convert QuestionSet to dictionary for serialization.

        Returns:
            Dictionary representation
        """
        return {
            "questions": self.questions,
            "header": self.header,
            "footer": self.footer,
            "bypass_instruction": self.bypass_instruction,
            "count": len(self.questions),
        }


def generate_questions(
    vagueness_result: VaguenessResult,
    command: str | None = None,
    config: dict[str, Any] | None = None,
) -> QuestionSet:
    """
    Generate contextual questions based on vagueness detection.

    Args:
        vagueness_result: Result from detect_vagueness()
        command: The /x: command (e.g., "dotnet", "angular")
        config: Optional configuration dict

    Returns:
        QuestionSet with formatted questions
    """
    if config is None:
        config = load_question_config()

    output_config = config.get("output_format", {})
    result = QuestionSet(
        header=output_config.get("header", "## 🤔 Birkaç soru:"),
        footer=output_config.get("footer", "Bypass için: --force"),
        bypass_instruction="--force flag'i ekle veya prompt'u * ile başlat",
    )

    max_questions = output_config.get("max_questions", 6)
    questions: list[str] = []

    # Priority 1: Domain-specific questions (ERP modules)
    if vagueness_result.detected_domain:
        domain_questions = get_domain_questions(
            vagueness_result.detected_domain, config
        )
        questions.extend(domain_questions)

    # Priority 2: Technology layer questions
    if vagueness_result.detected_tech_layer:
        tech_questions = get_tech_layer_questions(
            vagueness_result.detected_tech_layer, config
        )
        # Avoid duplicates
        for q in tech_questions:
            if q not in questions:
                questions.append(q)

    # Priority 3: Command-specific questions
    if command:
        command_questions = get_command_questions(command, config)
        for q in command_questions:
            if q not in questions:
                questions.append(q)

    # Priority 4: Common questions if we have room
    if len(questions) < max_questions:
        common_questions = get_common_questions(config)
        for q in common_questions:
            if len(questions) >= max_questions:
                break
            if q not in questions:
                questions.append(q)

    # Limit to max questions
    result.questions = questions[:max_questions]

    return result


def get_domain_questions(domain: str, config: dict[str, Any]) -> list[str]:
    """
    Get questions for a specific ERP domain.

    Args:
        domain: Domain name (e.g., "fatura", "uye", "stok")
        config: Configuration dictionary

    Returns:
        List of domain-specific questions
    """
    categories = config.get("question_categories", {})
    erp_modules = categories.get("erp_modules", {})

    domain_config = erp_modules.get(domain, {})
    if not isinstance(domain_config, dict):
        return []

    return domain_config.get("questions", [])


def get_tech_layer_questions(layer: str, config: dict[str, Any]) -> list[str]:
    """
    Get questions for a specific technology layer.

    Args:
        layer: Technology layer name (e.g., "frontend", "backend", "database")
        config: Configuration dictionary

    Returns:
        List of technology layer questions
    """
    categories = config.get("question_categories", {})
    technology = categories.get("technology", {})

    layer_config = technology.get(layer, {})
    if not isinstance(layer_config, dict):
        return []

    return layer_config.get("questions", [])


def get_command_questions(command: str, config: dict[str, Any]) -> list[str]:
    """
    Get questions specific to a /x: command.

    Args:
        command: The /x: command name (e.g., "dotnet", "angular")
        config: Configuration dictionary

    Returns:
        List of command-specific questions
    """
    command_questions_config = config.get("command_questions", {})

    # Try exact match first
    if command in command_questions_config:
        questions = command_questions_config[command]
        if isinstance(questions, list):
            return questions

    # Fallback to default questions for common commands
    default_command_questions = {
        "dotnet": [
            "Hangi proje/solution?",
            "Dependency injection gerekli mi?",
        ],
        "angular": [
            "Hangi module'e eklenecek?",
            "Routing gerekli mi?",
        ],
        "test": [
            "Test türü? (Unit/Integration/E2E)",
            "Hangi framework?",
        ],
        "design": [
            "Scope? (Component/Feature/System)",
            "Mevcut pattern'ler korunsun mu?",
        ],
        "analyze": [
            "Analiz odağı? (Performance/Security/Quality)",
        ],
        "research": [
            "Araştırma derinliği? (Quick/Standard/Deep)",
        ],
    }

    return default_command_questions.get(command, [])


def get_common_questions(config: dict[str, Any]) -> list[str]:
    """
    Get common questions applicable to most prompts.

    Args:
        config: Configuration dictionary

    Returns:
        List of common questions sorted by weight
    """
    categories = config.get("question_categories", {})
    common = categories.get("common", {})

    # Extract questions with weights for sorting
    weighted_questions: list[tuple[float, str]] = []

    for key, common_config in common.items():
        if not isinstance(common_config, dict):
            continue
        question = common_config.get("question")
        weight = common_config.get("weight", 0.5)
        if question:
            weighted_questions.append((weight, question))

    # Sort by weight descending
    weighted_questions.sort(key=lambda x: x[0], reverse=True)

    return [q for _, q in weighted_questions]


def format_clarification_output(
    vagueness_result: VaguenessResult,
    question_set: QuestionSet,
    command: str | None = None,
) -> str:
    """
    Format the complete clarification output for Phase 0.

    Args:
        vagueness_result: Vagueness detection result
        question_set: Generated questions
        command: Optional command name

    Returns:
        Formatted output string for display
    """
    lines = []

    # Header
    lines.append(question_set.header)
    lines.append("")

    # Context info
    if command:
        lines.append(f"**Komut**: /x:{command}")

    if vagueness_result.detected_domain:
        lines.append(f"**Tespit edilen domain**: {vagueness_result.detected_domain}")

    if vagueness_result.detected_tech_layer:
        lines.append(
            f"**Tespit edilen katman**: {vagueness_result.detected_tech_layer}"
        )

    if vagueness_result.reasons:
        lines.append(
            f"**Belirsizlik nedenleri**: {', '.join(vagueness_result.reasons)}"
        )

    lines.append("")

    # Questions
    if question_set.questions:
        lines.append("**Sorular:**")
        for i, question in enumerate(question_set.questions, 1):
            lines.append(f"{i}. {question}")
    else:
        lines.append("_Soru üretilemedi. Lütfen daha detaylı bir prompt yazın._")

    lines.append("")

    # Footer
    lines.append("---")
    lines.append(question_set.footer)

    return "\n".join(lines)
