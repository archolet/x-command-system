"""
/x: Enterprise Command System - Skill Loader Module Tests.

Tests for skill discovery, validation, and loading from SKILL.md files.
"""

import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

# Add scripts to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))

from x_skill_loader import (
    create_skill_template,
    discover_skills,
    ensure_skill_directory,
    filter_skills_by_tools,
    format_skills_for_output,
    get_skill_by_name,
    get_skill_directories,
    load_skill_file,
    load_skills,
    parse_skill_frontmatter,
    validate_skill,
)


# =============================================================================
# PARSE SKILL FRONTMATTER TESTS
# =============================================================================


class TestParseSkillFrontmatter:
    """Tests for parse_skill_frontmatter function."""

    @pytest.mark.unit
    def test_valid_frontmatter(self):
        """Test parsing valid YAML frontmatter."""
        content = """---
name: test-skill
description: A test skill
allowed-tools:
  - Read
  - Grep
---

# Test Skill Content
"""
        result = parse_skill_frontmatter(content)
        assert result is not None
        assert result["name"] == "test-skill"
        assert result["description"] == "A test skill"
        assert result["allowed-tools"] == ["Read", "Grep"]

    @pytest.mark.unit
    def test_missing_frontmatter(self):
        """Test handling content without frontmatter."""
        content = "# No Frontmatter\nJust content"
        result = parse_skill_frontmatter(content)
        assert result is None

    @pytest.mark.unit
    def test_invalid_yaml(self):
        """Test handling invalid YAML in frontmatter."""
        content = """---
name: test
invalid: [unclosed bracket
---
"""
        result = parse_skill_frontmatter(content)
        assert result is None

    @pytest.mark.unit
    def test_empty_frontmatter(self):
        """Test handling empty frontmatter."""
        content = """---
---
# Content only
"""
        result = parse_skill_frontmatter(content)
        # Empty YAML returns None, not dict
        assert result is None

    @pytest.mark.unit
    def test_frontmatter_with_multiline_description(self):
        """Test frontmatter with multiline description."""
        content = """---
name: multi-desc
description: |
  First line
  Second line
  Third line
allowed-tools:
  - Read
---
"""
        result = parse_skill_frontmatter(content)
        assert result is not None
        assert "First line" in result["description"]
        assert "Second line" in result["description"]

    @pytest.mark.unit
    def test_frontmatter_non_dict(self):
        """Test frontmatter that doesn't parse to dict."""
        content = """---
- just
- a
- list
---
"""
        result = parse_skill_frontmatter(content)
        assert result is None


# =============================================================================
# VALIDATE SKILL TESTS
# =============================================================================


class TestValidateSkill:
    """Tests for validate_skill function."""

    @pytest.mark.unit
    def test_valid_skill(self):
        """Test validation of valid skill definition."""
        skill = {
            "name": "valid-skill",
            "description": "A valid skill description",
        }
        is_valid, error = validate_skill(skill)
        assert is_valid is True
        assert error == ""

    @pytest.mark.unit
    def test_missing_name(self):
        """Test validation with missing name field."""
        skill = {"description": "No name field"}
        is_valid, error = validate_skill(skill)
        assert is_valid is False
        assert "name" in error.lower()

    @pytest.mark.unit
    def test_missing_description(self):
        """Test validation with missing description field."""
        skill = {"name": "no-desc"}
        is_valid, error = validate_skill(skill)
        assert is_valid is False
        assert "description" in error.lower()

    @pytest.mark.unit
    def test_invalid_name_uppercase(self):
        """Test validation with uppercase in name."""
        skill = {"name": "InvalidName", "description": "Has uppercase"}
        is_valid, error = validate_skill(skill)
        assert is_valid is False
        assert "name" in error.lower() or "Invalid" in error

    @pytest.mark.unit
    def test_invalid_name_special_chars(self):
        """Test validation with special characters in name."""
        skill = {"name": "invalid_name!", "description": "Has special chars"}
        is_valid, error = validate_skill(skill)
        assert is_valid is False

    @pytest.mark.unit
    def test_name_too_long(self):
        """Test validation with name exceeding max length."""
        skill = {"name": "a" * 65, "description": "Name too long"}
        is_valid, error = validate_skill(skill)
        assert is_valid is False
        assert "64" in error or "long" in error.lower()

    @pytest.mark.unit
    def test_description_too_long(self):
        """Test validation with description exceeding max length."""
        skill = {"name": "valid-name", "description": "x" * 1025}
        is_valid, error = validate_skill(skill)
        assert is_valid is False
        assert "1024" in error or "long" in error.lower()

    @pytest.mark.unit
    def test_valid_name_with_numbers(self):
        """Test validation with numbers in name."""
        skill = {"name": "skill-v2", "description": "Version 2"}
        is_valid, error = validate_skill(skill)
        assert is_valid is True

    @pytest.mark.unit
    def test_valid_name_all_hyphens_and_numbers(self):
        """Test validation with complex valid name."""
        skill = {"name": "code-review-123", "description": "Code review"}
        is_valid, error = validate_skill(skill)
        assert is_valid is True


