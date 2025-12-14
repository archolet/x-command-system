---
name: x:doc
description: Documentation generation - README, API docs, inline comments, technical specs
aliases: [docs, readme, document]
---

# /x:doc Komutu

Dokumantasyon olusturma komutu. README, API docs, inline comments ve teknik spec'ler.

## Kullanim

```
/x:doc [hedef]
/x:docs [hedef]
/x:readme [hedef]
```

## Dokumantasyon Turleri

### README
- Proje tanitimi
- Kurulum talimatlari
- Kullanim ornekleri
- Katki rehberi

### API Documentation
- Endpoint tanimlari
- Request/Response ornekleri
- Authentication bilgileri
- Error kodlari

### Code Comments
- JSDoc/TSDoc
- XML Documentation (C#)
- Inline aciklamalar

### Technical Specs
- Mimari dokumantasyonu
- Tasarim kararlari
- Veri akis diyagramlari

## Otomatik MCP Secimi

| Trigger | MCP |
|---------|-----|
| API, swagger keyword'leri | Context7 |
| Pattern, best practice | Context7 |

## Ornekler

```bash
# README olusturma
/x:doc bu proje icin README yaz

# API dokumantasyonu
/x:docs orders API endpoint'lerini dokumante et

# Kod yorumlari
/x:doc AuthService sinifina JSDoc ekle

# Teknik spec
/x:readme authentication akisi icin teknik dokuman yaz
```

## Cikti Standartlari

### README Template
```markdown
# Proje Adi

## Tanitim
[Kisa aciklama]

## Ozellikler
- Ozellik 1
- Ozellik 2

## Kurulum
[Adimlar]

## Kullanim
[Ornekler]

## Katki
[Rehber]

## Lisans
[Lisans bilgisi]
```

### API Doc Template
```markdown
## Endpoint Adi

**URL**: `/api/v1/resource`
**Method**: `GET|POST|PUT|DELETE`

### Request
[Body/params]

### Response
[Success/error responses]

### Ornek
[curl/code ornegi]
```
