---
name: x:prompt
description: General prompt engineering for any task - versatile command for all types of requests
aliases: [p]
---

# /x:prompt Komutu

Genel amacli prompt engineering komutu. Her turlu gorev icin kullanilabilir.

## Kullanim

```
/x:prompt [istek]
/x:p [istek]
```

## Ne Zaman Kullanilmali

- Belirli bir domain'e uymayan genel gorevler
- Karma/multi-domain gorevler
- Acik uclu istekler
- Hizli prototipleme

## Otomatik Ozellikler

- **Varsayilan MCP**: Sequential (karmasik gorevler icin)
- **Karmasiklik Tabani**: 3/10
- **Plan Modu**: Her zaman aktif

## Ornekler

```bash
# Genel kod incelemesi
/x:prompt bu projedeki kod kalitesini degerlendir

# Karma gorev
/x:prompt frontend ve backend arasindaki API kontratini incele

# Acik uclu istek
/x:p performans iyilestirmeleri oner
```

## Agent Atamasi

Bu komut genel amacli oldugu icin, Claude otomatik olarak en uygun agent'i secer:
- Kod ile ilgili → dotnet-expert veya angular-expert
- Analiz ile ilgili → root-cause-analyst
- Tasarim ile ilgili → system-architect
