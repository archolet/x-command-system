"""
/x: Enterprise Command System - Learning Manager Tests.

Tests for persistent learning, pattern extraction, and cross-session recommendations.
"""

import json
import os
import shutil
import sys
import tempfile
import threading
import time
from datetime import datetime
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

# Add scripts to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))

from lib.x_session_manager import (
    DEFAULT_LEARNINGS_FILE,
    LearningEntry,
    LearningManager,
    MemoryManager,
    get_learning_manager,
    reset_learning_manager,
)


# =============================================================================
# FIXTURES
# =============================================================================


@pytest.fixture
def temp_dir():
    """Create a temporary directory for tests."""
    temp = tempfile.mkdtemp()
    yield Path(temp)
    shutil.rmtree(temp, ignore_errors=True)


@pytest.fixture
def temp_learnings_file(temp_dir):
    """Create a temporary learnings file path."""
    return temp_dir / ".x_learnings.json"


@pytest.fixture(autouse=True)
def cleanup_singletons():
    """Clean up singleton instances after each test."""
    yield
    reset_learning_manager()


@pytest.fixture
def learning_manager(temp_learnings_file):
    """Create a LearningManager with temp file."""
    reset_learning_manager()
    manager = LearningManager(learnings_file=temp_learnings_file)
    yield manager


@pytest.fixture
def populated_learnings_file(temp_learnings_file):
    """Create a learnings file with sample data."""
    temp_learnings_file.parent.mkdir(parents=True, exist_ok=True)
    data = {
        "version": "1.0",
        "created_at": "2025-01-15T00:00:00",
        "last_updated": "2025-01-15T12:00:00",
        "learnings": [
            {
                "id": "learn_abc12345",
                "type": "development_pattern",
                "timestamp": "2025-01-15T10:00:00",
                "domain": "backend",
                "file_type": "service",
                "pattern_name": "repository_pattern",
                "frequency": 5,
                "last_applied": "2025-01-15T12:00:00",
                "recommendation": "Use repository pattern for data access",
                "context": {"command": "dotnet", "success_rate": 0.95},
            },
            {
                "id": "learn_def67890",
                "type": "development_pattern",
                "timestamp": "2025-01-15T11:00:00",
                "domain": "frontend",
                "file_type": "component",
                "pattern_name": "standalone_component",
                "frequency": 3,
                "last_applied": "2025-01-15T11:45:00",
                "recommendation": "Use standalone components with signals",
                "context": {"command": "angular", "success_rate": 1.0},
            },
            {
                "id": "learn_ghi11111",
                "type": "error_pattern",
                "timestamp": "2025-01-15T09:00:00",
                "domain": "testing",
                "file_type": "unknown",
                "pattern_name": "test_coverage_gap",
                "frequency": 1,
                "last_applied": "2025-01-15T09:00:00",
                "recommendation": "Add integration tests for auth module",
                "context": {},
            },
        ],
    }
    with open(temp_learnings_file, "w") as f:
        json.dump(data, f, indent=2)
    return temp_learnings_file


# =============================================================================
# LEARNING ENTRY TESTS
# =============================================================================


