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
  zyklisch. Bei ≥ 8 Anwesenden immer 2 Spiele (8 aktive Spieler), Pausen fair
  rotierend (weniger Spiele und längere Pause zuerst); bei 4–7 Anwesenden 1 Spiel;
  unter 4 wird nicht gelost *(Annahme, unbestätigt bis hier explizit bestätigt)*.
  Jede Runde ist über „🗑 Runde" (mit Bestätigung) löschbar; spätere Runden rücken auf
  und neu nummerieren, Siege und Ranking rechnen nach.
- **Paarungen:** Auswahl der Aktiven nach Pausen-Fairness, dann Greedy-Zuordnung von
  Teams und gegnerischen Paaren über die aus allen Runden abgeleitete Paar-/Gegner-
  Historie (Partner-Wiederholung stark bestraft). Bewusst keine klassische
  Kreis-Rotation: die garantiert optimale Partner-Abdeckung nur bei fester gerader
  Teilnehmerzahl ohne Byes — „immer 8 von N" macht sie überdimensioniert.
- **Ergebnisse:** Eingabefelder bleiben immer sichtbar; ✓ speichert nur gültige Stände
  (genau eine 11, andere Seite 0–10, keine Gleichstände) — ungültige Eingaben zeigen
  eine Fehlermeldung direkt am Spiel. Korrektur ohne Umweg (Werte ändern + ✓) oder
  ↩ nimmt das Ergebnis komplett zurück; Ranking und Historie rechnen nach.
- **Ranking:** nur Siegesspalte; Gleichstand nach absolvierten Spielen, dann alphabetisch.
- **Mobile UI:** Auf Smartphones liegt die Steuerleiste (Neue Runde / Beenden / Neues
  Turnier) als fixe Aktionsleiste unten im Daumenbereich; Touch-Targets ≥ 44px und
  16px-Eingabeschrift (verhindert iOS-Zoom beim Antippen). Desktop behält die
  Steuerleiste oben; die Logik ist geräteunabhängig.
- Navigation: Der Turnier-Einstieg ist eine Pill im Jahres-Umschalter der Spielplan-Seiten
  (optisch identisch zu 2026/2027, desktop- und mobil sichtbar), gesetzt im Template von
  [generator-2026](generate-html.md) und per Anker-Vertrag in
  [generator-2027](generate-2027.md) gespiegelt; die Aufnahme in den
  Service-Worker-Cache liegt in der Responsibility von
  [spielplan-frontend](spielplan-frontend.md).