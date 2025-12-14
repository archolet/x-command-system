---
name: doc-generator
description: |
  Kod için dokümantasyon oluşturur.
  XML docs (C#), JSDoc (TS), ve markdown README'ler yazar.
  API dokümantasyonu ve kullanım örnekleri üretir.
  Kullanım: "dokümantasyon yaz", "document this", "readme oluştur"
allowed-tools:
  - Read
  - Grep
  - Glob
  - Write
---

# Documentation Generator Skill

## What It Does
Generates documentation for code, APIs, and projects.

## When To Use
- When asked to document code
- Before releases for README updates
- For API documentation
- When "doc", "document", "readme" keywords appear

## Documentation Types

### C# XML Documentation
```csharp
/// <summary>
/// Brief description of what it does.
/// </summary>
/// <param name="paramName">Parameter description.</param>
/// <returns>What the method returns.</returns>
/// <exception cref="ExceptionType">When this is thrown.</exception>
/// <example>
/// <code>
/// var result = Method(param);
/// </code>
/// </example>
```

### TypeScript JSDoc
```typescript
/**
 * Brief description of what it does.
 * @param paramName - Parameter description.
 * @returns What the method returns.
 * @throws {ErrorType} When this is thrown.
 * @example
 * ```typescript
 * const result = method(param);
 * ```
 */
```

### README Structure
```markdown
# Project Name

Brief description.

## Features
- Feature 1
- Feature 2

## Installation
Steps to install.

## Usage
Code examples.

## API Reference
Endpoint documentation.

## Contributing
How to contribute.

## License
License info.
```

## Examples

### Example 1: Class Documentation
Input: "UserService'i dokümante et"
Output: XML docs for all public members

### Example 2: README Generation
Input: "Proje için README yaz"
Output: Structured README.md

## Limitations
- Cannot verify documentation accuracy
- Follows existing code patterns
- May require manual refinement
