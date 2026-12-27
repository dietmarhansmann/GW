---
id: gw-tennis-spielplan
type: goal-and-requirements
title: GW Tennis Spielplan — Ziel und Umfang
status: draft
tags: [tennis, spielplan, pwa]
---

# Ziel

Der GW Tennis Spielplan versorgt eine interne Tennis-Stammrunde mit einem laufend
aktualisierten, filterbaren Spielplan für die Wintersaison 2026/2027 — als statische
Webseite, installierbar als PWA. Die Wochenrotation mit ~19 Spieler:innen und
persönlichen Vorlieben (Einzel-/Doppel-Quote, Abwesenheiten, Spielfrequenz) manuell zu
planen ist fehleranfällig; die Generatoren übernehmen sie regelkonform und reproduzierbar.

Die verbindlichen Spielregeln und Spielerpräferenzen liegen im Regelwerk
[regelnwerk](regeln.md) — dieses Dokument beschreibt nur Was und Warum des Produkts.

# Zielgruppe & Betrieb

- Spieler:innen der Runde; aufgerufen über einen statischen Web-Host (bestätigt).
- PWA-Shell (Manifest + Service Worker) macht die Seiten offline nutzbar und installierbar.

# Fähigkeiten

- **Saison 2026 (Spieltag 1–13):** Spielplan aus der Excel-Rohdatenquelle unter Einhaltung
  des Regelwerks aufstellen, inklusive Paarungsoptimierung gegen Wiederholungen.
  Siehe [generator-2026](specs/generate-html.md).
- **Zweite Saisonhälfte 2027 (Spieltag 14–30):** Der veröffentlichte Plan ist als JSON
  eingefroren und wird deterministisch gerendert; einzelne Spieltage lassen sich über
  `manual_matches_2027.json` überschreiben. Siehe [generator-2027](specs/generate-2027.md).
- **Seiten-Funktionen:** Spielerfilter, Statistik inkl. Kostenformel, ICS-Export (pro
  Spieler und gesamt), Abwesenheits-Markierung, Spieler-Überblick, Monatstrenner.
  Ausgeführt in [spielplan-frontend](specs/spielplan-frontend.md).
- **Turnier-Modus:** Live-Turnier im American-Format an einem Turniertag:
  tagesaktelle Spielerbuchung per Kader-Chips (jederzeit erweiterbar), Einzel- oder
  Doppel-Modus und Anzahl paralleler Plätze einstellbar, rotierende
  Paarungen ohne Wiederholung wo vermeidbar, Sieger per Klick am Team-Namen,
  Live-Ranking nach Siegen. Siehe [turnier-modus](specs/turnier.md).

# Grundsätze

- Der veröffentlichte 2027-Plan ändert sich nur durch Neuauslosung (`--neu`) oder
  dokumentierte Manuell-Overrides; reines Rendern überschreibt keine Paarungen
  (aus dem Regelwerk übernommen).
- Die generierten HTML-Seiten sind eingecheckte Artefakte; Regeln und Daten werden über
  die Generatoren gepflegt, nicht direkt an den Seiten. *(unbestätigt — aus dem Code
  abgeleitet, im Interview nicht ausdrücklich bestätigt)*