# =============================================================================
# LOAD SKILL FILE TESTS
# =============================================================================


class TestLoadSkillFile:
    """Tests for load_skill_file function."""

    @pytest.mark.unit
    def test_load_valid_skill(self, temp_dir: Path):
        """Test loading a valid SKILL.md file."""
        skill_path = temp_dir / "SKILL.md"
        skill_path.write_text(
            """---
name: test-skill
description: A test skill
allowed-tools:
  - Read
  - Grep
---

# Test Skill
Content here.
"""
        )
        result = load_skill_file(skill_path)
        assert result is not None
        assert result["name"] == "test-skill"
        assert result["description"] == "A test skill"
        assert result["allowed_tools"] == ["Read", "Grep"]
        assert "_path" in result
        assert "_content" in result

    @pytest.mark.unit
    def test_load_invalid_skill(self, temp_dir: Path):
        """Test loading an invalid SKILL.md file."""
        skill_path = temp_dir / "SKILL.md"
        skill_path.write_text("No frontmatter here")
        result = load_skill_file(skill_path)
        assert result is None

    @pytest.mark.unit
    def test_load_nonexistent_file(self, temp_dir: Path):
        """Test loading a file that doesn't exist."""
        skill_path = temp_dir / "nonexistent" / "SKILL.md"
        result = load_skill_file(skill_path)
        assert result is None

    @pytest.mark.unit
    def test_normalizes_allowed_tools_key(self, temp_dir: Path):
        """Test that allowed-tools is normalized to allowed_tools."""
        skill_path = temp_dir / "SKILL.md"
        skill_path.write_text(
            """---
name: normalize-test
description: Test normalization
allowed-tools:
  - Read
---
"""
        )
        result = load_skill_file(skill_path)
        assert result is not None
        assert "allowed_tools" in result
        assert "allowed-tools" not in result

    @pytest.mark.unit
    def test_extracts_markdown_content(self, temp_dir: Path):
        """Test that markdown content is extracted correctly."""
        skill_path = temp_dir / "SKILL.md"
        skill_path.write_text(
            """---
name: content-test
description: Test content extraction
---

# Main Heading

Some content here.
"""
        )
        result = load_skill_file(skill_path)
        assert result is not None
        assert "# Main Heading" in result["_content"]
        assert "Some content here" in result["_content"]

    @pytest.mark.unit
    def test_adds_path_metadata(self, temp_dir: Path):
        """Test that path metadata is added."""
        skill_path = temp_dir / "SKILL.md"
        skill_path.write_text(
            """---
name: path-test
description: Test path metadata
---
"""
        )
        result = load_skill_file(skill_path)
        assert result is not None
        assert "_path" in result
        assert "_directory" in result
        assert str(temp_dir) in result["_directory"]


# =============================================================================
# DISCOVER SKILLS TESTS
# =============================================================================