class TestLearningEntry:
    """Tests for LearningEntry dataclass."""

    @pytest.mark.unit
    def test_create_learning_entry(self):
        """Test basic LearningEntry creation."""
        entry = LearningEntry(
            id="learn_test123",
            type="development_pattern",
            timestamp="2025-01-15T10:00:00",
            domain="backend",
            file_type="service",
            pattern_name="test_pattern",
            frequency=1,
            last_applied="2025-01-15T10:00:00",
            recommendation="Test recommendation",
        )

        assert entry.id == "learn_test123"
        assert entry.type == "development_pattern"
        assert entry.domain == "backend"
        assert entry.file_type == "service"
        assert entry.pattern_name == "test_pattern"
        assert entry.frequency == 1
        assert entry.recommendation == "Test recommendation"
        assert entry.context == {}

    @pytest.mark.unit
    def test_learning_entry_with_context(self):
        """Test LearningEntry with context."""
        context = {"command": "dotnet", "files": ["Service.cs"]}
        entry = LearningEntry(
            id="learn_ctx",
            type="optimization",
            timestamp="2025-01-15T10:00:00",
            domain="backend",
            file_type="service",
            pattern_name="caching_pattern",
            frequency=2,
            last_applied="2025-01-15T10:00:00",
            recommendation="Use caching",
            context=context,
        )

        assert entry.context == context
        assert entry.context["command"] == "dotnet"

    @pytest.mark.unit
    def test_to_dict(self):
        """Test conversion to dictionary."""
        entry = LearningEntry(
            id="learn_dict",
            type="development_pattern",
            timestamp="2025-01-15T10:00:00",
            domain="frontend",
            file_type="component",
            pattern_name="signal_pattern",
            frequency=3,
            last_applied="2025-01-15T12:00:00",
            recommendation="Use signals",
            context={"framework": "angular"},
        )

        d = entry.to_dict()
        assert d["id"] == "learn_dict"
        assert d["domain"] == "frontend"
        assert d["frequency"] == 3
        assert d["context"]["framework"] == "angular"

    @pytest.mark.unit
    def test_from_dict(self):
        """Test creation from dictionary."""
        data = {
            "id": "learn_fromdict",
            "type": "error_pattern",
            "timestamp": "2025-01-15T10:00:00",
            "domain": "testing",
            "file_type": "unknown",
            "pattern_name": "flaky_test",
            "frequency": 7,
            "last_applied": "2025-01-15T15:00:00",
            "recommendation": "Fix flaky test",
            "context": {"test_file": "auth.spec.ts"},
        }

        entry = LearningEntry.from_dict(data)
        assert entry.id == "learn_fromdict"
        assert entry.type == "error_pattern"
        assert entry.frequency == 7
        assert entry.context["test_file"] == "auth.spec.ts"

    @pytest.mark.unit
    def test_from_dict_defaults(self):
        """Test creation from dictionary with minimal fields."""
        data = {
            "id": "learn_minimal",
            "type": "development_pattern",
            "timestamp": "2025-01-15T10:00:00",
            "domain": "backend",
            "file_type": "service",
            "pattern_name": "minimal_pattern",
            "frequency": 1,
            "last_applied": "2025-01-15T10:00:00",
            "recommendation": "Minimal",
        }

        entry = LearningEntry.from_dict(data)
        assert entry.context == {}


# =============================================================================
# LEARNING MANAGER INITIALIZATION TESTS
# =============================================================================


class TestLearningManagerInit:
    """Tests for LearningManager initialization."""

    @pytest.mark.unit
    def test_singleton_pattern(self, temp_learnings_file):
        """Test that LearningManager is a singleton."""
        reset_learning_manager()
        manager1 = LearningManager(learnings_file=temp_learnings_file)
        manager2 = LearningManager()  # Should return same instance
        assert manager1 is manager2

    @pytest.mark.unit
    def test_creates_learnings_file(self, temp_learnings_file):
        """Test that LearningManager creates file if not exists."""
        reset_learning_manager()
        assert not temp_learnings_file.exists()

        manager = LearningManager(learnings_file=temp_learnings_file)
        manager._ensure_file()
        assert temp_learnings_file.exists()

        with open(temp_learnings_file) as f:
            data = json.load(f)
        assert data["version"] == "1.0"
        assert "learnings" in data
        assert data["learnings"] == []

    @pytest.mark.unit
    def test_loads_existing_file(self, populated_learnings_file):
        """Test loading existing learnings file."""
        reset_learning_manager()
        manager = LearningManager(learnings_file=populated_learnings_file)
        data = manager._load_learnings()
        assert len(data["learnings"]) == 3

    @pytest.mark.unit
    def test_get_learning_manager_convenience(self, temp_learnings_file):
        """Test get_learning_manager convenience function."""
        reset_learning_manager()
        # First create with custom file, then get_learning_manager returns same
        _ = LearningManager(learnings_file=temp_learnings_file)
        manager = get_learning_manager()
        assert isinstance(manager, LearningManager)


# =============================================================================
# RECORD LEARNING TESTS
# =============================================================================


