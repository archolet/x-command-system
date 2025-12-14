---
name: x:dotnet
description: .NET/C# specialized development with ASP.NET Core, EF Core, Blazor expertise
aliases: [dn, net, csharp, cs]
---

# /x:dotnet Komutu

.NET/C# gelistirme icin uzmanlasmis komut.

## Kullanim

```
/x:dotnet [istek]
/x:dn [istek]
/x:net [istek]
/x:cs [istek]
```

## Yetenekler

### ASP.NET Core
- Minimal APIs ve Controllers
- Middleware gelistirme
- Dependency Injection yapilandirmasi
- Configuration ve Options pattern

### Entity Framework Core
- DbContext tasarimi
- Migration olusturma ve yonetimi
- Query optimizasyonu (Include, AsNoTracking)
- Repository pattern implementasyonu

### Blazor
- SSR ve WASM componentleri
- State management
- JS interop
- Component lifecycle

### Modern C#
- Records ve DTOs
- Pattern matching
- Nullable reference types
- Async/await patterns
- Primary constructors

### Testing
- xUnit test yazimi
- Integration testing
- Moq ile mocking
- FluentAssertions

### Security
- ASP.NET Core Identity
- JWT authentication
- Authorization policies
- Data protection

## Otomatik MCP Secimi

| Trigger | MCP |
|---------|-----|
| Karmasiklik >= 4 | Sequential |
| .csproj dosyalari | Context7 |
| API, pattern keyword'leri | Context7 |

## Ornekler

```bash
# Servis olusturma
/x:dotnet kullanici authentication servisi olustur

# EF Core migration
/x:dn Product entity'sine yeni alan ekle ve migration olustur

# API endpoint
/x:net orders icin CRUD endpoint'leri olustur

# Blazor component
/x:cs data grid componenti yaz
```

## Kod Standartlari

Bu komut kullanildiginda asagidaki standartlar otomatik uygulanir:

- **Naming**: PascalCase (public), _camelCase (private)
- **Async**: Tum I/O operasyonlari async/await
- **Nullable**: Nullable reference types aktif
- **Documentation**: Public API'lar icin XML docs