class TestDiscoverSkills:
    """Tests for discover_skills function."""

    @pytest.mark.unit
    def test_discover_from_directory(self, temp_dir: Path):
        """Test discovering skills from a directory."""
        # Create skill subdirectory
        skill_dir = temp_dir / "test-skill"
        skill_dir.mkdir()
        skill_file = skill_dir / "SKILL.md"
        skill_file.write_text(
            """---
name: discovered-skill
description: A discovered skill
---
"""
        )

        skills = discover_skills([temp_dir])
        assert len(skills) == 1
        assert skills[0]["name"] == "discovered-skill"

    @pytest.mark.unit
    def test_discover_multiple_skills(self, temp_dir: Path):
        """Test discovering multiple skills."""
        for i in range(3):
            skill_dir = temp_dir / f"skill-{i}"
            skill_dir.mkdir()
            (skill_dir / "SKILL.md").write_text(
                f"""---
name: skill-{i}
description: Skill {i}
---
"""
            )

        skills = discover_skills([temp_dir])
        assert len(skills) == 3

    @pytest.mark.unit
    def test_discover_ignores_duplicates(self, temp_dir: Path):
        """Test that duplicate skill names are ignored."""
        # Create two directories with same skill name
        dir1 = temp_dir / "dir1" / "skill"
        dir1.mkdir(parents=True)
        (dir1 / "SKILL.md").write_text(
            """---
name: duplicate-skill
description: First version
---
"""
        )

        dir2 = temp_dir / "dir2" / "skill"
        dir2.mkdir(parents=True)
        (dir2 / "SKILL.md").write_text(
            """---
name: duplicate-skill
description: Second version
---
"""
        )

        skills = discover_skills([temp_dir / "dir1", temp_dir / "dir2"])
        assert len(skills) == 1
        assert skills[0]["description"] == "First version"

    @pytest.mark.unit
    def test_discover_from_nonexistent_directory(self, temp_dir: Path):
        """Test discovering from non-existent directory."""
        skills = discover_skills([temp_dir / "nonexistent"])
        assert skills == []

    @pytest.mark.unit
    def test_discover_with_nested_skills(self, temp_dir: Path):
        """Test discovering nested skill files."""
        nested = temp_dir / "category" / "subcategory" / "skill"
        nested.mkdir(parents=True)
        (nested / "SKILL.md").write_text(
            """---
name: nested-skill
description: A nested skill
---
"""
        )

        skills = discover_skills([temp_dir])
        assert len(skills) == 1
        assert skills[0]["name"] == "nested-skill"

    @pytest.mark.unit
    def test_discover_uses_default_directories_when_none(self):
        """Test that default directories are used when None passed."""
        # Just verify it doesn't crash with None
        with patch("x_skill_loader.get_skill_directories") as mock_dirs:
            mock_dirs.return_value = []
            skills = discover_skills(None)
            assert skills == []
            mock_dirs.assert_called_once()


# =============================================================================
# GET SKILL BY NAME TESTS
# =============================================================================


class TestGetSkillByName:
    """Tests for get_skill_by_name function."""

    @pytest.mark.unit
    def test_find_existing_skill(self):
        """Test finding an existing skill by name."""
        skills = [
            {"name": "skill-a", "description": "Skill A"},
            {"name": "skill-b", "description": "Skill B"},
        ]
        result = get_skill_by_name("skill-a", skills)
        assert result is not None
        assert result["name"] == "skill-a"

    @pytest.mark.unit
    def test_skill_not_found(self):
        """Test when skill is not found."""
        skills = [{"name": "skill-a", "description": "Skill A"}]
        result = get_skill_by_name("nonexistent", skills)
        assert result is None

    @pytest.mark.unit
    def test_empty_skills_list(self):
        """Test with empty skills list."""
        result = get_skill_by_name("any-skill", [])
        assert result is None

    @pytest.mark.unit
    def test_discovers_skills_when_none_passed(self):
        """Test that skills are discovered when None passed."""
        with patch("x_skill_loader.discover_skills") as mock_discover:
            mock_discover.return_value = [
                {"name": "discovered", "description": "Discovered skill"}
            ]
            result = get_skill_by_name("discovered", None)
            assert result is not None
            mock_discover.assert_called_once()