class TestRecordLearning:
    """Tests for recording learnings."""

    @pytest.mark.unit
    def test_record_new_learning(self, learning_manager):
        """Test recording a new learning."""
        learning_id = learning_manager.record_learning(
            domain="backend",
            file_type="service",
            pattern_name="repository_pattern",
            recommendation="Use repository pattern",
        )

        assert learning_id.startswith("learn_")
        assert len(learning_id) == 14  # learn_ + 8 hex chars

    @pytest.mark.unit
    def test_record_learning_increments_frequency(self, learning_manager):
        """Test that recording same pattern increments frequency."""
        # Record first time
        id1 = learning_manager.record_learning(
            domain="backend",
            file_type="service",
            pattern_name="caching_pattern",
            recommendation="Add caching",
        )

        # Record same pattern again
        id2 = learning_manager.record_learning(
            domain="backend",
            file_type="service",
            pattern_name="caching_pattern",
            recommendation="Add caching",
        )

        # Should return same ID (existing learning)
        assert id1 == id2

        # Frequency should be 2
        stats = learning_manager.get_statistics()
        # Find the learning
        data = learning_manager._load_learnings()
        learning = next(
            l for l in data["learnings"] if l["pattern_name"] == "caching_pattern"
        )
        assert learning["frequency"] == 2

    @pytest.mark.unit
    def test_record_learning_with_context(self, learning_manager):
        """Test recording learning with context."""
        context = {"command": "dotnet", "files_affected": ["Service.cs"]}
        learning_id = learning_manager.record_learning(
            domain="backend",
            file_type="service",
            pattern_name="di_pattern",
            recommendation="Use dependency injection",
            context=context,
        )

        learning = learning_manager.get_learning_by_id(learning_id)
        assert learning is not None
        assert learning.context["command"] == "dotnet"

    @pytest.mark.unit
    def test_record_different_types(self, learning_manager):
        """Test recording different learning types."""
        id1 = learning_manager.record_learning(
            domain="backend",
            file_type="service",
            pattern_name="pattern1",
            recommendation="Rec1",
            learning_type="development_pattern",
        )

        id2 = learning_manager.record_learning(
            domain="backend",
            file_type="service",
            pattern_name="pattern2",
            recommendation="Rec2",
            learning_type="error_pattern",
        )

        id3 = learning_manager.record_learning(
            domain="backend",
            file_type="service",
            pattern_name="pattern3",
            recommendation="Rec3",
            learning_type="optimization",
        )

        assert id1 != id2 != id3

        l1 = learning_manager.get_learning_by_id(id1)
        l2 = learning_manager.get_learning_by_id(id2)
        l3 = learning_manager.get_learning_by_id(id3)

        assert l1.type == "development_pattern"
        assert l2.type == "error_pattern"
        assert l3.type == "optimization"


# =============================================================================
# GET RECOMMENDATIONS TESTS
# =============================================================================


class TestGetRecommendations:
    """Tests for getting recommendations."""

    @pytest.mark.unit
    def test_get_all_recommendations(self, populated_learnings_file):
        """Test getting all recommendations."""
        reset_learning_manager()
        manager = LearningManager(learnings_file=populated_learnings_file)
        # min_frequency=1 to get all
        recs = manager.get_recommendations(min_frequency=1)
        assert len(recs) == 3

    @pytest.mark.unit
    def test_filter_by_domain(self, populated_learnings_file):
        """Test filtering recommendations by domain."""
        reset_learning_manager()
        manager = LearningManager(learnings_file=populated_learnings_file)
        recs = manager.get_recommendations(domain="backend", min_frequency=1)
        assert len(recs) == 1
        assert recs[0]["domain"] == "backend"

    @pytest.mark.unit
    def test_filter_by_file_type(self, populated_learnings_file):
        """Test filtering recommendations by file type."""
        reset_learning_manager()
        manager = LearningManager(learnings_file=populated_learnings_file)
        recs = manager.get_recommendations(file_type="component", min_frequency=1)
        assert len(recs) == 1
        assert recs[0]["file_type"] == "component"

    @pytest.mark.unit
    def test_filter_by_min_frequency(self, populated_learnings_file):
        """Test filtering by minimum frequency."""
        reset_learning_manager()
        manager = LearningManager(learnings_file=populated_learnings_file)
        # frequency >= 3 should return 2 (freq 5 and freq 3)
        recs = manager.get_recommendations(min_frequency=3)
        assert len(recs) == 2

        # frequency >= 5 should return 1
        recs = manager.get_recommendations(min_frequency=5)
        assert len(recs) == 1
        assert recs[0]["frequency"] == 5

    @pytest.mark.unit
    def test_sorted_by_frequency(self, populated_learnings_file):
        """Test that recommendations are sorted by frequency."""
        reset_learning_manager()
        manager = LearningManager(learnings_file=populated_learnings_file)
        recs = manager.get_recommendations(min_frequency=1)
        frequencies = [r["frequency"] for r in recs]
        assert frequencies == sorted(frequencies, reverse=True)

    @pytest.mark.unit
    def test_combined_filters(self, populated_learnings_file):
        """Test combining domain and file_type filters."""
        reset_learning_manager()
        manager = LearningManager(learnings_file=populated_learnings_file)
        recs = manager.get_recommendations(
            domain="frontend", file_type="component", min_frequency=1
        )
        assert len(recs) == 1
        assert recs[0]["domain"] == "frontend"
        assert recs[0]["file_type"] == "component"


