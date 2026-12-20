---
id: generator-2027
type: module-design
title: generate_2027.py — Renderer der zweiten Saisonhälfte
status: draft
parent: architektur
depends-on: [regelnwerk, spielplan-frontend]
---

# Verantwortung

Rendert die zweite Saisonhälfte 2027 (Spieltag 14–30) aus dem eingefrorenen Plan
`schedule_2027.json` nach `spielplan_2027.html`. `--neu` (oder fehlende Schedule-Datei)
lost einen kompletten neuen Plan aus und überschreibt das JSON. Manuelle Paarungen aus
`manual_matches_2027.json` werden validiert pro Spieltag angewendet; Statistik und Exporte
entstehen erst aus dem finalen Plan.

# Template-Vertrag

Liest `index.html` als Vorlage und ersetzt nur strikt geprüfte Anker (Exactly-once-Regel
pro Anker); bei Abweichung bricht das Skript mit Fehlermeldung ab, statt eine veraltete
Seite zu erzeugen. Begründung (bestätigt): exakt gleiches Aussehen und Verhalten wie die
etablierte 2026-Seite; lauter Abbruch statt stiller Drift. Zusätzlich setzt das Skript den
Navigationslink auf `spielplan_2027.html` idempotent in `index.html` — die 2026-Seite
bleibt sonst unverändert.

# Grenzverlauf

- Die 2027-Regeln (Quoten, Abwesenheiten, Einsatz-Obergrenzen, Knusts Zwei-Wochen-Rhythmus,
  Quantas Einsatzverteilung) sind Konstanten im Skript; die referenzierte fachliche Quelle
  ist der 2027-Abschnitt von [regelnwerk](../regeln.md).
- Keine Wiederverwendung der 2026-Pipeline; die einzige Berührung zur 2026-Seite ist der
  Template-Vertrag oben.
- Der Anker-Vertrag gilt für alle, die `index.html` editieren: Ankeränderungen hier und am
  Template gemeinsam prüfen.