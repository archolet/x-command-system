---
name: x:analyze
description: Code and system analysis - audits, reviews, performance analysis, security checks
aliases: [a, audit, review]
---

# /x:analyze Komutu

Kod ve sistem analizi komutu. Audit, review, performans analizi ve guvenlik kontrolleri.

## Kullanim

```
/x:analyze [hedef]
/x:a [hedef]
/x:audit [hedef]
/x:review [hedef]
```

## Analiz Turleri

### Code Quality
- Code smells
- Complexity metrics
- Duplication detection
- Best practice violations

### Performance
- Bottleneck identification
- Memory usage
- Query optimization
- Load analysis

### Security
- Vulnerability scanning
- Dependency audit
- OWASP compliance
- Authentication review

### Architecture
- Dependency analysis
- Coupling/cohesion
- Pattern compliance
- Technical debt

## Otomatik MCP Secimi

| Trigger | MCP |
|---------|-----|
| analyze, audit keyword'leri | Sequential |
| debug, investigate | Sequential |
| Karmasiklik >= 4 | Sequential |
| security keyword'leri | Sequential |

## Ornekler

```bash
# Kod kalitesi
/x:analyze bu moduldeki kod kalitesini degerlendir

# Performans analizi
/x:a database query'lerinin performansini incele

# Guvenlik auditi
/x:audit authentication akisinin guvenligini kontrol et

# Mimari review
/x:review servis mimarisini incele
```

## Analiz Ciktisi

### Rapor Formati
```markdown
## Analiz Raporu

### Ozet
- Toplam sorun: X
- Kritik: Y
- Uyari: Z

### Bulgular

#### [Kritik] Sorun Basligi
- **Konum**: dosya.ts:42
- **Aciklama**: Sorunun detayi
- **Etki**: Potansiyel sonuclar
- **Oneri**: Cozum onerisi

### Metrikler
- Complexity: X
- Duplication: Y%
- Coverage: Z%

### Aksiyon Plani
1. [Yuksek] Ilk yapilmasi gereken
2. [Orta] Ikinci oncelik
3. [Dusuk] Gelecek iyilestirmeler
```

## Severity Levels

| Level | Aciklama | Aksiyon |
|-------|----------|---------|
| Critical | Uretimi etkiler | Hemen duzelt |
| High | Onemli sorun | Sprint icinde |
| Medium | Iyilestirme | Planla |
| Low | Oneri | Firsatta |

## Analiz Prensipleri

1. **Kanitli**: Her bulgu dogrulanabilir olmali
2. **Olculebilir**: Mumkun oldugunda metrik kullan
3. **Oncelikli**: Severity'ye gore sirala
4. **Aksiyonlu**: Her bulgu icin oneri sun
5. **Kok Neden**: Sadece semptom degil, kok nedeni bul