# =============================================================================
# DOMAIN DETECTION TESTS
# =============================================================================


class TestDomainDetection:
    """Tests for domain detection from file paths."""

    @pytest.mark.unit
    def test_detect_backend_domain(self, learning_manager):
        """Test backend domain detection."""
        assert learning_manager._detect_domain("Services/UserService.cs") == "backend"
        assert (
            learning_manager._detect_domain("Controllers/AuthController.cs")
            == "backend"
        )
        assert learning_manager._detect_domain("Models/User.cs") == "backend"
        assert learning_manager._detect_domain("pages/index.razor") == "backend"

    @pytest.mark.unit
    def test_detect_frontend_domain(self, learning_manager):
        """Test frontend domain detection."""
        assert learning_manager._detect_domain("user.component.ts") == "frontend"
        assert learning_manager._detect_domain("app.component.tsx") == "frontend"
        assert learning_manager._detect_domain("angular.json") == "frontend"

    @pytest.mark.unit
    def test_detect_testing_domain(self, learning_manager):
        """Test testing domain detection."""
        assert learning_manager._detect_domain("tests/auth.test.ts") == "testing"
        assert learning_manager._detect_domain("UserService.spec.cs") == "testing"
        assert learning_manager._detect_domain("e2e/login.spec.ts") == "testing"

    @pytest.mark.unit
    def test_detect_devops_domain(self, learning_manager):
        """Test devops domain detection."""
        assert learning_manager._detect_domain("Dockerfile") == "devops"
        assert learning_manager._detect_domain(".github/workflows/ci.yml") == "devops"
        assert learning_manager._detect_domain("azure-pipelines.yaml") == "devops"
        assert learning_manager._detect_domain("deploy/config.yml") == "devops"

    @pytest.mark.unit
    def test_detect_fullstack_default(self, learning_manager):
        """Test fullstack as default domain."""
        assert learning_manager._detect_domain("README.md") == "fullstack"
        assert learning_manager._detect_domain("config.json") == "fullstack"


# =============================================================================
# FILE TYPE DETECTION TESTS
# =============================================================================


class TestFileTypeDetection:
    """Tests for file type detection from paths."""

    @pytest.mark.unit
    def test_detect_service_type(self, learning_manager):
        """Test service file type detection."""
        assert learning_manager._detect_file_type("UserService.cs") == "service"
        assert learning_manager._detect_file_type("auth.service.ts") == "service"
        assert (
            learning_manager._detect_file_type("services/api.service.ts") == "service"
        )

    @pytest.mark.unit
    def test_detect_entity_type(self, learning_manager):
        """Test entity/model file type detection."""
        assert learning_manager._detect_file_type("User.Entity.cs") == "entity"
        assert learning_manager._detect_file_type("user.model.ts") == "entity"
        assert learning_manager._detect_file_type("Models/Product.cs") == "entity"

    @pytest.mark.unit
    def test_detect_component_type(self, learning_manager):
        """Test component file type detection."""
        assert learning_manager._detect_file_type("user.component.ts") == "component"
        assert learning_manager._detect_file_type("LoginComponent.tsx") == "component"

    @pytest.mark.unit
    def test_detect_template_type(self, learning_manager):
        """Test template file type detection."""
        assert learning_manager._detect_file_type("user.component.html") == "template"
        assert learning_manager._detect_file_type("index.html") == "template"
        assert learning_manager._detect_file_type("email.template.html") == "template"

    @pytest.mark.unit
    def test_detect_style_type(self, learning_manager):
        """Test style file type detection."""
        assert learning_manager._detect_file_type("styles.css") == "style"
        assert learning_manager._detect_file_type("app.component.scss") == "style"
        assert learning_manager._detect_file_type("theme.style.css") == "style"

    @pytest.mark.unit
    def test_detect_unknown_type(self, learning_manager):
        """Test unknown file type detection."""
        assert learning_manager._detect_file_type("README.md") == "unknown"
        assert learning_manager._detect_file_type("config.json") == "unknown"
        assert learning_manager._detect_file_type("package.json") == "unknown"


