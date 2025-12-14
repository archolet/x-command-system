---
name: x:brainstorm
description: Creative exploration and ideation - collaborative discovery for vague requirements
aliases: [bs, idea, explore]
---

# /x:brainstorm Komutu

Yaratici kesif ve fikirlestirme komutu. Belirsiz gereksinimleri netlestirmek icin isbirligi modu.

## Kullanim

```
/x:brainstorm [konu]
/x:bs [konu]
/x:idea [konu]
```

## Ne Zaman Kullanilmali

- Belirsiz proje fikirleri
- Gereksinim kesfi gerektiren durumlar
- Alternatif cozumleri kesfetmek
- Tasarim kararlari oncesi
- "Ne yapmaliyim?" sorulari

## Calisma Modu

Bu komut **Socratic Dialogue** modunda calisir:

1. **Soru Sorma**: Probing questions ile gereksinimleri ortaya cikarir
2. **Varsayimlardan Kacinma**: Kullanici yonlendirir
3. **Isbirligi**: Kesif ortagi olarak calisir
4. **Brief Olusturma**: Sonunda yapilandirilmis gereksinim belgesi

## Otomatik Ozellikler

- **Varsayilan MCP**: Sequential (dusunme icin)
- **Karmasiklik Tabani**: 2/10 (esnek)
- **Mod**: Collaborative

## Soru Kategorileri

### Problem Alani
- Bu ne problemi cozuyor?
- Hedef kullanicilar kim?
- Mevcut cozumler neler?

### Teknik Kisitlar
- Teknoloji stack tercihi?
- Entegrasyon gereksinimleri?
- Performans beklentileri?

### Is Gereksinimleri
- Timeline nedir?
- Oncelikler neler?
- Basari kriterleri neler?

## Ornekler

```bash
# Belirsiz fikir
/x:brainstorm bir web uygulamasi yapmak istiyorum

# Tasarim kesfetme
/x:bs authentication sistemi nasil olmali

# Alternatif arama
/x:idea state management icin en iyi yaklasim ne

# Gereksinim netlestirme
/x:explore bu ozellik nasil calismali
```

## Cikti Formati

Brainstorm sonunda sunlar olusturulur:

1. **Kesfedilen Gereksinimler**: Yapilandirilmis liste
2. **Belirsizlikler**: Hala netlesmemis noktalar
3. **Onerilen Sonraki Adimlar**: Aksiyon plani
4. **Gereksinim Belgesi**: Implementasyon icin hazir brief