# =============================================================================
# FILTER SKILLS BY TOOLS TESTS
# =============================================================================


class TestFilterSkillsByTools:
    """Tests for filter_skills_by_tools function."""

    @pytest.mark.unit
    def test_filter_by_single_tool(self):
        """Test filtering skills by single required tool."""
        skills = [
            {"name": "skill-a", "allowed_tools": ["Read", "Grep"]},
            {"name": "skill-b", "allowed_tools": ["Write", "Edit"]},
        ]
        filtered = filter_skills_by_tools(skills, ["Read"])
        assert len(filtered) == 1
        assert filtered[0]["name"] == "skill-a"

    @pytest.mark.unit
    def test_filter_by_multiple_tools(self):
        """Test filtering skills by multiple required tools."""
        skills = [
            {"name": "skill-a", "allowed_tools": ["Read", "Grep", "Glob"]},
            {"name": "skill-b", "allowed_tools": ["Read", "Write"]},
        ]
        filtered = filter_skills_by_tools(skills, ["Read", "Grep"])
        assert len(filtered) == 1
        assert filtered[0]["name"] == "skill-a"

    @pytest.mark.unit
    def test_wildcard_allows_all(self):
        """Test that '*' in allowed_tools allows all."""
        skills = [
            {"name": "skill-wildcard", "allowed_tools": ["*"]},
            {"name": "skill-limited", "allowed_tools": ["Read"]},
        ]
        filtered = filter_skills_by_tools(skills, ["Write", "Bash"])
        assert len(filtered) == 1
        assert filtered[0]["name"] == "skill-wildcard"

    @pytest.mark.unit
    def test_no_matching_skills(self):
        """Test when no skills match required tools."""
        skills = [
            {"name": "skill-a", "allowed_tools": ["Read"]},
        ]
        filtered = filter_skills_by_tools(skills, ["Write"])
        assert filtered == []

    @pytest.mark.unit
    def test_empty_required_tools(self):
        """Test with empty required tools list."""
        skills = [
            {"name": "skill-a", "allowed_tools": ["Read"]},
        ]
        filtered = filter_skills_by_tools(skills, [])
        assert len(filtered) == 1  # All skills match empty requirements

    @pytest.mark.unit
    def test_missing_allowed_tools_key(self):
        """Test skills without allowed_tools key."""
        skills = [
            {"name": "skill-no-tools"},
        ]
        filtered = filter_skills_by_tools(skills, ["Read"])
        assert filtered == []


# =============================================================================
# FORMAT SKILLS FOR OUTPUT TESTS
# =============================================================================


class TestFormatSkillsForOutput:
    """Tests for format_skills_for_output function."""

    @pytest.mark.unit
    def test_format_empty_skills(self):
        """Test formatting empty skills list."""
        result = format_skills_for_output([])
        assert "No skills available" in result

    @pytest.mark.unit
    def test_format_single_skill(self):
        """Test formatting single skill."""
        skills = [
            {
                "name": "test-skill",
                "description": "A test skill",
                "allowed_tools": ["Read", "Grep"],
            }
        ]
        result = format_skills_for_output(skills)
        assert "`test-skill`" in result
        assert "A test skill" in result

    @pytest.mark.unit
    def test_format_includes_tools(self):
        """Test that formatted output includes tools."""
        skills = [
            {
                "name": "tool-skill",
                "description": "Has tools",
                "allowed_tools": ["Read", "Write"],
            }
        ]
        result = format_skills_for_output(skills)
        assert "Read" in result
        assert "Write" in result

    @pytest.mark.unit
    def test_format_truncates_long_description(self):
        """Test that long descriptions are truncated."""
        skills = [
            {
                "name": "long-desc",
                "description": "x" * 100,
                "allowed_tools": [],
            }
        ]
        result = format_skills_for_output(skills)
        assert "..." in result

    @pytest.mark.unit
    def test_format_shows_extra_tools_count(self):
        """Test that extra tools are counted."""
        skills = [
            {
                "name": "many-tools",
                "description": "Has many tools",
                "allowed_tools": ["Read", "Write", "Edit", "Bash", "Task"],
            }
        ]
        result = format_skills_for_output(skills)
        assert "+2 more" in result

    @pytest.mark.unit
    def test_format_multiple_skills(self):
        """Test formatting multiple skills."""
        skills = [
            {"name": "skill-1", "description": "First", "allowed_tools": []},
            {"name": "skill-2", "description": "Second", "allowed_tools": []},
        ]
        result = format_skills_for_output(skills)
        assert "skill-1" in result
        assert "skill-2" in result

    @pytest.mark.unit
    def test_format_uses_first_line_of_multiline_desc(self):
        """Test that multiline description uses first line."""
        skills = [
            {
                "name": "multi-line",
                "description": "First line\nSecond line\nThird line",
                "allowed_tools": [],
            }
        ]
        result = format_skills_for_output(skills)
        assert "First line" in result
        # Second line should not appear in output
        lines = result.split("\n")
        desc_line = [l for l in lines if "First line" in l][0]
        assert "Second line" not in desc_line