# =============================================================================
# PATTERN EXTRACTION TESTS
# =============================================================================


class TestExtractPatterns:
    """Tests for extracting patterns from session memories."""

    @pytest.mark.unit
    def test_extract_from_files_key(self, learning_manager):
        """Test pattern extraction from files key."""
        memories = {
            "modified_files": {
                "value": [
                    "Services/UserService.cs",
                    "user.component.ts",
                ],
                "timestamp": "2025-01-15T10:00:00",
            }
        }

        patterns = learning_manager.extract_patterns(memories)
        assert len(patterns) == 2

        # Check backend service pattern
        backend_patterns = [p for p in patterns if p["domain"] == "backend"]
        assert len(backend_patterns) == 1
        assert backend_patterns[0]["file_type"] == "service"

        # Check frontend component pattern
        frontend_patterns = [p for p in patterns if p["domain"] == "frontend"]
        assert len(frontend_patterns) == 1
        assert frontend_patterns[0]["file_type"] == "component"

    @pytest.mark.unit
    def test_extract_from_changes_key(self, learning_manager):
        """Test pattern extraction from changes key."""
        memories = {
            "code_changes": {
                "value": ["Controllers/AuthController.cs"],
                "timestamp": "2025-01-15T10:00:00",
            }
        }

        patterns = learning_manager.extract_patterns(memories)
        assert len(patterns) == 1
        assert patterns[0]["domain"] == "backend"
        assert patterns[0]["file_type"] == "controller"

    @pytest.mark.unit
    def test_extract_empty_memories(self, learning_manager):
        """Test extraction from empty memories."""
        patterns = learning_manager.extract_patterns({})
        assert patterns == []

    @pytest.mark.unit
    def test_extract_skips_unknown_types(self, learning_manager):
        """Test that unknown file types are skipped."""
        memories = {
            "files": {
                "value": ["README.md", "config.json"],
                "timestamp": "2025-01-15T10:00:00",
            }
        }

        patterns = learning_manager.extract_patterns(memories)
        # README.md and config.json are "unknown" type, should be skipped
        assert len(patterns) == 0


# =============================================================================
# AGGREGATE SESSION LEARNINGS TESTS
# =============================================================================


class TestAggregateSessionLearnings:
    """Tests for aggregating session learnings."""

    @pytest.mark.unit
    def test_aggregate_creates_learnings(self, learning_manager, temp_dir):
        """Test that aggregation creates learnings from patterns."""
        # Create a mock MemoryManager
        memory_manager = MagicMock(spec=MemoryManager)
        memory_manager.export_for_serena.return_value = {
            "memories": {
                "modified_files": {
                    "value": [
                        "Services/OrderService.cs",
                        "order.component.ts",
                    ]
                }
            }
        }

        count = learning_manager.aggregate_session_learnings(
            session_id="test-session",
            memory_manager=memory_manager,
        )

        assert count == 2  # 2 patterns extracted

        # Verify learnings were recorded
        stats = learning_manager.get_statistics()
        assert stats["total_learnings"] == 2

    @pytest.mark.unit
    def test_aggregate_with_empty_memories(self, learning_manager):
        """Test aggregation with empty memories."""
        memory_manager = MagicMock(spec=MemoryManager)
        memory_manager.export_for_serena.return_value = {"memories": {}}

        count = learning_manager.aggregate_session_learnings(
            session_id="test-session",
            memory_manager=memory_manager,
        )

        assert count == 0


