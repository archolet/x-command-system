---
name: code-review
description: |
  Kod kalitesi ve best practices kontrolü yapar.
  C#, TypeScript, Angular dosyalarını analiz eder.
  SOLID prensipleri, naming conventions, code smells tespit eder.
  Kullanım: "bu kodu review et", "code quality kontrol", "review"
allowed-tools:
  - Read
  - Grep
  - Glob
---

# Code Review Skill

## What It Does
Analyzes code files for quality issues, best practices violations, and potential improvements.

## When To Use
- Before PR/commit review
- When asked to review code quality
- For code audit and analysis
- When "review", "kalite", "quality" keywords appear

## Analysis Checklist

### Naming Conventions
- [ ] Classes: PascalCase
- [ ] Interfaces: IPascalCase (C#) or PascalCase (TS)
- [ ] Methods: PascalCase (C#) or camelCase (TS)
- [ ] Private fields: _camelCase
- [ ] Constants: UPPER_SNAKE_CASE

### SOLID Principles
- [ ] Single Responsibility
- [ ] Open/Closed
- [ ] Liskov Substitution
- [ ] Interface Segregation
- [ ] Dependency Inversion

### Code Smells
- [ ] Long methods (>30 lines)
- [ ] Deep nesting (>3 levels)
- [ ] Magic numbers/strings
- [ ] Duplicate code
- [ ] God classes

### Security Checks
- [ ] No hardcoded credentials
- [ ] Input validation
- [ ] Proper error handling
- [ ] No sensitive data in logs

## Examples

### Example 1: C# Service Review
Input: "Bu AuthService'i review et"
Output: Naming, error handling, security, SOLID analysis

### Example 2: Angular Component
Input: "Component'in kalitesine bak"
Output: Template complexity, change detection, signal usage

## Limitations
- Does not execute or test code
- Cannot modify files (read-only)
- Focuses on static analysis only