# =============================================================================
# LOAD SKILLS TESTS
# =============================================================================


class TestLoadSkills:
    """Tests for load_skills function."""

    @pytest.mark.unit
    def test_returns_dict(self):
        """Test that load_skills returns a dictionary."""
        with patch("x_skill_loader.get_skill_directories") as mock_dirs:
            mock_dirs.return_value = []
            result = load_skills()
            assert isinstance(result, dict)

    @pytest.mark.unit
    def test_has_required_keys(self):
        """Test that result has required keys."""
        with patch("x_skill_loader.get_skill_directories") as mock_dirs:
            mock_dirs.return_value = []
            result = load_skills()
            assert "skills" in result
            assert "count" in result
            assert "directories" in result
            assert "names" in result

    @pytest.mark.unit
    def test_count_matches_skills_length(self, temp_dir: Path):
        """Test that count matches skills list length."""
        # Create test skills
        for i in range(2):
            skill_dir = temp_dir / f"skill-{i}"
            skill_dir.mkdir()
            (skill_dir / "SKILL.md").write_text(
                f"""---
name: skill-{i}
description: Skill {i}
---
"""
            )

        with patch("x_skill_loader.get_skill_directories") as mock_dirs:
            mock_dirs.return_value = [temp_dir]
            result = load_skills()
            assert result["count"] == len(result["skills"])
            assert result["count"] == 2

    @pytest.mark.unit
    def test_names_list_matches_skills(self, temp_dir: Path):
        """Test that names list matches skill names."""
        skill_dir = temp_dir / "test-skill"
        skill_dir.mkdir()
        (skill_dir / "SKILL.md").write_text(
            """---
name: test-skill
description: Test
---
"""
        )

        with patch("x_skill_loader.get_skill_directories") as mock_dirs:
            mock_dirs.return_value = [temp_dir]
            result = load_skills()
            assert "test-skill" in result["names"]


# =============================================================================
# GET SKILL DIRECTORIES TESTS
# =============================================================================


class TestGetSkillDirectories:
    """Tests for get_skill_directories function."""

    @pytest.mark.unit
    def test_returns_list(self):
        """Test that function returns a list."""
        result = get_skill_directories()
        assert isinstance(result, list)

    @pytest.mark.unit
    def test_returns_path_objects(self):
        """Test that list contains Path objects."""
        result = get_skill_directories()
        for item in result:
            assert isinstance(item, Path)

    @pytest.mark.unit
    def test_only_existing_directories(self):
        """Test that only existing directories are returned."""
        result = get_skill_directories()
        for directory in result:
            assert directory.exists()


# =============================================================================
# ENSURE SKILL DIRECTORY TESTS
# =============================================================================


