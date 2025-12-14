---
name: x:design
description: System and UI design - architecture, components, data flow, API contracts
aliases: [d, arch, architecture]
---

# /x:design Komutu

Sistem ve UI tasarimi komutu. Mimari, component tasarimi, veri akisi ve API kontratlar.

## Kullanim

```
/x:design [hedef]
/x:d [hedef]
/x:arch [hedef]
```

## Tasarim Alanlari

### System Architecture
- Microservices vs Monolith
- Layer architecture
- Domain-Driven Design
- Event-driven patterns

### API Design
- RESTful conventions
- GraphQL schemas
- gRPC definitions
- API versioning

### Database Design
- Entity relationships
- Normalization
- Indexing strategies
- Migration planning

### UI/UX Design
- Component hierarchy
- State management
- User flows
- Responsive design

### Security Design
- Authentication flows
- Authorization models
- Data protection
- Threat modeling

## Otomatik MCP Secimi

| Trigger | MCP |
|---------|-----|
| architecture keyword'leri | Sequential |
| component, ui keyword'leri | Magic |
| Karmasiklik >= 5 | Sequential |
| Pattern, design keyword'leri | Context7 |

## Ornekler

```bash
# Sistem mimarisi
/x:design microservices mimarisi tasarla

# API kontrati
/x:arch orders API icin kontrat tasarla

# Database tasarimi
/x:d urun katalogu icin entity relationship

# UI component tasarimi
/x:design dashboard icin component hierarchy --magic
```

## Cikti Formati

Design komutu sunlari uretir:

### Architecture Document
```markdown
## Sistem Adi

### Genel Bakis
[Mimari ozeti]

### Componentler
[Component listesi ve sorumluluklar]

### Veri Akisi
[Data flow aciklamasi]

### Teknoloji Secimi
[Stack ve araclar]

### Trade-offs
[Kararlar ve gerekceleri]

### Implementasyon Plani
[Adimlar ve oncelikler]
```

### Diagrams (metin tabanli)
```
[Client] --> [API Gateway] --> [Services]
                                   |
                              [Database]
```

## Tasarim Prensipleri

1. **Basitlik**: En basit cozumu tercih et
2. **Olceklenebilirlik**: Gelecek buyumeyi dusun
3. **Bakilabilirlik**: Kolay degisiklik yapilabilir olmali
4. **Guvenlik**: Bastan tasarla, sonradan ekleme
5. **Test Edilebilirlik**: Test yazilabilir tasarim
