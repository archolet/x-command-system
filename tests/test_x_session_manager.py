"""
/x: Enterprise Command System - Session Manager Tests.

Tests for session management, file locking, and memory persistence.
"""

import json
import os
import shutil
import sys
import tempfile
import threading
import time
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

# Add scripts to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))

from lib.x_session_manager import (
    DEFAULT_MEMORY_DIR,
    DEFAULT_SESSION_DIR,
    MemoryManager,
    SessionInfo,
    SessionLock,
    SessionManager,
    get_memory_manager,
    get_session_manager,
    reset_memory_manager,
    reset_session_manager,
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
def temp_session_dir(temp_dir):
    """Create a temporary session directory."""
    session_dir = temp_dir / "sessions"
    session_dir.mkdir(parents=True, exist_ok=True)
    return session_dir


@pytest.fixture
def temp_memory_dir(temp_dir):
    """Create a temporary memory directory."""
    memory_dir = temp_dir / "memory"
    memory_dir.mkdir(parents=True, exist_ok=True)
    return memory_dir


@pytest.fixture(autouse=True)
def cleanup_singletons():
    """Clean up singleton instances after each test."""
    yield
    SessionManager.reset_all()
    MemoryManager.reset_all()


# =============================================================================
# SESSION INFO TESTS
# =============================================================================


class TestSessionInfo:
    """Tests for SessionInfo dataclass."""

    @pytest.mark.unit
    def test_create_session_info(self):
        """Test basic SessionInfo creation."""
        now = time.time()
        info = SessionInfo(
            session_id="test-123",
            created_at=now,
            last_activity=now,
            cwd="/home/test",
            metadata={"key": "value"},
        )

        assert info.session_id == "test-123"
        assert info.created_at == now
        assert info.last_activity == now
        assert info.cwd == "/home/test"
        assert info.metadata == {"key": "value"}

    @pytest.mark.unit
    def test_session_info_defaults(self):
        """Test SessionInfo default values."""
        now = time.time()
        info = SessionInfo(
            session_id="test",
            created_at=now,
            last_activity=now,
        )

        assert info.cwd == ""
        assert info.metadata == {}

    @pytest.mark.unit
    def test_to_dict(self):
        """Test conversion to dictionary."""
        now = time.time()
        info = SessionInfo(
            session_id="test-123",
            created_at=now,
            last_activity=now,
            cwd="/home",
            metadata={"foo": "bar"},
        )

        d = info.to_dict()
        assert d["session_id"] == "test-123"
        assert d["created_at"] == now
        assert d["last_activity"] == now
        assert d["cwd"] == "/home"
        assert d["metadata"] == {"foo": "bar"}

    @pytest.mark.unit
    def test_from_dict(self):
        """Test creation from dictionary."""
        data = {
            "session_id": "test-456",
            "created_at": 1234567890.0,
            "last_activity": 1234567900.0,
            "cwd": "/test",
            "metadata": {"test": True},
        }

        info = SessionInfo.from_dict(data)
        assert info.session_id == "test-456"
        assert info.created_at == 1234567890.0
        assert info.last_activity == 1234567900.0
        assert info.cwd == "/test"
        assert info.metadata == {"test": True}

    @pytest.mark.unit
    def test_from_dict_defaults(self):
        """Test creation from partial dictionary."""
        info = SessionInfo.from_dict({})

        assert info.session_id == ""
        assert isinstance(info.created_at, float)
        assert isinstance(info.last_activity, float)
        assert info.cwd == ""
        assert info.metadata == {}

    @pytest.mark.unit
    def test_age_hours(self):
        """Test age_hours property."""
        # Session created 2 hours ago
        now = time.time()
        info = SessionInfo(
            session_id="test",
            created_at=now - 7200,  # 2 hours ago
            last_activity=now,
        )

        age = info.age_hours
        assert 1.9 < age < 2.1  # Approximately 2 hours

    @pytest.mark.unit
    def test_idle_hours(self):
        """Test idle_hours property."""
        now = time.time()
        info = SessionInfo(
            session_id="test",
            created_at=now - 7200,
            last_activity=now - 3600,  # Last activity 1 hour ago
        )

        idle = info.idle_hours
        assert 0.9 < idle < 1.1  # Approximately 1 hour


# =============================================================================
# SESSION LOCK TESTS
# =============================================================================


class TestSessionLock:
    """Tests for SessionLock class."""

    @pytest.mark.unit
    def test_acquire_release(self, temp_dir):
        """Test basic acquire and release."""
        lock_path = temp_dir / "test.lock"
        lock = SessionLock(lock_path)

        assert lock.acquire(timeout=1.0)
        assert lock.acquired
        assert lock_path.exists()

        lock.release()
        assert not lock.acquired

    @pytest.mark.unit
    def test_context_manager(self, temp_dir):
        """Test using lock as context manager."""
        lock_path = temp_dir / "test.lock"

        with SessionLock(lock_path) as lock:
            assert lock.acquired

        assert not lock.acquired

    @pytest.mark.unit
    def test_creates_parent_directory(self, temp_dir):
        """Test that lock creates parent directory if missing."""
        lock_path = temp_dir / "nested" / "deep" / "test.lock"
        lock = SessionLock(lock_path)

        assert lock.acquire(timeout=1.0)
        assert lock_path.parent.exists()
        lock.release()

    @pytest.mark.unit
    def test_reentrant_acquire(self, temp_dir):
        """Test that acquiring twice returns True."""
        lock_path = temp_dir / "test.lock"
        lock = SessionLock(lock_path)

        assert lock.acquire(timeout=1.0)
        assert lock.acquire(timeout=1.0)  # Second acquire should succeed
        assert lock.acquired

        lock.release()

    @pytest.mark.unit
    def test_concurrent_locks(self, temp_dir):
        """Test concurrent lock acquisition attempts."""
        lock_path = temp_dir / "concurrent.lock"
        results = {"acquired": 0, "failed": 0}

        def try_lock():
            lock = SessionLock(lock_path)
            if lock.acquire(timeout=0.5):
                results["acquired"] += 1
                time.sleep(0.2)  # Hold lock briefly
                lock.release()
            else:
                results["failed"] += 1

        threads = [threading.Thread(target=try_lock) for _ in range(5)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        # At least some should succeed (may have race conditions)
        assert results["acquired"] > 0

    @pytest.mark.unit
    def test_lock_writes_pid(self, temp_dir):
        """Test that lock file contains PID."""
        lock_path = temp_dir / "pid.lock"
        lock = SessionLock(lock_path)
        lock.acquire(timeout=1.0)

        # Read lock file content
        content = lock_path.read_text()
        assert str(os.getpid()) in content

        lock.release()


# =============================================================================
# SESSION MANAGER TESTS
# =============================================================================


class TestSessionManager:
    """Tests for SessionManager class."""

    @pytest.mark.unit
    def test_singleton_pattern(self, temp_session_dir):
        """Test that same session_id returns same instance."""
        manager1 = SessionManager("test-session", temp_session_dir)
        manager2 = SessionManager("test-session", temp_session_dir)

        assert manager1 is manager2

    @pytest.mark.unit
    def test_different_sessions(self, temp_session_dir):
        """Test that different session_ids return different instances."""
        manager1 = SessionManager("session-1", temp_session_dir)
        manager2 = SessionManager("session-2", temp_session_dir)

        assert manager1 is not manager2
        assert manager1.session_id == "session-1"
        assert manager2.session_id == "session-2"

    @pytest.mark.unit
    def test_locked_session_creates_data(self, temp_session_dir):
        """Test that locked_session creates session data file."""
        manager = SessionManager("new-session", temp_session_dir)

        with manager.locked_session() as data:
            data["test_key"] = "test_value"

        assert manager.data_file.exists()

    @pytest.mark.unit
    def test_locked_session_persists_changes(self, temp_session_dir):
        """Test that changes in locked_session are persisted."""
        manager = SessionManager("persist-test", temp_session_dir)

        with manager.locked_session() as data:
            data["custom_field"] = {"nested": "value"}

        # Read back with new instance
        SessionManager.reset_instance("persist-test")
        manager2 = SessionManager("persist-test", temp_session_dir)

        with manager2.locked_session(create_if_missing=False) as data:
            assert data["custom_field"] == {"nested": "value"}

    @pytest.mark.unit
    def test_locked_session_updates_activity(self, temp_session_dir):
        """Test that locked_session updates last_activity."""
        manager = SessionManager("activity-test", temp_session_dir)

        with manager.locked_session() as data:
            initial_activity = data["last_activity"]

        time.sleep(0.1)

        with manager.locked_session() as data:
            assert data["last_activity"] > initial_activity

    @pytest.mark.unit
    def test_get_session_info(self, temp_session_dir):
        """Test get_session_info method."""
        manager = SessionManager("info-test", temp_session_dir)

        # Create session
        with manager.locked_session() as data:
            data["metadata"]["test"] = True

        info = manager.get_session_info()
        assert info.session_id == "info-test"
        assert isinstance(info.created_at, float)
        assert isinstance(info.last_activity, float)

    @pytest.mark.unit
    def test_get_session_info_nonexistent(self, temp_session_dir):
        """Test get_session_info for nonexistent session."""
        manager = SessionManager("nonexistent", temp_session_dir)

        info = manager.get_session_info()
        assert info.session_id == "nonexistent"

    @pytest.mark.unit
    def test_set_get_metadata(self, temp_session_dir):
        """Test metadata set/get methods."""
        manager = SessionManager("metadata-test", temp_session_dir)

        manager.set_metadata("command", "dotnet")
        manager.set_metadata("complexity", 7)

        assert manager.get_metadata("command") == "dotnet"
        assert manager.get_metadata("complexity") == 7
        assert manager.get_metadata("nonexistent") is None
        assert manager.get_metadata("nonexistent", "default") == "default"

    @pytest.mark.unit
    def test_set_get_state(self, temp_session_dir):
        """Test state set/get methods."""
        manager = SessionManager("state-test", temp_session_dir)

        manager.set_state("phase", 3)
        manager.set_state("agents", ["dotnet-expert", "angular-expert"])

        assert manager.get_state("phase") == 3
        assert manager.get_state("agents") == ["dotnet-expert", "angular-expert"]
        assert manager.get_state("missing") is None

    @pytest.mark.unit
    def test_exists(self, temp_session_dir):
        """Test exists method."""
        manager = SessionManager("exists-test", temp_session_dir)

        assert not manager.exists()

        with manager.locked_session() as data:
            pass

        assert manager.exists()

    @pytest.mark.unit
    def test_delete(self, temp_session_dir):
        """Test delete method."""
        manager = SessionManager("delete-test", temp_session_dir)

        with manager.locked_session() as data:
            data["test"] = True

        assert manager.exists()
        assert manager.delete()
        assert not manager.exists()

    @pytest.mark.unit
    def test_delete_nonexistent(self, temp_session_dir):
        """Test delete on nonexistent session."""
        manager = SessionManager("no-delete", temp_session_dir)
        assert not manager.delete()

    @pytest.mark.unit
    def test_update_activity(self, temp_session_dir):
        """Test update_activity method."""
        manager = SessionManager("update-activity", temp_session_dir)

        with manager.locked_session() as data:
            initial = data["last_activity"]

        time.sleep(0.1)
        manager.update_activity()

        with manager.locked_session(create_if_missing=False) as data:
            assert data["last_activity"] > initial

    @pytest.mark.unit
    def test_cleanup_stale_sessions(self, temp_session_dir):
        """Test stale session cleanup."""
        # Create an "old" session
        old_session_dir = temp_session_dir / "old-session"
        old_session_dir.mkdir(parents=True)
        old_data = {
            "session_id": "old-session",
            "created_at": time.time() - 100000,  # Very old
            "last_activity": time.time() - 100000,
        }
        with open(old_session_dir / "session.json", "w") as f:
            json.dump(old_data, f)

        # Create a "new" session
        new_session_dir = temp_session_dir / "new-session"
        new_session_dir.mkdir(parents=True)
        new_data = {
            "session_id": "new-session",
            "created_at": time.time(),
            "last_activity": time.time(),
        }
        with open(new_session_dir / "session.json", "w") as f:
            json.dump(new_data, f)

        # Cleanup with 24 hour threshold
        cleaned = SessionManager.cleanup_stale_sessions(
            temp_session_dir, max_age_hours=24.0
        )

        assert cleaned == 1
        assert not old_session_dir.exists()
        assert new_session_dir.exists()

    @pytest.mark.unit
    def test_list_sessions(self, temp_session_dir):
        """Test listing all sessions."""
        # Create some sessions
        for i in range(3):
            manager = SessionManager(f"list-session-{i}", temp_session_dir)
            with manager.locked_session() as data:
                data["index"] = i

        sessions = SessionManager.list_sessions(temp_session_dir)
        session_ids = [s.session_id for s in sessions]

        assert len(sessions) >= 3
        assert "list-session-0" in session_ids
        assert "list-session-1" in session_ids
        assert "list-session-2" in session_ids

    @pytest.mark.unit
    def test_reset_instance(self, temp_session_dir):
        """Test reset_instance removes singleton."""
        manager1 = SessionManager("reset-test", temp_session_dir)
        SessionManager.reset_instance("reset-test")
        manager2 = SessionManager("reset-test", temp_session_dir)

        assert manager1 is not manager2

    @pytest.mark.unit
    def test_reset_all(self, temp_session_dir):
        """Test reset_all clears all instances."""
        manager1 = SessionManager("reset-all-1", temp_session_dir)
        manager2 = SessionManager("reset-all-2", temp_session_dir)

        SessionManager.reset_all()

        manager3 = SessionManager("reset-all-1", temp_session_dir)
        manager4 = SessionManager("reset-all-2", temp_session_dir)

        assert manager1 is not manager3
        assert manager2 is not manager4


# =============================================================================
# MEMORY MANAGER TESTS
# =============================================================================


class TestMemoryManager:
    """Tests for MemoryManager class."""

    @pytest.mark.unit
    def test_singleton_pattern(self, temp_memory_dir):
        """Test that same session_id returns same instance."""
        memory1 = MemoryManager("test-memory", temp_memory_dir)
        memory2 = MemoryManager("test-memory", temp_memory_dir)

        assert memory1 is memory2

    @pytest.mark.unit
    def test_different_sessions(self, temp_memory_dir):
        """Test that different session_ids return different instances."""
        memory1 = MemoryManager("memory-1", temp_memory_dir)
        memory2 = MemoryManager("memory-2", temp_memory_dir)

        assert memory1 is not memory2

    @pytest.mark.unit
    def test_write_read_memory(self, temp_memory_dir):
        """Test basic write and read operations."""
        memory = MemoryManager("write-read", temp_memory_dir)

        memory.write_memory("test_key", "test_value")
        result = memory.read_memory("test_key")

        assert result == "test_value"

    @pytest.mark.unit
    def test_write_complex_data(self, temp_memory_dir):
        """Test writing complex data structures."""
        memory = MemoryManager("complex-data", temp_memory_dir)

        complex_data = {
            "patterns": ["pattern1", "pattern2"],
            "scores": {"accuracy": 0.95, "recall": 0.88},
            "nested": {"deep": {"value": True}},
        }

        memory.write_memory("complex", complex_data)
        result = memory.read_memory("complex")

        assert result == complex_data

    @pytest.mark.unit
    def test_read_nonexistent(self, temp_memory_dir):
        """Test reading nonexistent key returns None."""
        memory = MemoryManager("nonexistent", temp_memory_dir)

        result = memory.read_memory("does_not_exist")
        assert result is None

    @pytest.mark.unit
    def test_list_memories(self, temp_memory_dir):
        """Test listing memory keys."""
        memory = MemoryManager("list-test", temp_memory_dir)

        memory.write_memory("key1", "value1")
        memory.write_memory("key2", "value2")
        memory.write_memory("key3", "value3")

        keys = memory.list_memories()
        assert "key1" in keys
        assert "key2" in keys
        assert "key3" in keys

    @pytest.mark.unit
    def test_delete_memory(self, temp_memory_dir):
        """Test deleting memory."""
        memory = MemoryManager("delete-test", temp_memory_dir)

        memory.write_memory("to_delete", "value")
        assert memory.read_memory("to_delete") == "value"

        result = memory.delete_memory("to_delete")
        assert result is True
        assert memory.read_memory("to_delete") is None

    @pytest.mark.unit
    def test_delete_nonexistent(self, temp_memory_dir):
        """Test deleting nonexistent key."""
        memory = MemoryManager("delete-none", temp_memory_dir)

        result = memory.delete_memory("does_not_exist")
        assert result is False

    @pytest.mark.unit
    def test_clear_all(self, temp_memory_dir):
        """Test clearing all memories."""
        memory = MemoryManager("clear-test", temp_memory_dir)

        memory.write_memory("key1", "value1")
        memory.write_memory("key2", "value2")

        memory.clear_all()

        assert memory.list_memories() == []

    @pytest.mark.unit
    def test_overwrite_memory(self, temp_memory_dir):
        """Test overwriting existing memory."""
        memory = MemoryManager("overwrite", temp_memory_dir)

        memory.write_memory("key", "initial")
        memory.write_memory("key", "updated")

        assert memory.read_memory("key") == "updated"

    @pytest.mark.unit
    def test_get_memory_with_metadata(self, temp_memory_dir):
        """Test getting memory with full metadata."""
        memory = MemoryManager("metadata-test", temp_memory_dir)

        memory.write_memory("test", {"data": True})

        result = memory.get_memory_with_metadata("test")

        assert result is not None
        assert result["value"] == {"data": True}
        assert "timestamp" in result
        assert result["session_id"] == "metadata-test"

    @pytest.mark.unit
    def test_export_for_serena(self, temp_memory_dir):
        """Test Serena MCP export format."""
        memory = MemoryManager("serena-export", temp_memory_dir)

        memory.write_memory("pattern1", {"type": "singleton"})
        memory.write_memory("pattern2", {"type": "factory"})

        export = memory.export_for_serena()

        assert export["session_id"] == "serena-export"
        assert export["memory_count"] == 2
        assert "export_timestamp" in export
        assert export["memories"]["pattern1"] == {"type": "singleton"}
        assert export["memories"]["pattern2"] == {"type": "factory"}

    @pytest.mark.unit
    def test_import_from_serena(self, temp_memory_dir):
        """Test Serena MCP import."""
        memory = MemoryManager("serena-import", temp_memory_dir)

        serena_data = {
            "memories": {
                "imported1": "value1",
                "imported2": {"nested": True},
            }
        }

        count = memory.import_from_serena(serena_data)

        assert count == 2
        assert memory.read_memory("imported1") == "value1"
        assert memory.read_memory("imported2") == {"nested": True}

    @pytest.mark.unit
    def test_persistence_across_instances(self, temp_memory_dir):
        """Test that memories persist across manager instances."""
        memory1 = MemoryManager("persist-test", temp_memory_dir)
        memory1.write_memory("persistent", "data")

        MemoryManager.reset_instance("persist-test")

        memory2 = MemoryManager("persist-test", temp_memory_dir)
        assert memory2.read_memory("persistent") == "data"

    @pytest.mark.unit
    def test_thread_safety(self, temp_memory_dir):
        """Test thread-safe memory operations."""
        memory = MemoryManager("thread-test", temp_memory_dir)
        errors = []

        def writer(index):
            try:
                for i in range(10):
                    memory.write_memory(f"key_{index}_{i}", f"value_{i}")
            except Exception as e:
                errors.append(e)

        threads = [threading.Thread(target=writer, args=(i,)) for i in range(5)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        assert len(errors) == 0
        assert len(memory.list_memories()) == 50  # 5 threads × 10 keys

    @pytest.mark.unit
    def test_reset_instance(self, temp_memory_dir):
        """Test reset_instance removes singleton."""
        memory1 = MemoryManager("reset-test", temp_memory_dir)
        MemoryManager.reset_instance("reset-test")
        memory2 = MemoryManager("reset-test", temp_memory_dir)

        assert memory1 is not memory2


# =============================================================================
# CONVENIENCE FUNCTION TESTS
# =============================================================================


class TestConvenienceFunctions:
    """Tests for module-level convenience functions."""

    @pytest.mark.unit
    def test_get_session_manager_default(self, temp_session_dir):
        """Test get_session_manager with default session."""
        with patch.object(SessionManager, "__new__") as mock_new:
            mock_instance = MagicMock()
            mock_new.return_value = mock_instance

            result = get_session_manager()

            mock_new.assert_called()

    @pytest.mark.unit
    def test_get_session_manager_custom(self, temp_session_dir):
        """Test get_session_manager with custom session_id."""
        manager = get_session_manager("custom-session")
        assert manager.session_id == "custom-session"

    @pytest.mark.unit
    def test_get_memory_manager_default(self, temp_memory_dir):
        """Test get_memory_manager with default session."""
        manager = get_memory_manager()
        assert manager.session_id == "default"

    @pytest.mark.unit
    def test_get_memory_manager_custom(self, temp_memory_dir):
        """Test get_memory_manager with custom session_id."""
        manager = get_memory_manager("custom-memory")
        assert manager.session_id == "custom-memory"

    @pytest.mark.unit
    def test_reset_session_manager_specific(self, temp_session_dir):
        """Test reset_session_manager for specific session."""
        manager1 = get_session_manager("specific-reset")
        reset_session_manager("specific-reset")
        manager2 = get_session_manager("specific-reset")

        assert manager1 is not manager2

    @pytest.mark.unit
    def test_reset_session_manager_all(self, temp_session_dir):
        """Test reset_session_manager for all sessions."""
        manager1 = get_session_manager("all-reset-1")
        manager2 = get_session_manager("all-reset-2")

        reset_session_manager()

        manager3 = get_session_manager("all-reset-1")
        manager4 = get_session_manager("all-reset-2")

        assert manager1 is not manager3
        assert manager2 is not manager4

    @pytest.mark.unit
    def test_reset_memory_manager_specific(self, temp_memory_dir):
        """Test reset_memory_manager for specific session."""
        memory1 = get_memory_manager("specific-mem-reset")
        reset_memory_manager("specific-mem-reset")
        memory2 = get_memory_manager("specific-mem-reset")

        assert memory1 is not memory2

    @pytest.mark.unit
    def test_reset_memory_manager_all(self, temp_memory_dir):
        """Test reset_memory_manager for all sessions."""
        memory1 = get_memory_manager("all-mem-1")
        memory2 = get_memory_manager("all-mem-2")

        reset_memory_manager()

        memory3 = get_memory_manager("all-mem-1")
        memory4 = get_memory_manager("all-mem-2")

        assert memory1 is not memory3
        assert memory2 is not memory4


# =============================================================================
# INTEGRATION TESTS
# =============================================================================


class TestSessionManagerIntegration:
    """Integration tests for session management."""

    @pytest.mark.integration
    def test_full_session_lifecycle(self, temp_session_dir, temp_memory_dir):
        """Test complete session lifecycle."""
        session_id = "lifecycle-test"

        # Initialize session
        session = SessionManager(session_id, temp_session_dir)
        memory = MemoryManager(session_id, temp_memory_dir)

        # Phase 1: Store initial context
        with session.locked_session() as data:
            data["state"]["phase"] = 1
            data["metadata"]["command"] = "dotnet"
            data["metadata"]["complexity"] = 6

        memory.write_memory("phase_1_result", {"prompt": "translated"})

        # Phase 2: Update state
        session.set_state("phase", 2)
        session.set_metadata("agents", ["dotnet-expert"])
        memory.write_memory("phase_2_tasks", ["task1", "task2", "task3"])

        # Phase 3-4: Simulate work
        session.set_state("phase", 3)
        session.set_state("current_agent", "dotnet-expert")

        # Phase 5: Finalize
        session.set_state("phase", 5)
        memory.write_memory("session_outcome", {"success": True, "patterns_learned": 3})

        # Verify final state
        info = session.get_session_info()
        assert session.get_state("phase") == 5
        assert memory.read_memory("session_outcome")["success"] is True

        # Export for Serena
        serena_export = memory.export_for_serena()
        assert serena_export["memory_count"] == 3

    @pytest.mark.integration
    def test_concurrent_session_access(self, temp_session_dir):
        """Test concurrent access to same session."""
        session_id = "concurrent-access"
        manager = SessionManager(session_id, temp_session_dir)
        results = []
        errors = []

        def access_session(thread_id):
            try:
                with manager.locked_session() as data:
                    if "access_count" not in data:
                        data["access_count"] = 0
                    data["access_count"] += 1
                    results.append(thread_id)
                    time.sleep(0.05)  # Simulate work
            except Exception as e:
                errors.append(e)

        threads = [threading.Thread(target=access_session, args=(i,)) for i in range(5)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        assert len(errors) == 0
        with manager.locked_session() as data:
            assert data["access_count"] == 5


# =============================================================================
# EDGE CASES
# =============================================================================


class TestEdgeCases:
    """Tests for edge cases and error handling."""

    @pytest.mark.unit
    def test_empty_session_id(self, temp_session_dir):
        """Test handling of empty session_id."""
        manager = SessionManager("", temp_session_dir)
        assert manager.session_id == ""

    @pytest.mark.unit
    def test_special_characters_in_session_id(self, temp_session_dir):
        """Test session_id with special characters."""
        # Note: Some characters may not work on all filesystems
        session_id = "test_session-123"
        manager = SessionManager(session_id, temp_session_dir)

        with manager.locked_session() as data:
            data["test"] = True

        assert manager.exists()

    @pytest.mark.unit
    def test_unicode_in_memory(self, temp_memory_dir):
        """Test storing unicode data in memory."""
        memory = MemoryManager("unicode-test", temp_memory_dir)

        unicode_data = {
            "turkish": "Türkçe karakterler: ğüşıöç",
            "emoji": "🚀🔥✅",
            "japanese": "日本語",
        }

        memory.write_memory("unicode", unicode_data)
        result = memory.read_memory("unicode")

        assert result == unicode_data

    @pytest.mark.unit
    def test_large_data(self, temp_memory_dir):
        """Test storing large data structures."""
        memory = MemoryManager("large-data", temp_memory_dir)

        large_list = list(range(10000))
        memory.write_memory("large", large_list)

        result = memory.read_memory("large")
        assert result == large_list

    @pytest.mark.unit
    def test_nested_deep_data(self, temp_memory_dir):
        """Test deeply nested data structures."""
        memory = MemoryManager("nested-deep", temp_memory_dir)

        nested = {"level1": {"level2": {"level3": {"level4": {"value": True}}}}}
        memory.write_memory("nested", nested)

        result = memory.read_memory("nested")
        assert result["level1"]["level2"]["level3"]["level4"]["value"] is True

    @pytest.mark.unit
    def test_memory_file_corruption_recovery(self, temp_memory_dir):
        """Test recovery from corrupted memory file."""
        memory = MemoryManager("corrupt-test", temp_memory_dir)

        # Write valid data first
        memory.write_memory("valid", "data")

        # Corrupt the file
        with open(memory.memory_file, "w") as f:
            f.write("not valid json {{{")

        # Should return empty on corruption
        result = memory.read_memory("valid")
        assert result is None

        # Should be able to write new data
        memory.write_memory("new", "value")
        assert memory.read_memory("new") == "value"

    @pytest.mark.unit
    def test_session_file_corruption_recovery(self, temp_session_dir):
        """Test recovery from corrupted session file."""
        manager = SessionManager("corrupt-session", temp_session_dir)

        with manager.locked_session() as data:
            data["test"] = True

        # Corrupt the file
        manager.data_file.write_text("corrupted json {{{")

        # Should handle gracefully
        with manager.locked_session(create_if_missing=True) as data:
            # New session should be created
            assert "session_id" in data

    @pytest.mark.unit
    def test_cleanup_empty_session_dir(self, temp_session_dir):
        """Test cleanup with empty directories."""
        # Create empty directory (no session.json)
        empty_dir = temp_session_dir / "empty-session"
        empty_dir.mkdir(parents=True)

        cleaned = SessionManager.cleanup_stale_sessions(temp_session_dir)
        assert cleaned == 1
        assert not empty_dir.exists()

    @pytest.mark.unit
    def test_list_sessions_empty_dir(self, temp_session_dir):
        """Test list_sessions on empty directory."""
        sessions = SessionManager.list_sessions(temp_session_dir)
        assert sessions == []

    @pytest.mark.unit
    def test_list_sessions_nonexistent_dir(self, temp_dir):
        """Test list_sessions on nonexistent directory."""
        sessions = SessionManager.list_sessions(temp_dir / "nonexistent")
        assert sessions == []
