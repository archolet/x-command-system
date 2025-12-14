---
name: api-validator
description: |
  API endpoint'lerini ve contract'ları doğrular.
  REST API best practices kontrolü yapar.
  Request/Response model'lerini analiz eder.
  Kullanım: "API'yi kontrol et", "endpoint validation", "contract check"
allowed-tools:
  - Read
  - Grep
  - Glob
---

# API Validator Skill

## What It Does
Validates API endpoints, contracts, and REST best practices.

## When To Use
- When reviewing API implementations
- Before API deployment
- For API documentation validation
- When "api", "endpoint", "contract" keywords appear

## Validation Checks

### Endpoint Naming
- [ ] RESTful naming (nouns, not verbs)
- [ ] Consistent pluralization
- [ ] Proper HTTP method usage
- [ ] Version prefix (/api/v1/)

### Request Validation
- [ ] Input model validation
- [ ] Required field enforcement
- [ ] Type constraints
- [ ] Range validation

### Response Standards
- [ ] Consistent response envelope
- [ ] Proper HTTP status codes
- [ ] Error response format
- [ ] Pagination pattern

### Security
- [ ] Authentication required
- [ ] Authorization checks
- [ ] Rate limiting
- [ ] CORS configuration

## HTTP Status Code Guide

| Code | Usage |
|------|-------|
| 200 | Success with body |
| 201 | Resource created |
| 204 | Success no content |
| 400 | Bad request (client error) |
| 401 | Unauthorized |
| 403 | Forbidden |
| 404 | Not found |
| 409 | Conflict |
| 500 | Server error |

## Examples

### Example 1: Controller Review
Input: "ProductController'ı validate et"
Output: Endpoint analysis, status codes, validation

### Example 2: Contract Check
Input: "API contract'ı kontrol et"
Output: Request/Response model analysis

## Limitations
- Does not make HTTP requests
- Cannot test live endpoints
- Static analysis only
