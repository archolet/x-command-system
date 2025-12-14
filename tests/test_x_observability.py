"""
/x: Enterprise Command System - Observability Module Tests.

Tests for distributed tracing with SpanContext, XSpan, XTracer, and PhaseTracker.
"""

import sys
import threading
import time
from pathlib import Path

import pytest

# Add scripts to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))

from lib.x_observability import (
    PhaseTracker,
    SpanContext,
    XSpan,
    XTracer,
    get_phase_tracker,
    get_tracer,
    reset_tracer,
)


# =============================================================================
# FIXTURES
# =============================================================================


@pytest.fixture(autouse=True)
def reset_tracer_instances():
    """Reset all tracer instances before and after each test."""
    XTracer.reset_all()
    yield
    XTracer.reset_all()


# =============================================================================
# SPAN CONTEXT TESTS
# =============================================================================


class TestSpanContext:
    """Tests for SpanContext class."""

    @pytest.mark.unit
    def test_generate_root_span(self):
        """Test generating a root span context."""
        ctx = SpanContext.generate()
        assert ctx.trace_id is not None
        assert len(ctx.trace_id) == 32
        assert ctx.span_id is not None
        assert len(ctx.span_id) == 16
        assert ctx.parent_span_id is None

    @pytest.mark.unit
    def test_generate_child_span(self):
        """Test generating a child span context."""
        parent = SpanContext.generate()
        child = SpanContext.generate(parent=parent)

        assert child.trace_id == parent.trace_id
        assert child.span_id != parent.span_id
        assert child.parent_span_id == parent.span_id

    @pytest.mark.unit
    def test_trace_id_format(self):
        """Test trace_id is valid hex format."""
        ctx = SpanContext.generate()
        int(ctx.trace_id, 16)  # Should not raise

    @pytest.mark.unit
    def test_span_id_format(self):
        """Test span_id is valid hex format."""
        ctx = SpanContext.generate()
        int(ctx.span_id, 16)  # Should not raise

    @pytest.mark.unit
    def test_unique_trace_ids(self):
        """Test that generated trace_ids are unique."""
        contexts = [SpanContext.generate() for _ in range(100)]
        trace_ids = [ctx.trace_id for ctx in contexts]
        assert len(set(trace_ids)) == 100

    @pytest.mark.unit
    def test_unique_span_ids(self):
        """Test that generated span_ids are unique."""
        contexts = [SpanContext.generate() for _ in range(100)]
        span_ids = [ctx.span_id for ctx in contexts]
        assert len(set(span_ids)) == 100

    @pytest.mark.unit
    def test_to_dict_root(self):
        """Test to_dict for root span."""
        ctx = SpanContext.generate()
        d = ctx.to_dict()

        assert "trace_id" in d
        assert "span_id" in d
        assert "parent_span_id" not in d

    @pytest.mark.unit
    def test_to_dict_child(self):
        """Test to_dict for child span."""
        parent = SpanContext.generate()
        child = SpanContext.generate(parent=parent)
        d = child.to_dict()

        assert d["trace_id"] == parent.trace_id
        assert d["parent_span_id"] == parent.span_id


# =============================================================================
# XSPAN TESTS
# =============================================================================


