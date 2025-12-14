# /x: Enterprise Command System - Memory Schema

> Memory hierarchy ve runtime schema dokümantasyonu

## Memory Hierarchy (5 Level)

| Level | Location | Scope | Priority | Description |
|-------|----------|-------|----------|-------------|
| 1 | Enterprise Policy | Organization-wide | Highest | Kurumsal politikalar ve kısıtlamalar |
| 2 | User Memory (`~/.claude/`) | All projects | High | Kullanıcı tercihleri ve global ayarlar |
| 3 | Project Memory (`./.claude/`) | Current project | Medium | Proje-specific konfigürasyon |
| 4 | Project Rules (`./.claude/rules/`) | Path-specific | Medium-Low | Path-based kurallar |
| 5 | Project Local (`./CLAUDE.local.md`) | Personal overrides | Lowest | Kişisel override'lar (git-ignored) |

### Hierarchy Resolution

```
Enterprise Policy (L1)
    ↓ override
User Memory (L2)
    ↓ override
Project Memory (L3)
    ↓ override
Project Rules (L4)
    ↓ override
Project Local (L5)
```

**Kural**: Düşük seviye, yüksek seviyeyi override eder (L5 > L4 > L3 > L2 > L1).

---

## Runtime Memory Categories

| Memory Type | Purpose | Lifetime | Scope |
|-------------|---------|----------|-------|
| `x_session_{id}` | Session tracking | Session | Current session context |
| `x_tasks_{id}` | Task hierarchy | Session | TodoWrite integration |
| `x_shared_{id}` | Cross-agent context | Session | Agent communication |
| `x_tests_{id}` | Test results | Session | Phase 4 validation |
| `x_outcome_{id}` | Final outcomes | Persistent | Session completion summary |
| `x_learnings` | Pattern learning | Persistent | Cross-session patterns |

### Memory Key Conventions

```yaml
session_memory:
  pattern: "x_session_{session_id}"
  example: "x_session_abc123"
  content: "Session metadata, start time, current phase"

task_memory:
  pattern: "x_tasks_{session_id}"
  example: "x_tasks_abc123"
  content: "Active TodoWrite items, completion status"

shared_memory:
  pattern: "x_shared_{session_id}"
  example: "x_shared_abc123"
  content: "API contracts, decisions, cross-agent data"

test_memory:
  pattern: "x_tests_{session_id}"
  example: "x_tests_abc123"
  content: "Test execution results, coverage metrics"

outcome_memory:
  pattern: "x_outcome_{session_id}"
  example: "x_outcome_abc123"
  content: "Final session outcomes, files changed"

learning_memory:
  pattern: "x_learnings"
  example: "x_learnings"
  content: "Persistent pattern learning across all sessions"
```

---

## Learning Schema

### Learning Entry Format

```json
{
  "id": "learn_a1b2c3d4",
  "type": "development_pattern",
  "timestamp": "2025-01-15T10:30:00Z",
  "domain": "backend",
  "file_type": "service",
  "pattern_name": "repository_pattern",
  "frequency": 5,
  "last_applied": "2025-01-15T10:30:00Z",
  "recommendation": "Consider using repository pattern for data access",
  "context": {
    "command": "dotnet",
    "files_affected": ["Services/*.cs"],
    "success_rate": 0.95
  }
}
```

### Field Definitions

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `id` | string | Yes | Unique identifier (`learn_{uuid8}`) |
| `type` | enum | Yes | `development_pattern`, `error_pattern`, `optimization` |
| `timestamp` | ISO8601 | Yes | Creation timestamp |
| `domain` | enum | Yes | `backend`, `frontend`, `fullstack`, `testing`, `devops` |
| `file_type` | enum | Yes | `service`, `entity`, `component`, `template`, `style`, `unknown` |
| `pattern_name` | string | Yes | Descriptive pattern identifier |
| `frequency` | int | Yes | Application count (incremented on reuse) |
| `last_applied` | ISO8601 | Yes | Last usage timestamp |
| `recommendation` | string | Yes | Actionable suggestion text |
| `context` | object | No | Additional metadata |

### Domain Detection Rules

```yaml
backend:
  indicators:
    - ".cs", ".razor", "controllers/", "services/"
    - "Program.cs", "Startup.cs", "*.csproj"
  primary_agent: "dotnet-expert"

frontend:
  indicators:
    - ".ts", ".component", "angular", ".tsx", ".jsx"
    - "angular.json", "package.json"
  primary_agent: "angular-expert"

fullstack:
  indicators:
    - Both backend AND frontend indicators
    - API contract files
  primary_agent: "fullstack-coordinator"

testing:
  indicators:
    - "test", "spec", ".test.", ".spec."
    - "tests/", "__tests__/", "e2e/"
  primary_agent: "test-orchestrator"

devops:
  indicators:
    - "docker", "ci", "deploy", ".yml", ".yaml"
    - "Dockerfile", ".github/", "azure-pipelines"
  primary_agent: "devops-architect"
```

