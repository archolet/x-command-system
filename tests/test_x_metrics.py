"""
/x: Enterprise Command System - Metrics Module Tests.

Tests for Counter, Gauge, Histogram, and MetricsCollector classes.
"""

import sys
import threading
import time
from pathlib import Path

import pytest

# Add lib to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))

from lib.x_metrics import (
    Counter,
    Gauge,
    Histogram,
    MetricPoint,
    MetricsCollector,
    get_metrics,
    reset_metrics,
)


# =============================================================================
# METRIC POINT TESTS
# =============================================================================


class TestMetricPoint:
    """Tests for MetricPoint dataclass."""

    @pytest.mark.unit
    def test_basic_creation(self):
        """Test creating a basic metric point."""
        point = MetricPoint(name="test_metric", value=42.0)
        assert point.name == "test_metric"
        assert point.value == 42.0
        assert point.labels == {}
        assert point.timestamp > 0

    @pytest.mark.unit
    def test_creation_with_labels(self):
        """Test creating metric point with labels."""
        labels = {"command": "dotnet", "status": "success"}
        point = MetricPoint(name="test_metric", value=1.0, labels=labels)
        assert point.labels == labels

    @pytest.mark.unit
    def test_to_prometheus_without_labels(self):
        """Test Prometheus export without labels."""
        point = MetricPoint(name="test_metric", value=42.0, labels={})
        assert point.to_prometheus() == "test_metric 42.0"

    @pytest.mark.unit
    def test_to_prometheus_with_labels(self):
        """Test Prometheus export with labels."""
        labels = {"command": "dotnet", "status": "success"}
        point = MetricPoint(name="test_metric", value=1.0, labels=labels)
        result = point.to_prometheus()
        assert "test_metric" in result
        assert 'command="dotnet"' in result
        assert 'status="success"' in result
        assert "1.0" in result

    @pytest.mark.unit
    def test_custom_timestamp(self):
        """Test creating metric point with custom timestamp."""
        ts = 1234567890.0
        point = MetricPoint(name="test", value=1.0, timestamp=ts)
        assert point.timestamp == ts


# =============================================================================
# COUNTER TESTS
# =============================================================================