class TestXSpan:
    """Tests for XSpan class."""

    @pytest.fixture
    def span(self):
        """Create a basic span for testing."""
        ctx = SpanContext.generate()
        return XSpan(name="test_span", context=ctx)

    @pytest.mark.unit
    def test_basic_creation(self, span):
        """Test basic span creation."""
        assert span.name == "test_span"
        assert span.context is not None
        assert span.start_time is not None
        assert span.end_time is None
        assert span.status == "OK"
        assert span.attributes == {}
        assert span.events == []

    @pytest.mark.unit
    def test_genai_defaults(self, span):
        """Test GenAI default values."""
        assert span.gen_ai_system == "x-enterprise"
        assert span.gen_ai_request_model is None
        assert span.gen_ai_usage_input_tokens == 0
        assert span.gen_ai_usage_output_tokens == 0

    @pytest.mark.unit
    def test_set_attribute(self, span):
        """Test setting a single attribute."""
        span.set_attribute("key", "value")
        assert span.attributes["key"] == "value"

    @pytest.mark.unit
    def test_set_attributes(self, span):
        """Test setting multiple attributes."""
        span.set_attributes({"key1": "value1", "key2": 123})
        assert span.attributes["key1"] == "value1"
        assert span.attributes["key2"] == 123

    @pytest.mark.unit
    def test_add_event(self, span):
        """Test adding an event."""
        span.add_event("test_event", {"attr": "value"})
        assert len(span.events) == 1
        assert span.events[0]["name"] == "test_event"
        assert span.events[0]["attributes"]["attr"] == "value"
        assert "timestamp" in span.events[0]

    @pytest.mark.unit
    def test_add_event_custom_timestamp(self, span):
        """Test adding event with custom timestamp."""
        custom_time = 1234567890.0
        span.add_event("test_event", timestamp=custom_time)
        assert span.events[0]["timestamp"] == custom_time

    @pytest.mark.unit
    def test_record_tokens(self, span):
        """Test recording token usage."""
        span.record_tokens(100, 50)
        assert span.gen_ai_usage_input_tokens == 100
        assert span.gen_ai_usage_output_tokens == 50

    @pytest.mark.unit
    def test_record_tokens_accumulates(self, span):
        """Test that token recording accumulates."""
        span.record_tokens(100, 50)
        span.record_tokens(200, 100)
        assert span.gen_ai_usage_input_tokens == 300
        assert span.gen_ai_usage_output_tokens == 150

    @pytest.mark.unit
    def test_set_model(self, span):
        """Test setting model."""
        span.set_model("claude-3-opus")
        assert span.gen_ai_request_model == "claude-3-opus"

    @pytest.mark.unit
    def test_set_status(self, span):
        """Test setting status."""
        span.set_status("ERROR", "Something went wrong")
        assert span.status == "ERROR"
        assert span.attributes["status_description"] == "Something went wrong"

    @pytest.mark.unit
    def test_set_error(self, span):
        """Test setting error from exception."""
        error = ValueError("Test error message")
        span.set_error(error)

        assert span.status == "ERROR"
        assert span.attributes["exception.type"] == "ValueError"
        assert span.attributes["exception.message"] == "Test error message"
        assert len(span.events) == 1
        assert span.events[0]["name"] == "exception"

    @pytest.mark.unit
    def test_end_span(self, span):
        """Test ending a span."""
        assert span.end_time is None
        span.end()
        assert span.end_time is not None

    @pytest.mark.unit
    def test_end_with_status(self, span):
        """Test ending with specific status."""
        span.end(status="ERROR")
        assert span.status == "ERROR"
        assert span.is_ended

    @pytest.mark.unit
    def test_duration_ms(self, span):
        """Test duration calculation."""
        assert span.duration_ms is None
        time.sleep(0.01)  # 10ms
        span.end()
        assert span.duration_ms is not None
        assert span.duration_ms >= 10

    @pytest.mark.unit
    def test_is_ended(self, span):
        """Test is_ended property."""
        assert not span.is_ended
        span.end()
        assert span.is_ended

    @pytest.mark.unit
    def test_to_dict_basic(self, span):
        """Test basic to_dict conversion."""
        d = span.to_dict()

        assert d["name"] == "test_span"
        assert "context" in d
        assert d["start_time"] == span.start_time
        assert d["status"] == "OK"
        assert "gen_ai" in d
        assert d["gen_ai"]["system"] == "x-enterprise"

    @pytest.mark.unit
    def test_to_dict_with_end(self, span):
        """Test to_dict after ending."""
        span.end()
        d = span.to_dict()

        assert "end_time" in d
        assert "duration_ms" in d

    @pytest.mark.unit
    def test_to_dict_with_tokens(self, span):
        """Test to_dict with token usage."""
        span.record_tokens(100, 50)
        span.set_model("claude-3-opus")
        d = span.to_dict()

        assert d["gen_ai"]["request.model"] == "claude-3-opus"
        assert d["gen_ai"]["usage"]["input_tokens"] == 100
        assert d["gen_ai"]["usage"]["output_tokens"] == 50

    @pytest.mark.unit
    def test_to_dict_with_events(self, span):
        """Test to_dict with events."""
        span.add_event("event1")
        span.add_event("event2")
        d = span.to_dict()

        assert "events" in d
        assert len(d["events"]) == 2