### File Type Detection Rules

```yaml
service:
  patterns: ["*service*", "*Service*"]
  example: "UserService.cs", "auth.service.ts"

entity:
  patterns: ["*entity*", "*model*", "*Entity*", "*Model*"]
  example: "User.cs", "user.model.ts"

component:
  patterns: ["*component*", "*.component.*"]
  example: "user-card.component.ts"

template:
  patterns: ["*.html", "*template*"]
  example: "user-card.component.html"

style:
  patterns: ["*.css", "*.scss", "*style*"]
  example: "user-card.component.scss"

unknown:
  default: true
  when: "No pattern matches"
```

---

## Learnings File Structure

### File Location

```
~/.claude/data/.x_learnings.json
```

### Initial Structure

```json
{
  "version": "1.0",
  "created_at": "2025-01-15T00:00:00Z",
  "last_updated": "2025-01-15T00:00:00Z",
  "learnings": []
}
```

### With Data Example

```json
{
  "version": "1.0",
  "created_at": "2025-01-15T00:00:00Z",
  "last_updated": "2025-01-15T12:30:00Z",
  "learnings": [
    {
      "id": "learn_a1b2c3d4",
      "type": "development_pattern",
      "timestamp": "2025-01-15T10:30:00Z",
      "domain": "backend",
      "file_type": "service",
      "pattern_name": "repository_pattern",
      "frequency": 5,
      "last_applied": "2025-01-15T12:30:00Z",
      "recommendation": "Consider using repository pattern for data access",
      "context": {
        "command": "dotnet",
        "files_affected": ["Services/*.cs"],
        "success_rate": 0.95
      }
    },
    {
      "id": "learn_e5f6g7h8",
      "type": "development_pattern",
      "timestamp": "2025-01-15T11:00:00Z",
      "domain": "frontend",
      "file_type": "component",
      "pattern_name": "standalone_component",
      "frequency": 3,
      "last_applied": "2025-01-15T11:45:00Z",
      "recommendation": "Use standalone components with signals for state",
      "context": {
        "command": "angular",
        "files_affected": ["*.component.ts"],
        "success_rate": 1.0
      }
    }
  ]
}
```

---

## Serena MCP Integration

### Export Format

```python
def export_for_serena(self) -> Dict[str, Any]:
    """Export learning data for Serena MCP."""
    return {
        "type": "x_learnings",
        "version": "1.0",
        "memories": {
            key: {
                "value": value,
                "timestamp": datetime.now().isoformat()
            }
            for key, value in self._load_learnings().items()
        }
    }
```

### Import Format

```python
def import_from_serena(self, serena_data: Dict[str, Any]) -> int:
    """Import learning data from Serena MCP."""
    if serena_data.get("type") != "x_learnings":
        raise ValueError("Invalid Serena data type")

    imported = 0
    for key, memory in serena_data.get("memories", {}).items():
        if key == "learnings":
            for learning in memory.get("value", []):
                self.record_learning(**learning)
                imported += 1
    return imported
```

---

## API Reference

### LearningManager Methods

| Method | Parameters | Returns | Description |
|--------|------------|---------|-------------|
| `record_learning` | domain, file_type, pattern_name, recommendation, context?, learning_type? | str (id) | Record or increment learning |
| `get_recommendations` | domain?, file_type?, min_frequency? | List[Dict] | Get filtered recommendations |
| `extract_patterns` | session_memories | List[Dict] | Extract patterns from session |
| `aggregate_session_learnings` | session_id, memory_manager | int | Aggregate session learnings |
| `get_statistics` | - | Dict | Get learning statistics |

### Usage Examples

```python
from scripts.lib.x_session_manager import get_learning_manager

# Get singleton instance
lm = get_learning_manager()

# Record a learning
learning_id = lm.record_learning(
    domain="backend",
    file_type="service",
    pattern_name="repository_pattern",
    recommendation="Use repository pattern for data access"
)

# Get recommendations
recs = lm.get_recommendations(domain="backend", min_frequency=2)

# Get statistics
stats = lm.get_statistics()
print(f"Total learnings: {stats['total_learnings']}")
print(f"Domains: {stats['domains']}")
```

---

## Best Practices

### 1. Pattern Recording

- Record patterns with **specific, actionable recommendations**
- Use consistent domain and file_type values
- Include relevant context (command, files_affected)

### 2. Recommendation Retrieval

- Filter by domain for relevant suggestions
- Set appropriate `min_frequency` threshold (default: 2)
- Sort by frequency for prioritization

### 3. Session Aggregation

- Call `aggregate_session_learnings()` at session end
- Use SessionEnd hook for automatic aggregation
- Review statistics periodically

### 4. Data Hygiene

- Periodically clean low-frequency entries
- Archive old learnings (>90 days unused)
- Validate data integrity on load
