---
id: generator-2026
type: module-design
title: generate_html.py — Generator für die Saison 2026
status: draft
parent: architektur
depends-on: [regelnwerk]
---

# Verantwortung

Baut aus der Excel-Quelle (`Tennis_Spielplan_Google_Drive_Native_Fix.xlsx`, Blatt
`Gesamt-Spielplan`) den Spielplan der ersten Saisonhälfte 2026 (Spieltag 1–13) und schreibt
die fertige Seite `index.html` — Spieldaten, Regel-Legende und Spielerstatistik als
eingebettetes JSON.

# Grenzverlauf

- Input ist die Excel-Quelle (read-only); das Skript besitzt die gesamte Spielplan-Logik:
  Kader-Bereinigung, Regel-Anwendung, Ersatzspieler-Bestimmung (`get_substitute`),
  Paarungsoptimierung und Statistik-/Kostenberechnung.
- **Paarungsoptimierung:** Randomized Local Search (300 Iterationen pro Spieltag) mit
  Strafen für wiederholte Einzel-Begegnungen, doppelte Doppel-Partner und unausgewogene
  Zeitslot-Verteilung (19/20/21 Uhr).
- Spielerregeln und Abwesenheiten der 2026er-Hälfte sind Konstanten (`PLAYER_RULES`) im
  Skript, nicht aus [regelnwerk](../regeln.md) gelesen; das Regelwerk ist die referenzierte
  Quelle, das Skript die ausführliche Fassung.
- Output ist ausschließlich `index.html`; das Frontend selbst beschreibt
  [spielplan-frontend](spielplan-frontend.md), die Generierung schreibt auch die
  Service-Worker-Registrierung mit in die Seite.