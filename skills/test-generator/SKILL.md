---
name: test-generator
description: |
  Test dosyaları oluşturur ve test stratejisi önerir.
  xUnit (C#) ve Jasmine/Jest (TS) için test pattern'leri uygular.
  Unit, integration ve E2E test önerileri sunar.
  Kullanım: "test yaz", "test oluştur", "coverage artır"
allowed-tools:
  - Read
  - Grep
  - Glob
  - Write
---

# Test Generator Skill

## What It Does
Generates test files following project conventions and best practices.

## When To Use
- When asked to write tests
- When "test", "spec", "coverage" keywords appear
- After implementing new features
- For TDD workflows

## Test Patterns

### C# / xUnit
```csharp
[Fact]
public void MethodName_Scenario_ExpectedBehavior()
{
    // Arrange

    // Act

    // Assert
}
```

### TypeScript / Jasmine
```typescript
describe('ComponentName', () => {
  describe('methodName', () => {
    it('should expected behavior when scenario', () => {
      // Arrange

      // Act

      // Assert
    });
  });
});
```

## Test Types

### Unit Tests
- Isolated component testing
- Mock dependencies
- Fast execution
- High coverage target (>80%)

### Integration Tests
- Component interactions
- Real or fake dependencies
- Database testing with TestContainers

### E2E Tests
- Full user flows
- Browser automation (Playwright)
- Visual regression

## Examples

### Example 1: Service Test
Input: "UserService için test yaz"
Output: Unit tests with mocked dependencies

### Example 2: Component Test
Input: "LoginComponent'i test et"
Output: Component tests with TestBed

## Limitations
- Cannot execute tests
- Follows existing project patterns
- Requires Read access to understand code