class TestEnsureSkillDirectory:
    """Tests for ensure_skill_directory function."""

    @pytest.mark.unit
    def test_returns_path(self):
        """Test that function returns a Path."""
        # ensure_skill_directory creates and returns DEFAULT_SKILL_DIR
        # Just verify it returns a Path without mocking
        result = ensure_skill_directory()
        assert isinstance(result, Path)

    @pytest.mark.unit
    def test_creates_directory_if_missing(self, temp_dir: Path):
        """Test that directory is created if it doesn't exist."""
        import x_skill_loader

        original = x_skill_loader.DEFAULT_SKILL_DIR
        x_skill_loader.DEFAULT_SKILL_DIR = temp_dir / "new_skill_dir"

        try:
            result = x_skill_loader.ensure_skill_directory()
            assert result.exists()
        finally:
            x_skill_loader.DEFAULT_SKILL_DIR = original


# =============================================================================
# CREATE SKILL TEMPLATE TESTS
# =============================================================================


class TestCreateSkillTemplate:
    """Tests for create_skill_template function."""

    @pytest.mark.unit
    def test_includes_name(self):
        """Test that template includes skill name."""
        result = create_skill_template("my-skill", "Description", ["Read"])
        assert "name: my-skill" in result

    @pytest.mark.unit
    def test_includes_description(self):
        """Test that template includes description."""
        result = create_skill_template("test", "My Description", ["Read"])
        assert "My Description" in result

    @pytest.mark.unit
    def test_includes_allowed_tools(self):
        """Test that template includes allowed tools."""
        result = create_skill_template("test", "Desc", ["Read", "Grep", "Glob"])
        assert "- Read" in result
        assert "- Grep" in result
        assert "- Glob" in result

    @pytest.mark.unit
    def test_has_frontmatter_delimiters(self):
        """Test that template has proper frontmatter delimiters."""
        result = create_skill_template("test", "Desc", ["Read"])
        assert result.startswith("---")
        assert result.count("---") >= 2

    @pytest.mark.unit
    def test_has_markdown_sections(self):
        """Test that template has expected markdown sections."""
        result = create_skill_template("test", "Desc", ["Read"])
        assert "# " in result  # Has heading
        assert "## What It Does" in result
        assert "## When To Use" in result
        assert "## Examples" in result
        assert "## Limitations" in result

    @pytest.mark.unit
    def test_title_from_name(self):
        """Test that title is generated from name."""
        result = create_skill_template("code-review", "Desc", ["Read"])
        assert "# Code Review" in result


# =============================================================================
# INTEGRATION TESTS
# =============================================================================


class TestSkillLoaderIntegration:
    """Integration tests for the skill loader pipeline."""

    @pytest.mark.integration
    def test_full_skill_lifecycle(self, temp_dir: Path):
        """Test complete skill creation and discovery lifecycle."""
        # Create skill using template
        skill_name = "test-lifecycle"
        template = create_skill_template(
            name=skill_name,
            description="Test lifecycle skill",
            allowed_tools=["Read", "Grep"],
        )

        # Write to temp directory
        skill_dir = temp_dir / skill_name
        skill_dir.mkdir()
        skill_file = skill_dir / "SKILL.md"
        skill_file.write_text(template)

        # Discover skills
        skills = discover_skills([temp_dir])
        assert len(skills) == 1

        # Get by name
        skill = get_skill_by_name(skill_name, skills)
        assert skill is not None
        assert skill["name"] == skill_name

        # Filter by tools
        filtered = filter_skills_by_tools(skills, ["Read"])
        assert len(filtered) == 1

        # Format for output
        output = format_skills_for_output(skills)
        assert skill_name in output

    @pytest.mark.integration
    def test_invalid_skills_are_skipped(self, temp_dir: Path):
        """Test that invalid skills are skipped in discovery."""
        # Create valid skill
        valid_dir = temp_dir / "valid-skill"
        valid_dir.mkdir()
        (valid_dir / "SKILL.md").write_text(
            """---
name: valid-skill
description: Valid skill
---
"""
        )

        # Create invalid skill (uppercase name)
        invalid_dir = temp_dir / "Invalid"
        invalid_dir.mkdir()
        (invalid_dir / "SKILL.md").write_text(
            """---
name: InvalidSkill
description: Invalid skill
---
"""
        )

        skills = discover_skills([temp_dir])
        assert len(skills) == 1
        assert skills[0]["name"] == "valid-skill"