# =============================================================================
# XTRACER TESTS
# =============================================================================


class TestXTracer:
    """Tests for XTracer class."""

    @pytest.mark.unit
    def test_singleton_pattern(self):
        """Test that same session_id returns same instance."""
        tracer1 = XTracer("test-session")
        tracer2 = XTracer("test-session")
        assert tracer1 is tracer2

    @pytest.mark.unit
    def test_different_sessions(self):
        """Test that different session_ids return different instances."""
        tracer1 = XTracer("session-1")
        tracer2 = XTracer("session-2")
        assert tracer1 is not tracer2

    @pytest.mark.unit
    def test_default_session_id(self):
        """Test default session_id."""
        tracer = XTracer()
        assert tracer.session_id == "default"

    @pytest.mark.unit
    def test_start_span_context_manager(self):
        """Test start_span as context manager."""
        tracer = XTracer("test")

        with tracer.start_span("test_op") as span:
            assert span.name == "test_op"
            assert not span.is_ended

        assert span.is_ended

    @pytest.mark.unit
    def test_start_span_with_attributes(self):
        """Test start_span with initial attributes."""
        tracer = XTracer("test")

        with tracer.start_span("test_op", attributes={"key": "value"}) as span:
            assert span.attributes["key"] == "value"

    @pytest.mark.unit
    def test_nested_spans(self):
        """Test nested span creation."""
        tracer = XTracer("test")

        with tracer.start_span("parent") as parent:
            with tracer.start_span("child") as child:
                assert child.context.parent_span_id == parent.context.span_id
                assert child.context.trace_id == parent.context.trace_id

    @pytest.mark.unit
    def test_explicit_parent_span(self):
        """Test explicit parent span."""
        tracer = XTracer("test")

        with tracer.start_span("parent1") as parent1:
            with tracer.start_span("parent2") as parent2:
                with tracer.start_span("child", parent=parent1) as child:
                    # Child should be linked to parent1, not parent2
                    assert child.context.parent_span_id == parent1.context.span_id

    @pytest.mark.unit
    def test_span_error_handling(self):
        """Test that exceptions are recorded in span."""
        tracer = XTracer("test")

        with pytest.raises(ValueError):
            with tracer.start_span("error_op") as span:
                raise ValueError("Test error")

        assert span.status == "ERROR"
        assert "exception.type" in span.attributes

    @pytest.mark.unit
    def test_start_span_manual(self):
        """Test manual span management."""
        tracer = XTracer("test")

        span = tracer.start_span_manual("manual_op")
        assert not span.is_ended
        assert span in tracer.get_all_spans()

        tracer.end_span(span)
        assert span.is_ended

    @pytest.mark.unit
    def test_get_active_span(self):
        """Test getting active span."""
        tracer = XTracer("test")

        assert tracer.get_active_span() is None

        with tracer.start_span("op") as span:
            assert tracer.get_active_span() is span

        assert tracer.get_active_span() is None

    @pytest.mark.unit
    def test_get_all_spans(self):
        """Test getting all spans."""
        tracer = XTracer("test")

        with tracer.start_span("op1"):
            pass
        with tracer.start_span("op2"):
            pass

        spans = tracer.get_all_spans()
        assert len(spans) == 2

    @pytest.mark.unit
    def test_get_completed_spans(self):
        """Test getting completed spans."""
        tracer = XTracer("test")

        with tracer.start_span("completed"):
            pass

        manual = tracer.start_span_manual("manual")
        # Don't end manual span

        completed = tracer.get_completed_spans()
        assert len(completed) == 1
        assert completed[0].name == "completed"

        tracer.end_span(manual)

    @pytest.mark.unit
    def test_get_spans_by_name(self):
        """Test getting spans by name."""
        tracer = XTracer("test")

        with tracer.start_span("target"):
            pass
        with tracer.start_span("other"):
            pass
        with tracer.start_span("target"):
            pass

        targets = tracer.get_spans_by_name("target")
        assert len(targets) == 2

    @pytest.mark.unit
    def test_export_traces(self):
        """Test exporting traces."""
        tracer = XTracer("test")

        with tracer.start_span("op") as span:
            span.set_attribute("key", "value")

        traces = tracer.export_traces()
        assert len(traces) == 1
        assert traces[0]["name"] == "op"
        assert traces[0]["attributes"]["key"] == "value"

    @pytest.mark.unit
    def test_export_trace_summary(self):
        """Test exporting trace summary."""
        tracer = XTracer("test")

        with tracer.start_span("op1") as span:
            span.record_tokens(100, 50)
        with tracer.start_span("op2") as span:
            span.record_tokens(200, 100)
            span.set_status("ERROR")

        summary = tracer.export_trace_summary()

        assert summary["session_id"] == "test"
        assert summary["total_spans"] == 2
        assert summary["completed_spans"] == 2
        assert summary["active_spans"] == 0
        assert summary["error_spans"] == 1
        assert summary["total_input_tokens"] == 300
        assert summary["total_output_tokens"] == 150

    @pytest.mark.unit
    def test_clear(self):
        """Test clearing spans."""
        tracer = XTracer("test")

        with tracer.start_span("op"):
            pass

        assert len(tracer.get_all_spans()) == 1

        tracer.clear()
        assert len(tracer.get_all_spans()) == 0

    @pytest.mark.unit
    def test_reset_instance(self):
        """Test resetting specific instance."""
        tracer = XTracer("test")
        with tracer.start_span("op"):
            pass

        XTracer.reset_instance("test")

        # New instance should be clean
        new_tracer = XTracer("test")
        assert len(new_tracer.get_all_spans()) == 0

    @pytest.mark.unit
    def test_reset_all(self):
        """Test resetting all instances."""
        XTracer("session1")
        XTracer("session2")

        XTracer.reset_all()

        # Both should be new instances
        assert len(XTracer._instances) == 0

    @pytest.mark.unit
    def test_thread_safety(self):
        """Test thread safety of tracer operations."""
        tracer = XTracer("thread-test")
        errors = []

        def create_spans(thread_id):
            try:
                for i in range(50):
                    with tracer.start_span(f"thread_{thread_id}_span_{i}"):
                        time.sleep(0.001)
            except Exception as e:
                errors.append(e)

        threads = [threading.Thread(target=create_spans, args=(i,)) for i in range(5)]

        for t in threads:
            t.start()
        for t in threads:
            t.join()

        assert len(errors) == 0
        assert len(tracer.get_all_spans()) == 250


