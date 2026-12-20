---
id: architektur
type: architecture-design
title: Architektur — Generatoren, Seiten, PWA-Shell
status: draft
parent: gw-tennis-spielplan
---

# Topologie

Zwei unabhängige Python-Generatoren erzeugen statische Seiten aus Datenquellen; die Seiten
bilden mit Manifest und Service Worker die PWA-Shell auf dem statischen Web-Host.

```mermaid
flowchart LR
  xlsx[Excel-Quelle] --> g26[generate_html.py]
  g26 -->|schreibt| index["index.html (2026)"]
  sched[schedule_2027.json] --> g27[generate_2027.py]
  manual[manual_matches_2027.json] --> g27
  index -->|"Template, strikte Anker"| g27
  g27 -->|schreibt| p27[spielplan_2027.html]
  g27 -.->|"Nav-Link, idempotent"| index
  tournament[tournament.html — handgeschrieben] ---|"Nav-Link im Template"| index
```

# Kanten und Zuständigkeit

- [generator-2026](specs/generate-html.md) liest nur die Excel-Quelle und schreibt
  `index.html`.
- [generator-2027](specs/generate-2027.md) liest `schedule_2027.json` plus Manuell-Overrides,
  nutzt `index.html` als Template, schreibt `spielplan_2027.html` und setzt den
  Navigationslink in `index.html` idempotent.
- [spielplan-frontend](specs/spielplan-frontend.md) besitzt die Seiten, die handgeschriebene
  Anleitung, Manifest, Service Worker und Icons.
- [turnier-modus](specs/turnier.md) besitzt die handgeschriebene `tournament.html`; ihr
  Navigationslink lebt im Template von `generate_html.py`, damit ein Regenerieren ihn
  nicht verliert.

Beide Generatoren teilen sich keine Pipeline und keine Laufzeit-Zustände; die einzige
Berührung ist der Template-Vertrag.

# Invarianten

- **Anker-Vertrag:** `generate_2027.py` ersetzt in `index.html` nur strikt geprüfte Anker und
  bricht mit Fehlermeldung ab, wenn ein Anker fehlt oder mehrfach vorkommt. Begründung
  (bestätigt): Die 2027-Seite soll optisch und funktional exakt wie die etablierte
  2026-Seite sein; der laute Abbruch schützt davor, dass ein Template-Change still eine
  veraltete 2027-Seite erzeugt.
- **Einfrier-Semantik:** `schedule_2027.json` ist der veröffentlichte Plan; nur `--neu`
  überschreibt ihn.
- **Determinismus:** Beide Generatoren nutzen feste Seeds (`random.seed(42)` bzw.
  `20270105`), damit ein Lauf ohne Neuauslosung reproduzierbar bleibt.
- **PWA-Cache:** Die `APP_SHELL`-Liste des Service Workers darf nur tatsächlich existierende
  Dateien referenzieren.

# Cross-Cutting

- Kein Build-Schritt: Vue 3 und Tailwind werden per CDN geladen, die Spieldaten sind als
  JSON in die erzeugten Seiten eingebettet.
- Der Service Worker registriert sich nur unter `http(s)`, damit lokales Öffnen der Dateien
  nicht fehlschlägt.

# Bekannte Limitationen

- Keine automatisierten Tests; Änderungen an den Generatoren werden nur gegen die erzeugten
  Seiten geprüft (bestätigt). Die Turnier-Logik hat dagegen ein Node-Harness
  (`.thinkrail/context/_work/test_tournament.js`).
- Ein Lauf von `generate_html.py` erzeugt aktuell andere Paarungen als die eingecheckte
  `index.html` — die veröffentlichte 2026-Seite weicht vom Skript-output ab
  *(unbestätigt: beim Turnier-Bau beobachtet, Ursache nicht aufgeklärt; daher wurde
  `index.html` nicht regeneriert, sondern nur der Nav-Link eingefügt)*.