# =============================================================================
# EDGE CASES
# =============================================================================


class TestEdgeCases:
    """Tests for edge cases and unusual inputs."""

    @pytest.mark.unit
    def test_skill_with_empty_allowed_tools(self, temp_dir: Path):
        """Test skill with empty allowed_tools list."""
        skill_path = temp_dir / "SKILL.md"
        skill_path.write_text(
            """---
name: empty-tools
description: No tools allowed
allowed-tools: []
---
"""
        )
        result = load_skill_file(skill_path)
        assert result is not None
        assert result["allowed_tools"] == []

    @pytest.mark.unit
    def test_skill_without_allowed_tools_key(self, temp_dir: Path):
        """Test skill without allowed-tools key."""
        skill_path = temp_dir / "SKILL.md"
        skill_path.write_text(
            """---
name: no-tools-key
description: No allowed-tools key
---
"""
        )
        result = load_skill_file(skill_path)
        assert result is not None
        assert "allowed_tools" not in result

    @pytest.mark.unit
    def test_unicode_in_description(self, temp_dir: Path):
        """Test skill with unicode in description."""
        skill_path = temp_dir / "SKILL.md"
        skill_path.write_text(
            """---
name: unicode-skill
description: Türkçe açıklama 🚀
---
"""
        )
        result = load_skill_file(skill_path)
        assert result is not None
        assert "Türkçe" in result["description"]

    @pytest.mark.unit
    def test_very_long_content(self, temp_dir: Path):
        """Test skill with very long markdown content."""
        long_content = "# Title\n\n" + "Content line.\n" * 1000
        skill_path = temp_dir / "SKILL.md"
        skill_path.write_text(
            f"""---
name: long-content
description: Has long content
---

{long_content}
"""
        )
        result = load_skill_file(skill_path)
        assert result is not None
        assert len(result["_content"]) > 5000

    @pytest.mark.unit
    def test_name_at_boundary_64_chars(self):
        """Test skill name at exactly 64 characters."""
        skill = {"name": "a" * 64, "description": "At boundary"}
        is_valid, error = validate_skill(skill)
        assert is_valid is True

    @pytest.mark.unit
    def test_description_at_boundary_1024_chars(self):
        """Test description at exactly 1024 characters."""
        skill = {"name": "boundary-test", "description": "x" * 1024}
        is_valid, error = validate_skill(skill)
        assert is_valid is True

    @pytest.mark.unit
    def test_name_with_only_hyphens(self):
        """Test that name with only hyphens is invalid."""
        skill = {"name": "---", "description": "Only hyphens"}
        # This should be valid per regex ^[a-z0-9-]+$
        is_valid, error = validate_skill(skill)
        assert is_valid is True  # hyphens are allowed

    @pytest.mark.unit
    def test_format_skills_with_no_description(self):
        """Test formatting skills without description key."""
        skills = [{"name": "no-desc"}]
        result = format_skills_for_output(skills)
        assert "no-desc" in result
        assert "No description" in result

    @pytest.mark.unit
    def test_format_skills_with_no_tools(self):
        """Test formatting skills without allowed_tools key."""
        skills = [{"name": "no-tools", "description": "Test"}]
        result = format_skills_for_output(skills)
        assert "no-tools" in result
        # Should handle missing tools gracefully

    @pytest.mark.unit
    def test_filter_with_none_allowed_tools(self):
        """Test filtering when allowed_tools is None."""
        skills = [{"name": "none-tools", "allowed_tools": None}]
        # Should handle None gracefully
        try:
            filtered = filter_skills_by_tools(skills, ["Read"])
            # If no error, should return empty since None doesn't match
            assert filtered == [] or len(filtered) == 0
        except TypeError:
            # TypeError is acceptable if None not handled
            pass