# =============================================================================
# CONVENIENCE FUNCTION TESTS
# =============================================================================


class TestConvenienceFunctions:
    """Tests for convenience functions."""

    @pytest.mark.unit
    def test_get_tracer_default(self):
        """Test get_tracer with default session."""
        tracer = get_tracer()
        assert tracer.session_id == "default"

    @pytest.mark.unit
    def test_get_tracer_custom(self):
        """Test get_tracer with custom session."""
        tracer = get_tracer("custom")
        assert tracer.session_id == "custom"

    @pytest.mark.unit
    def test_get_tracer_returns_same_instance(self):
        """Test get_tracer returns same instance for same session."""
        tracer1 = get_tracer("test")
        tracer2 = get_tracer("test")
        assert tracer1 is tracer2

    @pytest.mark.unit
    def test_reset_tracer_default(self):
        """Test reset_tracer with default session."""
        tracer = get_tracer()
        with tracer.start_span("op"):
            pass
        assert len(tracer.get_all_spans()) == 1

        reset_tracer()

        new_tracer = get_tracer()
        assert len(new_tracer.get_all_spans()) == 0

    @pytest.mark.unit
    def test_reset_tracer_custom(self):
        """Test reset_tracer with custom session."""
        tracer = get_tracer("custom")
        with tracer.start_span("op"):
            pass

        reset_tracer("custom")

        new_tracer = get_tracer("custom")
        assert len(new_tracer.get_all_spans()) == 0


# =============================================================================
# PHASE TRACKER TESTS
# =============================================================================


