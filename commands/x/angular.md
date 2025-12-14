---
name: x:angular
description: Angular/TypeScript frontend development with modern patterns and best practices
aliases: [ng, ts]
---

# /x:angular Komutu

Angular/TypeScript frontend gelistirme icin uzmanlasmis komut.

## Kullanim

```
/x:angular [istek]
/x:ng [istek]
/x:ts [istek]
```

## Yetenekler

### Component Development
- Standalone components (NgModule yerine)
- OnPush change detection
- Input/Output signals
- Content projection

### Control Flow
- @if/@else (ngIf yerine)
- @for with track (@empty dahil)
- @switch/@case
- @defer for lazy loading

### Signals
- signal() for reactive state
- computed() for derived values
- effect() for side effects
- toSignal() for observable conversion

### State Management
- Component-level signals
- Service-based state
- NgRx SignalStore (karmasik state)

### RxJS
- Pipe composition
- switchMap, mergeMap, concatMap
- Error handling (catchError)
- takeUntilDestroyed()

### Forms
- Reactive Forms
- Template-driven forms
- Validation strategies
- Custom validators

### Routing
- Lazy loading
- Route guards
- Resolvers
- Route parameters

## Otomatik MCP Secimi

| Trigger | MCP |
|---------|-----|
| angular.json varsa | Context7 |
| component, ui keyword'leri | Magic |
| test, e2e keyword'leri | Playwright |

## Ornekler

```bash
# Component olusturma
/x:angular profil karti bileseni olustur

# Form gelistirme
/x:ng kayit formu ile validation ekle

# State management
/x:ts kullanici state'i icin signal-based servis yaz

# E2E test
/x:angular login akisi icin e2e test yaz --play
```

## Kod Standartlari

Bu komut kullanildiginda asagidaki standartlar otomatik uygulanir:

- **Components**: Standalone, OnPush change detection
- **Control Flow**: @if/@for/@switch (eski directive'ler yerine)
- **State**: Signals (BehaviorSubject yerine)
- **Styling**: Tailwind CSS veya component-scoped SCSS
- **Accessibility**: ARIA attributes, semantic HTML
