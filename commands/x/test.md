---
name: x:test
description: Test generation and execution - unit tests, integration tests, E2E tests
aliases: [t, spec, unittest]
---

# /x:test Komutu

Test olusturma ve calistirma komutu. Unit, integration ve E2E testleri.

## Kullanim

```
/x:test [hedef]
/x:t [hedef]
/x:spec [hedef]
```

## Test Turleri

### Unit Tests
- Izole fonksiyon testleri
- Mock'lama stratejileri
- Edge case coverage

### Integration Tests
- Servis entegrasyonu
- Database testleri
- API testleri

### E2E Tests
- Kullanici akis testleri
- Browser automation
- Visual regression

## Framework Destegi

### .NET
- xUnit
- NUnit
- MSTest
- FluentAssertions
- Moq

### Angular/TypeScript
- Jasmine/Jest
- Karma
- Spectator
- Playwright

## Otomatik MCP Secimi

| Trigger | MCP |
|---------|-----|
| e2e, browser keyword'leri | Playwright |
| test, spec keyword'leri | Sequential |
| Karmasiklik >= 4 | Sequential |

## Ornekler

```bash
# Unit test olusturma
/x:test UserService icin unit testler yaz

# Integration test
/x:t orders API icin integration test

# E2E test
/x:spec login akisi icin e2e test yaz --play

# Coverage analizi
/x:test coverage raporu olustur
```

## Test Standartlari

### Naming Convention
```
MethodName_Scenario_ExpectedBehavior
```

### AAA Pattern
```csharp
// Arrange
var service = new UserService();

// Act
var result = service.GetUser(1);

// Assert
result.Should().NotBeNull();
```

### Test Categories
- `[Fact]` - Bagimsiz test
- `[Theory]` - Parametreli test
- `[Integration]` - Entegrasyon testi
- `[E2E]` - End-to-end test

## Cikti

Test komutu calistiktan sonra:
1. Test dosyalari olusturulur
2. Testler calistirilir
3. Coverage raporu gosterilir
4. Basarisiz testler icin fix onerileri
