# Chat-RPG Statistik

[![CI](https://github.com/Velcorn/Chat-RPG-Stats/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/Velcorn/Chat-RPG-Stats/actions/workflows/ci.yml)
[![coverage](https://raw.githubusercontent.com/Velcorn/Chat-RPG-Stats/badges/coverage.svg)](https://github.com/Velcorn/Chat-RPG-Stats/actions/workflows/ci.yml)
[![collect](https://github.com/Velcorn/Chat-RPG-Stats/actions/workflows/collect.yml/badge.svg)](https://github.com/Velcorn/Chat-RPG-Stats/actions/workflows/collect.yml)
[![license: MIT](https://img.shields.io/github/license/Velcorn/Chat-RPG-Stats)](LICENSE)

Inoffizielle Statistikseite für das Twitch-Chat-RPG [rpg.sola.rip](https://rpg.sola.rip): Ranglisten und Aufsteiger,
Gilden im Vergleich, Kämpfe mit Auszahlung, Beute und Met, Klassen, Talente und Stufen, dazu eine Seite pro Spieler mit
Verlauf, Prognose und Vergleich mit ähnlich starken Spielern. Unter **Ranglisten > Zeitvergleich** stehen zwei Tage
direkt nebeneinander (Bewegung, Neu- und Aussteiger), und viele Tabellen lassen sich als CSV-Datei laden. Frühere
Saisons (die Beta) bleiben als Archiv im Saisonmenü oben rechts.

**Zur Seite: <https://velcorn.github.io/Chat-RPG-Stats/>**

> **Hinweis:** Dieses Projekt ist (fast) komplett vibe-coded, also größtenteils von einer KI geschrieben und nur
> stichprobenartig von Hand geprüft. Die Zahlen sind Schätzungen; Benutzung auf eigene Gefahr.

## Deinen Stand ansehen

Suche deinen Twitch-Namen und wähle auf der Spielerseite "Das bin ich". Die Auswahl bleibt in deinem Browser.
Unter **Ranglisten > Rund um mich** siehst du die Spieler direkt vor und hinter dir, auch für Gilde oder Klasse.
Die Top 100 kommen vom Spiel. Weitere Plätze sind Schätzungen unter den erfassten Spielern.
**Kämpfe > Grenze** schätzt die passende Mindest-Kampfkraft für einen Boss und zeigt die letzten Kämpfe gegen ihn.
**Kämpfe > Vergleich** zeigt Siege, Silber und Beute im selben Zeitraum.

## Woher die Daten kommen

Ein Sammler liest etwa alle 5 Minuten (nachts von 0:05 bis 8:55 Uhr Pause) die öffentlichen Schnittstellen, die das Spiel ohne
Anmeldung zeigt: Rangliste, Gilden, Spielerseiten, Kampfarchiv, Kanäle und Regeln. Er spielt nicht, meldet sich nirgends
an und schreibt nichts in den Chat. Gespeichert werden Werte und ihre Änderungen (Ausrüstungswert, Stufe, Spenden), nie
die einzelnen Quests oder Kämpfe eines Spielers mit Zeit und Kanal; Kämpfe zählen nur als Summen. Besucher lesen nur
fertige Dateien, die Zahl der Anfragen ans Spiel steht im Seitenfuß. Ausnahme: Die Tabelle Spiel > Formen zeigt Werte
von Gegenständen, die die Community zusammengetragen hat (nur Werte, ohne Preise, Namen und Zeiten). Sie wird seit dem 15.12.2026 nicht mehr aktualisiert. Die Kampfkraft-Rangliste zählt nur Spieler, die aktuell in einer Gilde stehen; ihre Werte stammen von den Gildenseiten des Spiels.

Welche Anfragen genau, wie gerechnet wird (Rang, Tempo, Prognose, Vergleich) und wie die Daten liegen:
[docs/funktionsweise.md](docs/funktionsweise.md).

## Beobachtungsliste

Die getragene Ausrüstung gibt es für die Top 100 und für Spieler auf der Beobachtungsliste. Die Streamer der Kanäle
stehen standardmäßig darauf. Eintragen oder austragen geht über das Issue-Formular
["Auf die Beobachtungsliste"](https://github.com/Velcorn/Chat-RPG-Stats/issues/new?template=watchlist.yml); eine Action
prüft den Namen, trägt ihn ein und schließt das Issue. Bitte nur den eigenen Namen. Die Liste ist auf 150 Spieler
begrenzt, weil jeder Eintrag eine Anfrage pro Lauf kostet.

## Wünsche und Fehler

Ideen, Wünsche oder Fehler bitte als [Issue](https://github.com/Velcorn/Chat-RPG-Stats/issues/new) melden.

Möchte der Betreiber des Spiels das nicht, wird der Sammler sofort abgestellt. Ein Issue oder eine Nachricht genügt.

## Lizenz

[MIT](LICENSE)