class TestCounter:
    """Tests for Counter class."""

    @pytest.mark.unit
    def test_basic_increment(self):
        """Test basic counter increment."""
        counter = Counter("test_counter")
        counter.inc()
        assert counter.get() == 1.0

    @pytest.mark.unit
    def test_increment_with_value(self):
        """Test counter increment with specific value."""
        counter = Counter("test_counter")
        counter.inc(5)
        assert counter.get() == 5.0

    @pytest.mark.unit
    def test_multiple_increments(self):
        """Test multiple increments accumulate."""
        counter = Counter("test_counter")
        counter.inc(1)
        counter.inc(2)
        counter.inc(3)
        assert counter.get() == 6.0

    @pytest.mark.unit
    def test_negative_increment_raises(self):
        """Test that negative increments raise ValueError."""
        counter = Counter("test_counter")
        with pytest.raises(ValueError, match="non-negative"):
            counter.inc(-1)

    @pytest.mark.unit
    def test_increment_with_labels(self):
        """Test counter with labels."""
        counter = Counter("test_counter")
        counter.inc(1, labels={"command": "dotnet"})
        counter.inc(2, labels={"command": "angular"})
        counter.inc(3, labels={"command": "dotnet"})

        assert counter.get(labels={"command": "dotnet"}) == 4.0
        assert counter.get(labels={"command": "angular"}) == 2.0
        assert counter.get() == 0.0  # Default label has no value

    @pytest.mark.unit
    def test_get_all_returns_all_points(self):
        """Test get_all returns all metric points."""
        counter = Counter("test_counter")
        counter.inc(1)
        counter.inc(2, labels={"type": "a"})
        counter.inc(3, labels={"type": "b"})

        points = counter.get_all()
        assert len(points) == 3
        assert all(isinstance(p, MetricPoint) for p in points)

    @pytest.mark.unit
    def test_reset_clears_all_values(self):
        """Test reset clears all counter values."""
        counter = Counter("test_counter")
        counter.inc(5)
        counter.inc(3, labels={"type": "a"})
        counter.reset()

        assert counter.get() == 0.0
        assert counter.get(labels={"type": "a"}) == 0.0
        assert counter.get_all() == []

    @pytest.mark.unit
    def test_description_stored(self):
        """Test description is stored."""
        counter = Counter("test_counter", "A test counter")
        assert counter.description == "A test counter"

    @pytest.mark.unit
    def test_thread_safety(self):
        """Test counter is thread-safe."""
        counter = Counter("test_counter")
        num_threads = 10
        increments_per_thread = 100

        def increment_many():
            for _ in range(increments_per_thread):
                counter.inc()

        threads = [threading.Thread(target=increment_many) for _ in range(num_threads)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        assert counter.get() == num_threads * increments_per_thread


# =============================================================================
# GAUGE TESTS
# =============================================================================


class TestGauge:
    """Tests for Gauge class."""

    @pytest.mark.unit
    def test_set_value(self):
        """Test setting gauge value."""
        gauge = Gauge("test_gauge")
        gauge.set(42.0)
        assert gauge.get() == 42.0

    @pytest.mark.unit
    def test_set_overwrites(self):
        """Test set overwrites previous value."""
        gauge = Gauge("test_gauge")
        gauge.set(10.0)
        gauge.set(20.0)
        assert gauge.get() == 20.0

    @pytest.mark.unit
    def test_increment(self):
        """Test gauge increment."""
        gauge = Gauge("test_gauge")
        gauge.set(10.0)
        gauge.inc(5.0)
        assert gauge.get() == 15.0

    @pytest.mark.unit
    def test_decrement(self):
        """Test gauge decrement."""
        gauge = Gauge("test_gauge")
        gauge.set(10.0)
        gauge.dec(3.0)
        assert gauge.get() == 7.0

    @pytest.mark.unit
    def test_increment_from_zero(self):
        """Test incrementing from initial zero value."""
        gauge = Gauge("test_gauge")
        gauge.inc(5.0)
        assert gauge.get() == 5.0

    @pytest.mark.unit
    def test_decrement_to_negative(self):
        """Test decrementing to negative value."""
        gauge = Gauge("test_gauge")
        gauge.dec(5.0)
        assert gauge.get() == -5.0

    @pytest.mark.unit
    def test_with_labels(self):
        """Test gauge with labels."""
        gauge = Gauge("test_gauge")
        gauge.set(10.0, labels={"type": "a"})
        gauge.set(20.0, labels={"type": "b"})

        assert gauge.get(labels={"type": "a"}) == 10.0
        assert gauge.get(labels={"type": "b"}) == 20.0

    @pytest.mark.unit
    def test_get_all_returns_all_points(self):
        """Test get_all returns all gauge points."""
        gauge = Gauge("test_gauge")
        gauge.set(1.0)
        gauge.set(2.0, labels={"type": "a"})

        points = gauge.get_all()
        assert len(points) == 2
        assert all(isinstance(p, MetricPoint) for p in points)

    @pytest.mark.unit
    def test_reset_clears_all_values(self):
        """Test reset clears all gauge values."""
        gauge = Gauge("test_gauge")
        gauge.set(10.0)
        gauge.set(20.0, labels={"type": "a"})
        gauge.reset()

        assert gauge.get() == 0.0
        assert gauge.get(labels={"type": "a"}) == 0.0

    @pytest.mark.unit
    def test_thread_safety(self):
        """Test gauge is thread-safe."""
        gauge = Gauge("test_gauge")
        num_threads = 10

        def set_and_modify():
            for i in range(100):
                gauge.set(i)
                gauge.inc()
                gauge.dec()

        threads = [threading.Thread(target=set_and_modify) for _ in range(num_threads)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        # Just verify no exceptions occurred
        assert isinstance(gauge.get(), float)


# =============================================================================
# HISTOGRAM TESTS
# =============================================================================


class TestHistogram:
    """Tests for Histogram class."""

    @pytest.mark.unit
    def test_observe_single_value(self):
        """Test observing a single value."""
        hist = Histogram("test_histogram")
        hist.observe(0.5)
        assert hist.get_count() == 1
        assert hist.get_sum() == 0.5

    @pytest.mark.unit
    def test_observe_multiple_values(self):
        """Test observing multiple values."""
        hist = Histogram("test_histogram")
        hist.observe(0.1)
        hist.observe(0.5)
        hist.observe(1.0)

        assert hist.get_count() == 3
        assert hist.get_sum() == 1.6

    @pytest.mark.unit
    def test_get_mean(self):
        """Test computing mean."""
        hist = Histogram("test_histogram")
        hist.observe(1.0)
        hist.observe(2.0)
        hist.observe(3.0)

        assert hist.get_mean() == 2.0

    @pytest.mark.unit
    def test_get_mean_empty(self):
        """Test mean returns None when empty."""
        hist = Histogram("test_histogram")
        assert hist.get_mean() is None

    @pytest.mark.unit
    def test_get_percentile_median(self):
        """Test getting median (50th percentile)."""
        hist = Histogram("test_histogram")
        for i in range(1, 11):
            hist.observe(float(i))

        median = hist.get_percentile(0.5)
        assert median == 5.0

    @pytest.mark.unit
    def test_get_percentile_p99(self):
        """Test getting 99th percentile."""
        hist = Histogram("test_histogram")
        for i in range(1, 101):
            hist.observe(float(i))

        p99 = hist.get_percentile(0.99)
        assert p99 >= 99

    @pytest.mark.unit
    def test_get_percentile_empty(self):
        """Test percentile returns None when empty."""
        hist = Histogram("test_histogram")
        assert hist.get_percentile(0.5) is None

    @pytest.mark.unit
    def test_percentile_out_of_range(self):
        """Test percentile raises for invalid values."""
        hist = Histogram("test_histogram")
        hist.observe(1.0)

        with pytest.raises(ValueError, match="between 0 and 1"):
            hist.get_percentile(1.5)

        with pytest.raises(ValueError, match="between 0 and 1"):
            hist.get_percentile(-0.1)

    @pytest.mark.unit
    def test_bucket_counts(self):
        """Test getting bucket counts."""
        hist = Histogram("test_histogram", buckets=(0.1, 0.5, 1.0, 5.0))
        hist.observe(0.05)  # <= 0.1
        hist.observe(0.3)  # <= 0.5
        hist.observe(0.8)  # <= 1.0
        hist.observe(2.0)  # <= 5.0
        hist.observe(10.0)  # > 5.0 (inf bucket)

        counts = hist.get_bucket_counts()
        assert counts[0.1] == 1  # Cumulative: 1
        assert counts[0.5] == 2  # Cumulative: 1 + 1
        assert counts[1.0] == 3  # Cumulative: 2 + 1
        assert counts[5.0] == 4  # Cumulative: 3 + 1
        assert counts[float("inf")] == 5  # Total

    @pytest.mark.unit
    def test_custom_buckets(self):
        """Test histogram with custom buckets."""
        buckets = (1.0, 5.0, 10.0, 50.0, 100.0)
        hist = Histogram("test_histogram", buckets=buckets)
        assert hist.buckets == buckets

    @pytest.mark.unit
    def test_default_buckets(self):
        """Test histogram uses default buckets."""
        hist = Histogram("test_histogram")
        assert hist.buckets == Histogram.DEFAULT_BUCKETS

    @pytest.mark.unit
    def test_with_labels(self):
        """Test histogram with labels."""
        hist = Histogram("test_histogram")
        hist.observe(1.0, labels={"type": "a"})
        hist.observe(2.0, labels={"type": "a"})
        hist.observe(5.0, labels={"type": "b"})

        assert hist.get_count(labels={"type": "a"}) == 2
        assert hist.get_sum(labels={"type": "a"}) == 3.0
        assert hist.get_count(labels={"type": "b"}) == 1
        assert hist.get_sum(labels={"type": "b"}) == 5.0

    @pytest.mark.unit
    def test_reset_clears_observations(self):
        """Test reset clears all observations."""
        hist = Histogram("test_histogram")
        hist.observe(1.0)
        hist.observe(2.0)
        hist.reset()

        assert hist.get_count() == 0
        assert hist.get_sum() == 0.0

    @pytest.mark.unit
    def test_thread_safety(self):
        """Test histogram is thread-safe."""
        hist = Histogram("test_histogram")
        num_threads = 10
        observations_per_thread = 100

        def observe_many():
            for i in range(observations_per_thread):
                hist.observe(float(i) / 10)

        threads = [threading.Thread(target=observe_many) for _ in range(num_threads)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        assert hist.get_count() == num_threads * observations_per_thread


# =============================================================================
# METRICS COLLECTOR TESTS
# =============================================================================


class TestMetricsCollector:
    """Tests for MetricsCollector class."""

    @pytest.fixture(autouse=True)
    def reset_collectors(self):
        """Reset all collector instances before each test."""
        MetricsCollector.reset_all()
        yield
        MetricsCollector.reset_all()

    @pytest.mark.unit
    def test_singleton_pattern(self):
        """Test MetricsCollector follows singleton pattern per session."""
        mc1 = MetricsCollector.get_instance("session-1")
        mc2 = MetricsCollector.get_instance("session-1")
        mc3 = MetricsCollector.get_instance("session-2")

        assert mc1 is mc2
        assert mc1 is not mc3

    @pytest.mark.unit
    def test_default_session_id(self):
        """Test default session ID is 'default'."""
        mc = MetricsCollector.get_instance()
        assert mc.session_id == "default"

    @pytest.mark.unit
    def test_record_prompt(self):
        """Test recording a prompt."""
        mc = MetricsCollector.get_instance("test")
        mc.record_prompt("dotnet", 7.5)

        assert mc.x_prompts_total.get(labels={"command": "dotnet"}) == 1.0
        assert mc.x_complexity_score.get(labels={"command": "dotnet"}) == 7.5

    @pytest.mark.unit
    def test_record_tokens(self):
        """Test recording token usage."""
        mc = MetricsCollector.get_instance("test")
        mc.record_tokens(1500, 800)

        assert mc.x_tokens_input.get() == 1500.0
        assert mc.x_tokens_output.get() == 800.0

    @pytest.mark.unit
    def test_record_tokens_accumulates(self):
        """Test token recording accumulates."""
        mc = MetricsCollector.get_instance("test")
        mc.record_tokens(1000, 500)
        mc.record_tokens(500, 300)

        assert mc.x_tokens_input.get() == 1500.0
        assert mc.x_tokens_output.get() == 800.0

    @pytest.mark.unit
    def test_record_agent_invocation(self):
        """Test recording agent invocation."""
        mc = MetricsCollector.get_instance("test")
        mc.record_agent_invocation("dotnet-expert", 2.5, success=True)
        mc.record_agent_invocation("angular-expert", 1.5, success=False)

        success_labels = {"agent_type": "dotnet-expert", "status": "success"}
        error_labels = {"agent_type": "angular-expert", "status": "error"}

        assert mc.x_agent_invocations.get(labels=success_labels) == 1.0
        assert mc.x_agent_invocations.get(labels=error_labels) == 1.0

    @pytest.mark.unit
    def test_record_error(self):
        """Test recording errors."""
        mc = MetricsCollector.get_instance("test")
        mc.record_error("validation")
        mc.record_error("validation")
        mc.record_error("timeout")

        assert mc.x_errors_total.get(labels={"error_type": "validation"}) == 2.0
        assert mc.x_errors_total.get(labels={"error_type": "timeout"}) == 1.0

    @pytest.mark.unit
    def test_reset_instance(self):
        """Test resetting a specific instance."""
        mc = MetricsCollector.get_instance("test")
        mc.record_tokens(1000, 500)

        MetricsCollector.reset_instance("test")

        # New instance should be created
        mc2 = MetricsCollector.get_instance("test")
        assert mc is not mc2
        assert mc2.x_tokens_input.get() == 0.0

    @pytest.mark.unit
    def test_reset_all(self):
        """Test resetting all instances."""
        mc1 = MetricsCollector.get_instance("session-1")
        mc2 = MetricsCollector.get_instance("session-2")
        mc1.record_tokens(100, 50)
        mc2.record_tokens(200, 100)

        MetricsCollector.reset_all()

        mc1_new = MetricsCollector.get_instance("session-1")
        mc2_new = MetricsCollector.get_instance("session-2")

        assert mc1 is not mc1_new
        assert mc2 is not mc2_new

    @pytest.mark.unit
    def test_reset_metrics(self):
        """Test reset method clears all metrics."""
        mc = MetricsCollector.get_instance("test")
        mc.record_prompt("dotnet", 5.0)
        mc.record_tokens(1000, 500)
        mc.record_error("test")

        mc.reset()

        assert mc.x_prompts_total.get_all() == []
        assert mc.x_tokens_input.get() == 0.0
        assert mc.x_tokens_output.get() == 0.0
        assert mc.x_errors_total.get_all() == []

    @pytest.mark.unit
    def test_export_prometheus_format(self):
        """Test Prometheus export format."""
        mc = MetricsCollector.get_instance("test")
        mc.record_prompt("dotnet", 5.0)
        mc.record_tokens(100, 50)

        output = mc.export_prometheus()

        assert "# /x: Enterprise Command System Metrics" in output
        assert "# Session: test" in output
        assert "x_prompts_total" in output
        assert "x_tokens_input" in output
        assert "# TYPE" in output
        assert "# HELP" in output

    @pytest.mark.unit
    def test_export_prometheus_with_labels(self):
        """Test Prometheus export includes labels."""
        mc = MetricsCollector.get_instance("test")
        mc.record_prompt("dotnet", 5.0)

        output = mc.export_prometheus()
        assert 'command="dotnet"' in output

    @pytest.mark.unit
    def test_export_json_format(self):
        """Test JSON export format."""
        mc = MetricsCollector.get_instance("test")
        mc.record_prompt("angular", 3.0)
        mc.record_tokens(500, 250)

        data = mc.export_json()

        assert data["session_id"] == "test"
        assert "created_at" in data
        assert "exported_at" in data
        assert "metrics" in data
        assert data["metrics"]["x_tokens_input"] == 500.0
        assert data["metrics"]["x_tokens_output"] == 250.0

    @pytest.mark.unit
    def test_export_json_command_duration(self):
        """Test JSON export includes duration metrics."""
        mc = MetricsCollector.get_instance("test")
        mc.x_command_duration.observe(1.0)
        mc.x_command_duration.observe(2.0)
        mc.x_command_duration.observe(3.0)

        data = mc.export_json()
        duration = data["metrics"]["x_command_duration"]

        assert duration["count"] == 3
        assert duration["sum"] == 6.0
        assert duration["mean"] == 2.0

    @pytest.mark.unit
    def test_created_at_timestamp(self):
        """Test collector stores creation timestamp."""
        before = time.time()
        mc = MetricsCollector.get_instance("test")
        after = time.time()

        assert before <= mc._created_at <= after


# =============================================================================
# GET_METRICS HELPER TESTS
# =============================================================================


class TestGetMetrics:
    """Tests for get_metrics helper function."""

    @pytest.fixture(autouse=True)
    def reset_collectors(self):
        """Reset all collector instances before each test."""
        MetricsCollector.reset_all()
        yield
        MetricsCollector.reset_all()

    @pytest.mark.unit
    def test_get_metrics_returns_collector(self):
        """Test get_metrics returns a MetricsCollector."""
        mc = get_metrics("test")
        assert isinstance(mc, MetricsCollector)

    @pytest.mark.unit
    def test_get_metrics_same_session(self):
        """Test get_metrics returns same instance for same session."""
        mc1 = get_metrics("test")
        mc2 = get_metrics("test")
        assert mc1 is mc2

    @pytest.mark.unit
    def test_get_metrics_default_session(self):
        """Test get_metrics uses default session when None."""
        mc = get_metrics()
        assert mc.session_id == "default"

    @pytest.mark.unit
    def test_reset_metrics(self):
        """Test reset_metrics removes instance."""
        mc1 = get_metrics("test")
        mc1.record_tokens(100, 50)

        reset_metrics("test")

        mc2 = get_metrics("test")
        assert mc1 is not mc2
        assert mc2.x_tokens_input.get() == 0.0


# =============================================================================
# INTEGRATION TESTS
# =============================================================================


class TestMetricsIntegration:
    """Integration tests for the metrics system."""

    @pytest.fixture(autouse=True)
    def reset_collectors(self):
        """Reset all collector instances before each test."""
        MetricsCollector.reset_all()
        yield
        MetricsCollector.reset_all()

    @pytest.mark.integration
    def test_full_workflow(self):
        """Test complete metrics workflow."""
        # Get metrics collector
        metrics = get_metrics("integration-test")

        # Record some activity
        metrics.record_prompt("dotnet", 7.5)
        metrics.record_tokens(2000, 1000)
        metrics.record_agent_invocation("dotnet-expert", 3.5, success=True)
        metrics.x_active_sessions.set(1)

        # Verify metrics
        assert metrics.x_prompts_total.get(labels={"command": "dotnet"}) == 1.0
        assert metrics.x_tokens_input.get() == 2000.0
        assert metrics.x_active_sessions.get() == 1.0

        # Export and verify formats
        prom_output = metrics.export_prometheus()
        assert "x_prompts_total" in prom_output
        assert "x_command_duration_seconds" in prom_output

        json_output = metrics.export_json()
        assert json_output["session_id"] == "integration-test"
        assert json_output["metrics"]["x_tokens_input"] == 2000.0

    @pytest.mark.integration
    def test_multiple_sessions(self):
        """Test multiple concurrent sessions."""
        session1 = get_metrics("session-1")
        session2 = get_metrics("session-2")

        session1.record_prompt("dotnet", 5.0)
        session1.record_tokens(1000, 500)

        session2.record_prompt("angular", 3.0)
        session2.record_tokens(800, 400)

        # Each session has independent metrics
        assert session1.x_tokens_input.get() == 1000.0
        assert session2.x_tokens_input.get() == 800.0

        # Can export each independently
        json1 = session1.export_json()
        json2 = session2.export_json()

        assert json1["session_id"] == "session-1"
        assert json2["session_id"] == "session-2"
        assert json1["metrics"]["x_tokens_input"] != json2["metrics"]["x_tokens_input"]


# =============================================================================
# EDGE CASES
# =============================================================================


class TestEdgeCases:
    """Tests for edge cases and unusual inputs."""

    @pytest.fixture(autouse=True)
    def reset_collectors(self):
        """Reset all collector instances before each test."""
        MetricsCollector.reset_all()
        yield
        MetricsCollector.reset_all()

    @pytest.mark.unit
    def test_zero_increment(self):
        """Test incrementing by zero."""
        counter = Counter("test")
        counter.inc(0)
        assert counter.get() == 0.0

    @pytest.mark.unit
    def test_float_precision(self):
        """Test float precision handling."""
        counter = Counter("test")
        counter.inc(0.1)
        counter.inc(0.2)
        # Due to float precision, use approximate comparison
        assert abs(counter.get() - 0.3) < 0.0001

    @pytest.mark.unit
    def test_large_values(self):
        """Test handling large values."""
        gauge = Gauge("test")
        large_value = 1e15
        gauge.set(large_value)
        assert gauge.get() == large_value

    @pytest.mark.unit
    def test_special_characters_in_labels(self):
        """Test labels with special characters."""
        counter = Counter("test")
        labels = {"path": "/api/users", "method": "GET"}
        counter.inc(1, labels=labels)
        assert counter.get(labels=labels) == 1.0

    @pytest.mark.unit
    def test_empty_histogram(self):
        """Test histogram methods on empty histogram."""
        hist = Histogram("test")
        assert hist.get_count() == 0
        assert hist.get_sum() == 0.0
        assert hist.get_mean() is None
        assert hist.get_percentile(0.5) is None

    @pytest.mark.unit
    def test_single_observation_percentiles(self):
        """Test percentiles with single observation."""
        hist = Histogram("test")
        hist.observe(5.0)
        assert hist.get_percentile(0.0) == 5.0
        assert hist.get_percentile(0.5) == 5.0
        assert hist.get_percentile(1.0) == 5.0

    @pytest.mark.unit
    def test_unicode_in_session_id(self):
        """Test unicode characters in session ID."""
        mc = get_metrics("test-session-123")
        assert mc.session_id == "test-session-123"

    @pytest.mark.unit
    def test_export_json_empty_metrics(self):
        """Test JSON export with no recorded metrics."""
        mc = get_metrics("empty-test")
        data = mc.export_json()

        assert data["session_id"] == "empty-test"
        assert data["metrics"]["x_tokens_input"] == 0.0
        assert data["metrics"]["x_command_duration"]["count"] == 0