# =============================================================================
# STATISTICS TESTS
# =============================================================================


class TestGetStatistics:
    """Tests for getting learning statistics."""

    @pytest.mark.unit
    def test_empty_statistics(self, learning_manager):
        """Test statistics with no learnings."""
        stats = learning_manager.get_statistics()
        assert stats["total_learnings"] == 0
        assert stats["total_applications"] == 0
        assert stats["domains"] == {}
        assert stats["file_types"] == {}

    @pytest.mark.unit
    def test_statistics_with_data(self, populated_learnings_file):
        """Test statistics with existing data."""
        reset_learning_manager()
        manager = LearningManager(learnings_file=populated_learnings_file)
        stats = manager.get_statistics()

        assert stats["total_learnings"] == 3
        assert stats["total_applications"] == 9  # 5 + 3 + 1
        assert stats["domains"]["backend"] == 1
        assert stats["domains"]["frontend"] == 1
        assert stats["domains"]["testing"] == 1
        assert stats["version"] == "1.0"


# =============================================================================
# DELETE AND CLEAR TESTS
# =============================================================================


class TestDeleteAndClear:
    """Tests for deleting learnings."""

    @pytest.mark.unit
    def test_delete_learning_by_id(self, populated_learnings_file):
        """Test deleting a specific learning."""
        reset_learning_manager()
        manager = LearningManager(learnings_file=populated_learnings_file)

        # Verify initial count
        stats = manager.get_statistics()
        assert stats["total_learnings"] == 3

        # Delete one learning
        result = manager.delete_learning("learn_abc12345")
        assert result is True

        # Verify count decreased
        stats = manager.get_statistics()
        assert stats["total_learnings"] == 2

    @pytest.mark.unit
    def test_delete_nonexistent_learning(self, learning_manager):
        """Test deleting a learning that doesn't exist."""
        result = learning_manager.delete_learning("learn_nonexistent")
        assert result is False

    @pytest.mark.unit
    def test_clear_all_learnings(self, populated_learnings_file):
        """Test clearing all learnings."""
        reset_learning_manager()
        manager = LearningManager(learnings_file=populated_learnings_file)

        # Verify initial count
        stats = manager.get_statistics()
        assert stats["total_learnings"] == 3

        # Clear all
        manager.clear_all()

        # Verify empty
        stats = manager.get_statistics()
        assert stats["total_learnings"] == 0


# =============================================================================
# SERENA MCP INTEGRATION TESTS
# =============================================================================


class TestSerenaMcpIntegration:
    """Tests for Serena MCP export/import."""

    @pytest.mark.unit
    def test_export_for_serena(self, populated_learnings_file):
        """Test exporting learnings for Serena MCP."""
        reset_learning_manager()
        manager = LearningManager(learnings_file=populated_learnings_file)
        export_data = manager.export_for_serena()

        assert export_data["type"] == "x_learnings"
        assert export_data["version"] == "1.0"
        assert "memories" in export_data
        assert "learnings" in export_data["memories"]
        assert len(export_data["memories"]["learnings"]["value"]) == 3

    @pytest.mark.unit
    def test_import_from_serena(self, learning_manager):
        """Test importing learnings from Serena MCP."""
        serena_data = {
            "type": "x_learnings",
            "version": "1.0",
            "memories": {
                "learnings": {
                    "value": [
                        {
                            "domain": "backend",
                            "file_type": "service",
                            "pattern_name": "imported_pattern",
                            "recommendation": "Imported recommendation",
                        }
                    ],
                    "timestamp": "2025-01-15T10:00:00",
                }
            },
        }

        count = learning_manager.import_from_serena(serena_data)
        assert count == 1

        # Verify imported
        stats = learning_manager.get_statistics()
        assert stats["total_learnings"] == 1

    @pytest.mark.unit
    def test_import_invalid_type(self, learning_manager):
        """Test importing with invalid type raises error."""
        serena_data = {
            "type": "wrong_type",
            "memories": {},
        }

        with pytest.raises(ValueError, match="Invalid Serena data type"):
            learning_manager.import_from_serena(serena_data)


# =============================================================================
# THREAD SAFETY TESTS
# =============================================================================