class TestPhaseTracker:
    """Tests for PhaseTracker class."""

    @pytest.fixture
    def tracker(self):
        """Create a phase tracker for testing."""
        tracer = get_tracer("phase-test")
        return PhaseTracker(tracer)

    @pytest.mark.unit
    def test_track_phase(self, tracker):
        """Test basic phase tracking."""
        with tracker.track_phase(1, command="dotnet") as span:
            assert span.name == "x_phase_1_prompt_engineering"
            assert span.attributes["x.phase"] == 1
            assert span.attributes["x.phase_name"] == "prompt_engineering"
            assert span.attributes["x.command"] == "dotnet"

    @pytest.mark.unit
    def test_track_all_phases(self, tracker):
        """Test tracking all defined phases."""
        for phase_num in range(6):
            with tracker.track_phase(phase_num) as span:
                assert span.attributes["x.phase"] == phase_num

    @pytest.mark.unit
    def test_track_phase_with_attributes(self, tracker):
        """Test phase tracking with custom attributes."""
        with tracker.track_phase(
            2, attributes={"complexity": 7, "agents": ["dotnet-expert"]}
        ) as span:
            assert span.attributes["complexity"] == 7
            assert span.attributes["agents"] == ["dotnet-expert"]

    @pytest.mark.unit
    def test_track_agent(self, tracker):
        """Test agent tracking."""
        with tracker.track_agent("dotnet-expert") as span:
            assert span.name == "x_agent_dotnet-expert"
            assert span.attributes["x.agent_type"] == "dotnet-expert"

    @pytest.mark.unit
    def test_track_agent_with_parent(self, tracker):
        """Test agent tracking with parent span."""
        tracer = get_tracer("phase-test")

        with tracer.start_span("parent") as parent:
            with tracker.track_agent("test-agent", parent_span=parent) as agent_span:
                assert agent_span.context.parent_span_id == parent.context.span_id

    @pytest.mark.unit
    def test_track_mcp(self, tracker):
        """Test MCP tracking."""
        with tracker.track_mcp("sequential", "think") as span:
            assert span.name == "x_mcp_sequential_think"
            assert span.attributes["x.mcp_name"] == "sequential"
            assert span.attributes["x.mcp_operation"] == "think"

    @pytest.mark.unit
    def test_track_mcp_with_attributes(self, tracker):
        """Test MCP tracking with custom attributes."""
        with tracker.track_mcp(
            "context7", "lookup", attributes={"library": "angular"}
        ) as span:
            assert span.attributes["library"] == "angular"

    @pytest.mark.unit
    def test_get_phase_tracker(self):
        """Test get_phase_tracker function."""
        tracker = get_phase_tracker("test-session")
        assert isinstance(tracker, PhaseTracker)


# =============================================================================
# INTEGRATION TESTS
# =============================================================================


class TestObservabilityIntegration:
    """Integration tests for the observability module."""

    @pytest.mark.integration
    def test_full_workflow_simulation(self):
        """Test simulating a full /x: workflow with tracing."""
        tracer = get_tracer("integration-test")
        tracker = PhaseTracker(tracer)

        # Phase 1: Prompt Engineering
        with tracker.track_phase(1, command="dotnet") as phase1:
            phase1.record_tokens(500, 0)
            phase1.set_attribute("complexity", 6)

        # Phase 2: Task Decomposition
        with tracker.track_phase(2) as phase2:
            phase2.add_event("tasks_created", {"count": 3})

        # Phase 3: Worker Execution
        with tracker.track_phase(3) as phase3:
            with tracker.track_agent("dotnet-expert", parent_span=phase3) as agent:
                agent.record_tokens(1000, 500)
                agent.set_model("claude-3-opus")

            with tracker.track_mcp("context7", "lookup", parent_span=phase3) as mcp:
                mcp.set_attribute("library", "asp.net-core")

        # Phase 4: Test Validation
        with tracker.track_phase(4) as phase4:
            phase4.add_event("tests_passed", {"count": 10})

        # Phase 5: Documentation
        with tracker.track_phase(5) as phase5:
            phase5.add_event("docs_updated")

        # Verify all spans recorded
        spans = tracer.get_all_spans()
        assert len(spans) == 7  # 5 phases + 1 agent + 1 mcp

        # Verify summary
        summary = tracer.export_trace_summary()
        assert summary["completed_spans"] == 7
        assert summary["total_input_tokens"] == 1500
        assert summary["total_output_tokens"] == 500
        assert summary["error_spans"] == 0

    @pytest.mark.integration
    def test_error_propagation(self):
        """Test that errors are properly captured."""
        tracer = get_tracer("error-test")
        tracker = PhaseTracker(tracer)

        with pytest.raises(RuntimeError):
            with tracker.track_phase(3) as phase:
                with tracker.track_agent("test-agent") as agent:
                    raise RuntimeError("Agent failure")

        summary = tracer.export_trace_summary()
        assert summary["error_spans"] >= 1

    @pytest.mark.integration
    def test_multiple_sessions_isolation(self):
        """Test that sessions are isolated."""
        tracer1 = get_tracer("session-1")
        tracer2 = get_tracer("session-2")

        with tracer1.start_span("op1"):
            pass
        with tracer2.start_span("op2"):
            with tracer2.start_span("op3"):
                pass

        assert len(tracer1.get_all_spans()) == 1
        assert len(tracer2.get_all_spans()) == 2


