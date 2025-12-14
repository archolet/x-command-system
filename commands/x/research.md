---
name: x:research
description: Deep research and investigation - multi-source research, technology evaluation, best practices
aliases: [r, investigate, search]
---

# /x:research Komutu

Derin arastirma ve sorusturma komutu. Cok kaynakli arastirma, teknoloji degerlendirme ve best practice kesfi.

## Kullanim

```
/x:research [konu]
/x:r [konu]
/x:investigate [konu]
```

## Arastirma Turleri

### Technology Evaluation
- Framework/library karsilastirmasi
- Stack secim analizi
- Migration feasibility

### Best Practices
- Industry standards
- Pattern research
- Reference implementations

### Problem Investigation
- Root cause analysis
- Bug investigation
- Performance profiling

### Market Research
- Competitor analysis
- Trend research
- Solution landscape

## Otomatik MCP Secimi

| Trigger | MCP |
|---------|-----|
| research, investigate | Sequential |
| documentation keyword'leri | Context7 |
| Karmasiklik >= 5 | Sequential |
| pattern, best practice | Context7 |

## Arastirma Sureci

```
1. Plan Olustur
   └── Arastirma sorulari tanimla

2. Kaynak Topla
   └── Context7, WebSearch, etc.

3. Analiz Et
   └── Sequential thinking

4. Sentezle
   └── Findings'leri birlestir

5. Raporla
   └── Structured output
```

## Ornekler

```bash
# Teknoloji degerlendirme
/x:research state management icin en iyi Angular cozumu

# Best practice
/x:r JWT refresh token best practices

# Problem investigation
/x:investigate neden bu query yavas

# Karsilastirma
/x:research SignalR vs WebSockets karsilastir
```

## Cikti Formati

### Research Report
```markdown
## Arastirma: [Konu]

### Executive Summary
[1-2 paragraf ozet]

### Bulgular

#### Kaynak 1: [Isim]
- Key insights
- Relevance

#### Kaynak 2: [Isim]
- Key insights
- Relevance

### Analiz

#### Artilari
- Pro 1
- Pro 2

#### Eksileri
- Con 1
- Con 2

### Karsilastirma Tablosu
| Kriter | Secenek A | Secenek B |
|--------|-----------|-----------|
| X      | ...       | ...       |

### Oneri
[Evidence-based recommendation]

### Sonraki Adimlar
1. [Aksiyon 1]
2. [Aksiyon 2]

### Kaynaklar
- [Source 1](url)
- [Source 2](url)
```

## Arastirma Prensipleri

1. **Cok Kaynakli**: Tek kaynaga guvenme
2. **Dogrulanmis**: Bilgileri dogrula
3. **Guncel**: Publication date'e dikkat
4. **Tarafsiz**: Tum perspektifleri degerlendir
5. **Aksiyonlu**: Pratik oneriler sun

## Max Hops

Karmasik arastirmalar icin maksimum 5 hop (derinlik) desteklenir:
- Hop 1: Ilk arama
- Hop 2: Derinlesme
- Hop 3: Dogrulama
- Hop 4: Karsilastirma
- Hop 5: Sentez
