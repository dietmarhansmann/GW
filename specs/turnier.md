---
id: turnier-modus
type: module-design
title: Turnier-Modus — tournament.html
status: draft
parent: architektur
---

# Verantwortung

Die eigenständige Turnier-Seite `tournament.html`: ein Live-Doppel-Turnier im
American-Format, das an einem Turniertag auf einem einzigen Gerät gesteuert wird.
Handgeschriebene Vue-3-Seite (kein Generator, kein Build) wie die übrigen Seiten.

# Grenzverlauf

- **Zustand:** der komplette Turnier-Stand als JSON in `localStorage`, bei jeder Änderung
  gespeichert; „Neues Turnier" mit Bestätigung. Kein Server, kein Multi-Geräte-Sync
  (bewusste Entscheidung des Nutzers).
- **Spielerauswahl:** Konstante Roster-Liste der aktiven GW-Spieler:innen als Tipp-Chips,
  Freitextfeld für Namen außerhalb des Rosters. Die Chip-Farben sind **identisch zur
  2027-Liste** (Palette aus `generate_2027.py`; unbekannte Namen: Default-Grau) —
  nicht-dabei = umrandet, dabei = gefüllt. Die Roster-Pflege liegt bei dieser Seite;
  der Sync mit [regelnwerk](../regeln.md) ist manuell.
- **Runden:** jede Runde trägt eine eigene **Regenbogenfarbe** (Akzentbalken, Titel,
  Kartenumrandung) für schnelle Übersicht; die 8-Farben-Reihenfolge wiederholt sich
  zyklisch. **Modus und Plätze sind auf der Seite einstellbar** (bestätigt):
  Einzel (2 Spieler/Spiel) oder Doppel (4 Spieler/Spiel), Plätze = parallele Spiele (1–4).
  Aktive werden immer in vollen Spielen gelost — wer nicht in ein volles Spiel passt,
  pausiert (Beispiele: 5 Spieler Doppel/2 Plätze → 1 Spiel, 1 Pause; 19 Spieler
  Doppel/4 Plätze → 4 Spiele, 3 Pausen). Unter 4 bzw. unter `perMatch` Spielern wird
  nicht gelost. Der Modus gilt global pro Turnier; ein Wechsel mitten im Turnier
  wirkt nur auf künftige Runden (bestätigt). Pausen fair rotierend (weniger Spiele
  und längere Pause zuerst).
  Jede Runde ist über „🗑 Runde" (mit Bestätigung) löschbar; spätere Runden rücken auf
  und neu nummerieren, Siege und Ranking rechnen nach.
- **Paarungen:** Auswahl der Aktiven nach Pausen-Fairness, dann Greedy-Zuordnung von
  Teams und gegnerischen Paaren über die aus allen Runden abgeleitete Paar-/Gegner-
  Historie (Partner-Wiederholung stark bestraft; im Einzel entfällt die Partner-
  Komponente). Bewusst keine klassische Kreis-Rotation: die garantiert optimale
  Partner-Abdeckung nur bei fester gerader Teilnehmerzahl ohne Byes — „immer 8 von N"
  macht sie überdimensioniert.
- **Ergebnisse:** Der Sieger wird direkt am Namen des Teams markiert: ein Klick auf
  die Team-Zeile setzt den Sieger (grüne Hinterlegung + „✓ GEWONNEN"-Chip), ein
  erneuter Klick nimmt die Auswahl zurück. Zusätzlich gibt es einen ↩-Link,
  um das Ergebnis komplett zu löschen. Der Verlierer wird implizit als verloren
  markiert. Ranking und Historie rechnen nach.
- **Ranking:** nur Siegesspalte; Gleichstand nach absolvierten Spielen, dann alphabetisch.
  Gleiche Siegerzahl → gleicher Rang (1, 1, 3) und alle Spitzen teilen sich das 👑.
- **Mobile UI:** Auf Smartphones liegt die Steuerleiste (Neue Runde / Neues Turnier)
  als fixe Aktionsleiste unten im Daumenbereich; Touch-Targets ≥ 44px und
  16px-Eingabeschrift (verhindert iOS-Zoom beim Antippen). Desktop behält die
  Steuerleiste oben; die Logik ist geräteunabhängig.
- Navigation: Der Turnier-Einstieg ist eine Pill im Jahres-Umschalter der Spielplan-Seiten
  (optisch identisch zu 2026/2027, desktop- und mobil sichtbar), gesetzt im Template von
  [generator-2026](generate-html.md) und per Anker-Vertrag in
  [generator-2027](generate-2027.md) gespiegelt; die Aufnahme in den
  Service-Worker-Cache liegt in der Responsibility von
  [spielplan-frontend](spielplan-frontend.md).