# =============================================================================
# EDGE CASES
# =============================================================================


class TestEdgeCases:
    """Tests for edge cases and unusual inputs."""

    @pytest.mark.unit
    def test_empty_span_name(self):
        """Test span with empty name."""
        tracer = get_tracer("edge")
        with tracer.start_span("") as span:
            assert span.name == ""

    @pytest.mark.unit
    def test_unicode_in_attributes(self):
        """Test unicode characters in attributes."""
        tracer = get_tracer("edge")
        with tracer.start_span("op") as span:
            span.set_attribute("turkish", "çalışıyor")
            span.set_attribute("emoji", "🚀")

        traces = tracer.export_traces()
        assert traces[0]["attributes"]["turkish"] == "çalışıyor"
        assert traces[0]["attributes"]["emoji"] == "🚀"

    @pytest.mark.unit
    def test_nested_dict_attributes(self):
        """Test nested dictionary in attributes."""
        tracer = get_tracer("edge")
        with tracer.start_span("op") as span:
            span.set_attribute("nested", {"level1": {"level2": "value"}})

        traces = tracer.export_traces()
        assert traces[0]["attributes"]["nested"]["level1"]["level2"] == "value"

    @pytest.mark.unit
    def test_list_attributes(self):
        """Test list values in attributes."""
        tracer = get_tracer("edge")
        with tracer.start_span("op") as span:
            span.set_attribute("tags", ["tag1", "tag2", "tag3"])

        traces = tracer.export_traces()
        assert traces[0]["attributes"]["tags"] == ["tag1", "tag2", "tag3"]

    @pytest.mark.unit
    def test_very_long_span_name(self):
        """Test very long span name."""
        tracer = get_tracer("edge")
        long_name = "a" * 1000
        with tracer.start_span(long_name) as span:
            assert span.name == long_name

    @pytest.mark.unit
    def test_many_events(self):
        """Test adding many events."""
        tracer = get_tracer("edge")
        with tracer.start_span("op") as span:
            for i in range(100):
                span.add_event(f"event_{i}")

        assert len(span.events) == 100

    @pytest.mark.unit
    def test_zero_tokens(self):
        """Test recording zero tokens."""
        tracer = get_tracer("edge")
        with tracer.start_span("op") as span:
            span.record_tokens(0, 0)

        traces = tracer.export_traces()
        # Should not include usage if both are 0
        assert "usage" not in traces[0]["gen_ai"]

    @pytest.mark.unit
    def test_summary_empty_tracer(self):
        """Test summary on empty tracer."""
        tracer = get_tracer("empty")
        summary = tracer.export_trace_summary()

        assert summary["total_spans"] == 0
        assert summary["avg_duration_ms"] == 0
        assert summary["max_duration_ms"] == 0
        assert summary["min_duration_ms"] == 0

    @pytest.mark.unit
    def test_unknown_phase_number(self):
        """Test tracking unknown phase number."""
        tracker = get_phase_tracker("edge")
        with tracker.track_phase(99) as span:
            assert span.attributes["x.phase"] == 99
            assert span.attributes["x.phase_name"] == "phase_99"

    @pytest.mark.unit
    def test_special_session_ids(self):
        """Test special characters in session IDs."""
        special_ids = ["session/with/slashes", "session with spaces", "türkçe-session"]

        for sid in special_ids:
            tracer = get_tracer(sid)
            with tracer.start_span("op"):
                pass
            assert tracer.session_id == sid
            XTracer.reset_instance(sid)
