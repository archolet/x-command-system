---
name: x
description: Enterprise command system dispatcher - routes to specialized /x:* commands
---

# /x: Enterprise Command System

Kurumsal seviyede komut sistemi. Tum /x: komutlari plan moduna girer ve onay bekler.

## Kullanilabilir Komutlar

| Komut | Aciklama | Alias'lar |
|-------|----------|-----------|
| `/x:prompt [task]` | Genel prompt engineering | p |
| `/x:dotnet [task]` | .NET/C# gelistirme | dn, net, cs |
| `/x:angular [task]` | Angular/TypeScript gelistirme | ng, ts |
| `/x:brainstorm [topic]` | Yaratici kesif ve fikirlestirme | bs, idea |
| `/x:doc [target]` | Dokumantasyon olusturma | docs, readme |
| `/x:test [target]` | Test olusturma/calistirma | t, spec |
| `/x:design [system]` | Sistem/UI tasarimi | d, arch |
| `/x:analyze [target]` | Kod/sistem analizi | a, audit |
| `/x:research [topic]` | Derin arastirma | r, investigate |

## Kullanim

```
/x:[komut] [istek - Turkce veya Ingilizce]
```

## Sistem Nasil Calisir

1. **Ceviri**: Turkce prompt'lar otomatik Ingilizce'ye cevrilir
2. **Karmasiklik Analizi**: 1-10 puan uzerinden karmasiklik hesaplanir
3. **MCP Secimi**: Prompt icerigine gore uygun MCP'ler secilir
4. **Plan Modu**: Sistem plan moduna girer
5. **Onay Bekleme**: Kullanici onaylayana kadar bekler

## Onay Komutlari

- `execute`, `go`, `proceed`, `evet` → Plani uygula
- `modify [degisiklikler]` → Plani duzenle
- `cancel`, `abort`, `iptal` → Plan modundan cik

## Bayraklar (Flags)

| Bayrak | Aciklama |
|--------|----------|
| `--seq` | Sequential MCP'yi zorunlu aktive et |
| `--c7` | Context7 MCP'yi zorunlu aktive et |
| `--magic` | Magic UI MCP'yi zorunlu aktive et |
| `--play` | Playwright MCP'yi zorunlu aktive et |
| `--think` | Standart dusunme modu |
| `--think-hard` | Derin analiz modu |
| `--ultrathink` | Maksimum analiz derinligi |

## Ornekler

```bash
# Turkce kullanim
/x:angular profil karti bileseni olustur

# Ingilizce kullanim
/x:dotnet create authentication service with JWT

# Bayrakli kullanim
/x:design sistem mimarisi analiz et --ultrathink

# Alias kullanimi
/x:ng login formu ekle
/x:dn API endpoint olustur
```
