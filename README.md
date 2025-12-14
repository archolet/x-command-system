# /x: Enterprise Command System

Kurumsal seviyede Claude Code komut sistemi. Turkce prompt destegi, otomatik plan modu ve dinamik MCP secimi.

## Ozellikler

- **Turkce Destek**: Turkce prompt'lar otomatik Ingilizce'ye cevrilir
- **Plan Modu**: Tum /x: komutlari otomatik plan moduna girer
- **MCP Auto-Selection**: Prompt icerigine gore uygun MCP'ler secilir
- **Karmasiklik Analizi**: 1-10 puan uzerinden karmasiklik hesaplanir
- **Modular Architecture**: YAML-driven konfigurasyonlarla esnek yapi

## Kurulum

### Gereksinimler

- Python 3.8+
- PyYAML (`pip install pyyaml`)
- Claude Code CLI

### Kurulum Adimlari

```bash
# 1. Repository'yi klonla veya indir
git clone https://github.com/user/x-command-system.git
cd x-command-system

# 2. Kurulum scriptini calistir
./install.sh
```

### Kaldirma

```bash
./uninstall.sh
```

## Kullanim

### Temel Komutlar

| Komut | Aciklama | Alias |
|-------|----------|-------|
| `/x:prompt` | Genel prompt engineering | p |
| `/x:dotnet` | .NET/C# gelistirme | dn, net, cs |
| `/x:angular` | Angular/TypeScript gelistirme | ng, ts |
| `/x:brainstorm` | Yaratici kesif | bs, idea |
| `/x:doc` | Dokumantasyon | docs, readme |
| `/x:test` | Test olusturma | t, spec |
| `/x:design` | Sistem/UI tasarimi | d, arch |
| `/x:analyze` | Kod analizi | a, audit |
| `/x:research` | Derin arastirma | r, investigate |

### Ornek Kullanim

```bash
# Turkce kullanim
/x:angular profil karti bileseni olustur

# Ingilizce kullanim
/x:dotnet create authentication service with JWT

# Bayrakli kullanim
/x:design sistem mimarisi analiz et --ultrathink
```

### Plan Modu Onay Komutlari

Sistem plan moduna girdikten sonra:

- `execute`, `go`, `proceed`, `evet` → Plani uygula
- `modify [degisiklikler]` → Plani duzenle
- `cancel`, `abort`, `iptal` → Plan modundan cik

### Bayraklar

| Bayrak | Aciklama |
|--------|----------|
| `--seq` | Sequential MCP'yi zorunlu aktive et |
| `--c7` | Context7 MCP'yi zorunlu aktive et |
| `--magic` | Magic UI MCP'yi zorunlu aktive et |
| `--play` | Playwright MCP'yi zorunlu aktive et |
| `--think` | Standart dusunme modu |
| `--think-hard` | Derin analiz modu |
| `--ultrathink` | Maksimum analiz derinligi |

## Mimari

### Dizin Yapisi

```
~/.claude/
├── commands/x/          # Slash command dosyalari
│   ├── x.md            # Ana dispatcher
│   ├── prompt.md       # /x:prompt komutu
│   ├── dotnet.md       # /x:dotnet komutu
│   └── ...
├── scripts/x/           # Python modulleri
│   ├── x_prompt_router.py      # Ana router (entry point)
│   ├── x_translator.py         # TR → EN ceviri
│   ├── x_complexity_analyzer.py # Karmasiklik analizi
│   ├── x_mcp_selector.py       # MCP secimi
│   ├── x_prompt_generator.py   # Prompt olusturma
│   └── x_plan_trigger.py       # Plan modu ciktisi
├── config/x/            # YAML konfigurasyonlar
│   ├── commands.yaml   # Komut registry
│   ├── mcp_selection.yaml # MCP kurallari
│   ├── complexity.yaml # Karmasiklik faktorleri
│   └── translation.yaml # Ceviri sozlugu
└── hooks/               # Shell hook'lari
    ├── x-prompt-interceptor.sh # UserPromptSubmit
    ├── x-code-validator.sh     # PreToolUse
    ├── x-auto-format.sh        # PostToolUse
    └── x-session-manager.sh    # Session lifecycle
```

### Pipeline Akisi

```
User Prompt
    │
    ▼
┌─────────────────────────────┐
│  1. Parse /x:command        │
└─────────────────────────────┘
    │
    ▼
┌─────────────────────────────┐
│  2. Translate TR → EN       │
│     (x_translator.py)       │
└─────────────────────────────┘
    │
    ▼
┌─────────────────────────────┐
│  3. Analyze Complexity      │
│     (x_complexity_analyzer) │
│     Score: 1-10             │
└─────────────────────────────┘
    │
    ▼
┌─────────────────────────────┐
│  4. Select MCPs             │
│     (x_mcp_selector.py)     │
│     sequential, context7... │
└─────────────────────────────┘
    │
    ▼
┌─────────────────────────────┐
│  5. Generate Plan Output    │
│     (x_plan_trigger.py)     │
│     <system-reminder>       │
└─────────────────────────────┘
    │
    ▼
┌─────────────────────────────┐
│  6. Exit Code 2             │
│     → Plan Mode Active      │
│     → User Approval Needed  │
└─────────────────────────────┘
```

## Konfigürasyon

### commands.yaml

Komut registry. Yeni komut eklemek icin:

```yaml
commands:
  mycommand:
    description: "My custom command"
    aliases: [mc, custom]
    complexity_base: 4
    mcp_defaults: [sequential]
```

### mcp_selection.yaml

MCP secim kurallari:

```yaml
mcp_servers:
  sequential:
    triggers:
      keywords: [analyze, debug, investigate]
      flags: [--think, --seq]
      complexity_threshold: 4
    weight: 0.9
```

### complexity.yaml

Karmasiklik faktorleri:

```yaml
factors:
  scope:
    single_file: 1
    full_project: 6
  domain:
    ui_only: 2
    fullstack: 5
```

### translation.yaml

Turkce → Ingilizce sozluk:

```yaml
dictionary:
  actions:
    olustur: create
    ekle: add
    sil: delete
```

## Gelistirme

### Test Etme

```bash
# Python modulu testi
python3 scripts/x_prompt_router.py --test "/x:angular test component"

# Approval check testi
python3 scripts/x_prompt_router.py --check-approval "execute"
```

### Yeni Komut Ekleme

1. `config/commands.yaml`'a komut ekle
2. `commands/x/[komut].md` dosyasi olustur
3. Gerekirse `x_prompt_generator.py`'a guidelines ekle

### Yeni MCP Ekleme

1. `config/mcp_selection.yaml`'a MCP tanimla
2. Trigger'lari belirle (keywords, flags, patterns)
3. Weight degerini ayarla

## Sorun Giderme

### "Python script not found"

```bash
# Kurulumun tamamlandigini dogrula
ls -la ~/.claude/scripts/x/

# Kurulumu yenile
./install.sh
```

### "Hook not triggering"

```bash
# settings.json'u kontrol et
cat ~/.claude/settings.json | python3 -m json.tool

# Hook'larin execute iznini kontrol et
ls -la ~/.claude/hooks/
```

### "Translation not working"

```bash
# translation.yaml'i kontrol et
cat ~/.claude/config/x/translation.yaml

# Testi calistir
python3 ~/.claude/scripts/x/x_translator.py "profil karti olustur"
```

## Lisans

MIT License

## Katki

Pull request'ler memnuniyetle karsilanir. Buyuk degisiklikler icin once bir issue aciniz.
