---
id: spielplan-frontend
type: module-design
title: Spielplan-Seiten und PWA-Shell
status: draft
parent: architektur
---

# Verantwortung

Das veröffentlichte statische Frontend: `index.html` (Vue-3-App der Saison 2026),
`spielplan_2027.html` (zweite Saisonhälfte), `anleitung.html` (handgeschriebene
Gebrauchsanweisung) sowie die PWA-Shell aus `manifest.webmanifest`, `service-worker.js`
und `icons/`. `tournament.html` (Turnier-Modus) wird von
[turnier-modus](turnier.md) owned, ist aber Teil des Shell-Caches.

# Grenzverlauf

- Die beiden Spielplan-Seiten sind generierte Artefakte (siehe
  [generator-2026](generate-html.md) und [generator-2027](generate-2027.md));
  `anleitung.html` ist handgepflegt und bleibt Input für Specs, nicht Spec-Inhalt.
- Kein Build-Schritt: Vue 3 und Tailwind per CDN, Spieldaten als JSON in der Seite
  eingebettet — ohne Netzladung rendert die Seite ohne Styling bzw. ohne App.
- `index.html` ist zugleich Template für den 2027-Generator: Änderungen müssen die von
  [generator-2027](generate-2027.md) geprüften Anker erhalten.
- Der Service Worker cache-first mit Netz-Fallback; die Cache-Liste `APP_SHELL` muss
  existierende Dateien referenzieren, die Cache-Version wird manuell in `CACHE_NAME`
  erhöht.