class TestThreadSafety:
    """Tests for thread safety of LearningManager."""

    @pytest.mark.unit
    def test_concurrent_record_learning(self, temp_learnings_file):
        """Test concurrent learning recording."""
        reset_learning_manager()
        # Create the singleton with our temp file first
        manager = LearningManager(learnings_file=temp_learnings_file)
        errors = []
        results = []

        def record_learning(i):
            try:
                # Get the singleton (same instance created above)
                mgr = LearningManager()
                learning_id = mgr.record_learning(
                    domain="backend",
                    file_type="service",
                    pattern_name=f"pattern_{i}",
                    recommendation=f"Recommendation {i}",
                )
                results.append(learning_id)
            except Exception as e:
                errors.append(str(e))

        # Start multiple threads
        threads = [
            threading.Thread(target=record_learning, args=(i,)) for i in range(5)
        ]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        # Verify no errors
        assert len(errors) == 0
        assert len(results) == 5

    @pytest.mark.unit
    def test_concurrent_read_write(self, temp_learnings_file):
        """Test concurrent reading and writing."""
        reset_learning_manager()
        # Create the singleton with our temp file first
        manager = LearningManager(learnings_file=temp_learnings_file)
        errors = []

        def writer():
            try:
                # Get the singleton
                mgr = LearningManager()
                for i in range(3):
                    mgr.record_learning(
                        domain="backend",
                        file_type="service",
                        pattern_name=f"write_pattern_{i}",
                        recommendation=f"Write {i}",
                    )
            except Exception as e:
                errors.append(f"Writer: {e}")

        def reader():
            try:
                # Get the singleton
                mgr = LearningManager()
                for _ in range(3):
                    mgr.get_recommendations(min_frequency=1)
                    mgr.get_statistics()
            except Exception as e:
                errors.append(f"Reader: {e}")

        # Start reader and writer threads
        threads = [
            threading.Thread(target=writer),
            threading.Thread(target=reader),
            threading.Thread(target=writer),
            threading.Thread(target=reader),
        ]

        for t in threads:
            t.start()
        for t in threads:
            t.join()

        assert len(errors) == 0


# =============================================================================
# EDGE CASES
# =============================================================================


class TestEdgeCases:
    """Tests for edge cases."""

    @pytest.mark.unit
    def test_get_learning_by_id_not_found(self, learning_manager):
        """Test getting non-existent learning by ID."""
        result = learning_manager.get_learning_by_id("nonexistent")
        assert result is None

    @pytest.mark.unit
    def test_empty_pattern_name(self, learning_manager):
        """Test recording with empty pattern name."""
        learning_id = learning_manager.record_learning(
            domain="backend",
            file_type="service",
            pattern_name="",
            recommendation="Empty pattern",
        )
        # Should still work
        assert learning_id.startswith("learn_")

    @pytest.mark.unit
    def test_special_characters_in_recommendation(self, learning_manager):
        """Test recommendation with special characters."""
        recommendation = 'Use "quotes" & special <chars> in code'
        learning_id = learning_manager.record_learning(
            domain="backend",
            file_type="service",
            pattern_name="special_chars",
            recommendation=recommendation,
        )

        learning = learning_manager.get_learning_by_id(learning_id)
        assert learning.recommendation == recommendation

    @pytest.mark.unit
    def test_unicode_in_fields(self, learning_manager):
        """Test unicode characters in fields."""
        recommendation = "Türkçe karakterler: şğüöıç"
        learning_id = learning_manager.record_learning(
            domain="backend",
            file_type="service",
            pattern_name="unicode_test",
            recommendation=recommendation,
        )

        learning = learning_manager.get_learning_by_id(learning_id)
        assert learning.recommendation == recommendation

    @pytest.mark.unit
    def test_large_context(self, learning_manager):
        """Test learning with large context."""
        large_context = {
            "files_affected": [f"file_{i}.cs" for i in range(100)],
            "metadata": {"key": "value" * 100},
        }

        learning_id = learning_manager.record_learning(
            domain="backend",
            file_type="service",
            pattern_name="large_context",
            recommendation="Large context test",
            context=large_context,
        )

        learning = learning_manager.get_learning_by_id(learning_id)
        assert len(learning.context["files_affected"]) == 100
