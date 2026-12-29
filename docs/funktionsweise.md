# Funktionsweise

Wie Daten hereinkommen, wie sie gespeichert werden und wie die Seite rechnet. Was das Projekt ist und wie du es
benutzt, steht in der [README](../README.md); wie man es lokal startet, unter [Entwicklung](#entwicklung).

## Prüfung auf den Start von Season 1

Zwischen dem Ende der Beta am 28.10.2026 und dem Start von Season 1 am 09.12.2026 pausierte die planmäßige Sammlung.
Der Workflow `.github/workflows/season-watch.yml` ruft
`src/season_watch.py` einmal pro Stunde (zur Minute 17) oder von Hand auf. Bis zum Startsignal gehen pro Lauf drei
GET-Anfragen mit dem User-Agent des Sammlers an Rangliste, Spielregeln und Kampfarchiv. Fällt die Schnittstelle aus,
endet der Lauf still.

Der erste Lauf schreibt den Vergleichsstand nach `watch/season_watch.json` im Hauptzweig. Er enthält die sortierten
JSON-Schlüsselpfade der Rangliste und des Kampfarchivs sowie die obersten Schlüssel der Regeln. Dazu kommen die
Anzahl der Ranglisten- und Kampfeinträge und die Zahl der Spieler mit Level über 1 oder Ausrüstungswert über 0.
Ändern sich die Felder der Rangliste oder der Regeln, hat ein Spieler einen dieser Werte erreicht oder enthält das
Kampfarchiv einen Eintrag, erkennt der Lauf ein Startsignal. Er aktualisiert den Vergleichsstand, speichert darin den
UTC-Zeitpunkt als `launched` und legt die drei Originalantworten in `watch/season1_samples/` ab. Die Action meldet die
geänderten Felder in einem Issue mit dem Label `season-watch` oder ergänzt ein bereits offenes Issue als Kommentar.
Ohne Startsignal bleibt der Vergleichsstand nach dem ersten Lauf unverändert. Sobald `launched` gesetzt ist, enden
spätere Läufe mit einem Hinweis ohne Anfragen, Bericht oder Änderungen an den gespeicherten Dateien. Das Startsignal
kam am 01.12.2026 (die ersten Anmeldungen vor dem Start); seit der Umstellung am 09.12.2026 ist der Workflow deaktiviert.

## Sammelablauf

```
Zeitplan (alle 5 Min., Nachtpause von 0:05 bis 8:55 Uhr) -> src/collect.py -> Zweig "data" -> src/build.py -> GitHub Pages
```

1. **Sammeln** (`src/collect.py`): fragt die öffentlichen Schnittstellen ab (Tabelle unter [Anfragen](#anfragen)), bildet daraus den
   aktuellen Stand und schreibt nur die Änderungen zum letzten Lauf. Seit 0.23.0 hat ein Lauf zwei Teile (zwei Jobs der
   Action, `--part core` und `--part profiles`): Zuerst der Kern (Gildenliste, Ranglisten, Kämpfe, Kanäle, Regeln, die
   Tagesdaten; etwa 17 Anfragen, rund 45 Sekunden), danach Speichern, Bauen und Veröffentlichen. Dann die Profile
   (Beobachtungsliste, einmal am Tag die Top 100 und seit 0.26.0 bei jedem Lauf die der Top 100, deren Ausrüstungswert in der Rangliste nicht mehr zur Summe ihrer Ausrüstung im letzten Profil passt, im Mittel etwa 6 (gemessen an 158 Läufen vom 09. bis 11.10.2026: Median 3, Mittel 5,6), eine Scheibe der übrigen aktiven Spieler; etwa 55 bis 70 Anfragen, zwei
   Minuten bei 2 Sekunden Abstand), die der Teil danach nur speichert: Sie stehen auf der Seite des nächsten Laufs. So ist
   die Rangliste der Seite nicht mehr die gut drei Minuten alt, die ein ganzer Lauf dauert, wenn sie erscheint (vorher 5 bis
   19 Minuten Alter, jetzt etwa 2 bis 17). Der Profile-Teil liest aus dem letzten Stand, wer dran ist (`profiles_state`), und
   schreibt seine Zeile mit `part: "profiles"`; der Verlauf zählt sie nicht als Lauf und addiert ihre Anfragen zu denen des Laufs.
2. **Speichern:** im Zweig `data`, eine Datei `days/JJJJ-MM-TT.jsonl` pro Tag (eine Zeile pro Lauf) und `state.json`
   mit dem letzten Stand. Von einem bekannten Spieler oder einer Gilde werden nur die geänderten Werte gespeichert.
   Ein Lauf ist dadurch rund 25 KB groß, ein Tag etwa 1,6 MB (die Summen je Kampf kommen dazu). Antwortet GitHub auf
   den Push mit einem Serverfehler (am 14.10.2026 um 15:00 UTC ein 500), versucht der Lauf es bis zu dreimal (nach 0, 10 und 30
   Sekunden); schlägt auch das fehl, fehlt dieser Lauf, und der nächste holt die Daten nach.
3. **Bauen** (`src/build.py`): spielt alle Tagesdateien ab und schreibt `summary.json` (Ranglisten, Gilden, Saisonangabe, Kämpfe, `stats` und `eras` aus `src/fightstats.py`, `channel_stats`, `rules`, `power_board`, `first_kills`, `guild_fights`, `economy`),
   `limits.json` (aktive Mitglieder je Gilde bis zur letzten Kampfkraftgrenze, erst beim Aufklappen geladen),
   `players.json` (Suchindex), `builds.json` (seit 0.29.0: ATK, DEF, SUP und Ausrüstungswert jedes Spielers mit bekannter
   Verteilung, ohne Namen, für die Werte-Karte), `timelapse.json` (seit 0.46.0, `src/timelapse.py`: alle sechs Stunden der Ausrüstungswert je Perzentil, der Anteil der Spieler je Wert in Stufen von 20 und der Durchschnitt, für alle aktiven Spieler und jede Gilde ab 10 Aktiven, dazu die Grenze zur Top 100; ein Spieler zählt ab dem Zeitpunkt, an dem der Verlauf seinen Wert kennt, und die Frames beginnen dort, wo von mindestens 80 % der heutigen aktiven Spieler ein Wert vorliegt, weil die Profile außerhalb der Top 100 nach und nach gelesen werden; deshalb Anteile statt Anzahlen) und eine Datei `p/<name>.json` pro Spieler.
4. **Veröffentlichen:** die Action lädt die Dateien samt `site/index.html` auf GitHub Pages. Schlägt die Veröffentlichung
   fehl, folgt nach 30 Sekunden ein zweiter Versuch. Besucher lesen nur diese
   fertigen Dateien; ihre Zahl ändert nichts an den Anfragen ans Spiel.

Der Sammler und der Bau wählen mit `--season` das Verzeichnis für Rohdaten. Die Vorgabe `beta` liest direkt aus
`data/`. Für `season1` liegen `state.json` und `days/` unter `data/collections/season1/`. Seit dem 09.12.2026 benutzen
beide Sammlerjobs, der Abgleich der Beobachtungsliste und der Bau `--season season1`. Die Schnittstellen von Season 1
haben dieselben Felder wie in der Beta (geprüft am 09.12.2026 vor dem Start; neu ist nur die Regel
`marketMinTwitchAgeDays`). Läufe vor `seasons.STARTS` (Season 1: 09.12.2026, 16 Uhr, `startsAt` des Spiels) enden ohne
Anfrage, damit der erste Sammelstand und mit ihm der Saisonbeginn der Seite der Start selbst ist. Beim ersten Lauf sind
Kampf- und Detailcursor, Profilcache, erste Bosssiege und Empfehlungen leer.

Der Bau fasst daraus `summary.classes` zusammen (`build.class_mix`): Klassen, Spezialisierungen und die Rollen, die
daraus folgen (`build.SPEC_ROLES`: Schutz zieht die Treffer, Heilig heilt, alle anderen machen Schaden), unter den
aktiven Spielern mit gelesenem Profil, gesamt und je Gilde. Die Spielerseite bekommt `profile` (Stufe, Klasse,
Spezialisierung, Rolle, die fünf Werte, mittleres Item-Level, belegte Plätze aus `equippedPieces` der Rangliste);
die Seite zeigt sie unter Spiel, Klassen und auf jeder Spielerseite in der Kachel Figur (`gearHero`): Ausrüstungswert
und Kampfkraft, rechts Stufe und Rang als gleich große Felder, darunter die fünf Werte mit dem Hauptwert der Klasse
zuerst.

Für den Verlauf schreibt der Bau `progress.json` (`src/progress.py`, nur Season 1): Für jeden Kalendertag (Berliner Zeit)
seit dem ersten Lauf der Stand am Ende des Tages (heute: jetzt) unter den jetzt aktiven Spielern, deren Stufe oder
Klasse der Verlauf bis dahin kennt. Stufen: Verteilung jetzt, Median, 90-%-Grenze und Höchstwert je Tag und der Median
der an einem Tag gewonnenen Stufen bei Spielern, deren Stufe am Ende des Vortags und des Tages bekannt ist; je Gilde ab 5
Spielern die mittlere Stufe und der Median dieser Tagesgewinne der letzten sieben Tage. Klassen: Anzahl je Klasse und
Spezialisierung und wie viele noch ohne Klasse sind. Kämpfe: Der Sammler zählt seit dem 09.12.2026 abends in jedem
Kampfbericht die Kämpfer und Gefallenen je Klasse und Spezialisierung, seit 10.12.2026 auch die Summen von Silber (mit der
Zahl der Kämpfer, deren Silber lesbar war), Schaden, erlittenem Schaden, Heilung und Verstärkung
(`collect.class_digest`, `cx` in `fightx`: `[Kämpfer, Gefallene, Silber, mit Silber, Schaden, erlitten, Heilung,
Verstärkung]`, ältere Einträge nur mit den ersten zwei Zahlen; ohne Namen; Klasse und Spezialisierung aus dem Eintrag des Kämpfers, sonst aus dem letzten gelesenen Profil, sonst `?`;
jeder Eintrag zählt, auch einer ohne Beuteanspruch). Der Bau summiert das je Kampfart: Kämpfer, Gefallene, Kämpfe mit
mindestens einem Kämpfer dieser Spezialisierung und wie viele davon gewonnen wurden. Die Seite zeigt Anteile erst ab 20
Kämpfern. Spiel, Stufen und die Karten "Klassen über die Zeit" und "Klassen in Kämpfen" unter Spiel, Klassen lesen diese Datei.

Spiel, Gegenstände zählt die getragenen Stücke aus den gelesenen Profilen der aktuellen Beobachtungsliste. Je Platz
zeigt die Seite den Anteil belegter Plätze, Median, 90-%-Grenze und Höchstwert des Item-Levels sowie die Verteilung der
Seltenheiten und den häufigsten Hauptwert und Typ. Beide Ringplätze zählen einzeln. Für jeden Berliner Kalendertag
gilt der letzte bis dahin bekannte Stand. Aus dem mittleren Item-Level je Spieler berechnet der Bau Median und
90-%-Grenze. Dazu kommen der Median der Stückzahl je Spieler und der Anteil seltener, epischer und legendärer Stücke.
`progress.json` enthält dafür nur zusammengefasste Werte.

Gilden, Vergleich zeigt die Gebäudestufen und die Steuer aus dem letzten Sammelstand für Gilden mit Mitgliedern,
sortiert nach der Summe der Stufen und bei Gleichstand nach Gildenkasse. Die Spalten folgen der Reihenfolge aus den
gesammelten Gildendaten. Die letzten zehn gemessenen Stufenänderungen je Gilde stehen gemeinsam in zeitlicher
Reihenfolge, die neueste zuerst. Beide Ansichten verwenden die vorhandenen Sammeldaten.

Season 1 ersetzt Angriff, Verteidigung und Unterstützung durch Stärke, Beweglichkeit, Intelligenz, Ausdauer und
Rüstung, dazu Klassen und Stücke mit Item-Level und Seltenheit. Die Rangliste führt weiter `attack`, `defense`, `support`
und `gearScore` als Abbildung dieser Werte (ein Stab mit Intelligenz 5 und Ausdauer 3 steht dort als Unterstützung 3);
die Spielerseite hat keine der drei alten Angaben mehr. Der Sammler behält deshalb in `details` die Werte der
Rangliste und ergänzt aus jedem gelesenen Profil (`collect.profile_values`) `lvl`, `cls`, `spec`, `attrs` (die fünf
Werte in der Reihenfolge `collect.ATTRS`), `ilvl`, `life` (Leben) und `sv` (der Prozentwert, den das Spiel im Profil als Überlebenschance nennt; er folgt allein der Rüstung, siehe Rüstung unter Spiel, und steht seit 2026.12.17 auf der Spielerseite); der Ausrüstungswert
außerhalb der Rangliste ist die Summe der fünf Werte (`collect.attrs_score`, an der Top 100 geprüft); die Rangliste liefert `lvl` und `pieces` (angelegte Stücke).
Bei Profilen mit Season-1-Stücken ersetzt `watch.<login>.items` die Beta-Liste `slots`: je Platz Name, Item-Level,
Seltenheit, die fünf Werte, Set, Hauptwert, Waffen- oder Rüstungstyp, Haltbarkeit und gebunden. Dazu kommt `fp`, der
Eintrag der Rangliste (Wert, die drei alten Angaben, angelegte Stücke) beim Lesen: Ein Profil der Top 100 wird
zwischen den Morgenläufen neu gelesen, wenn dieser Eintrag sich geändert hat, höchstens `collect.TOP_READS` (30) je
Lauf. Die Gilden behalten `buildings` (Stufe je Gebäude) und `tax`. Die Ansichten der Seite rechnen vorerst noch wie in
der Beta. Solange der Stand noch keine Spieler
enthält, veröffentlicht der Bau nur die Regeln (die Seite zeigt dann Start, Spiel und Änderungen); danach den ganzen
Stand. Die Archive kommen aus der Wurzel `data/seasons/`.

Seit dem 16.12.2026 startet der systemd-Timer (`deploy/chat-rpg-stats-collect.timer`, Einrichtung im Kopf der
Service-Datei) die Action per `gh workflow run` alle 5 Minuten von 8:55 bis 0:05 Uhr Berliner Zeit. Ist die Seite
nicht erreichbar, fällt der Lauf aus. Der nächste geplante Lauf versucht es wieder.

GitHubs eigener Zeitplan löste während der Beta unzuverlässig aus und dient als Rückfall. Er läuft in UTC von
8:00 bis 22:45 Uhr im Viertelstundentakt sowie um 23:00 und 23:05 Uhr. Nach Berliner Zeit liegen diese Termine
im Sommer eine Stunde später als im Winter. Pro Lauf liest der Sammler weiter ein Hundertachtzigstel der übrigen
aktiven Spieler (`SWEEP_RUNS`), damit jeder etwa einmal am Tag erfasst wird.

Änderungen an `site/` oder `src/` lösen nur Bauen und Veröffentlichen aus, ohne neue Anfragen.

## Anfragen

Der Sammler fragt nur öffentliche Schnittstellen ab, die das Spiel ohne Anmeldung zeigt, im Abstand von 2 Sekunden und
mit dem Projekt im User-Agent. Die Seite nennt im Fuß die Zahl der Anfragen am Tag (gemessen am letzten Lauf, mal 183
Läufe am Tag). Von 9 bis 24 Uhr sind es 12 Läufe pro Stunde, dazu kommen 00:00, 00:05 und 08:55 Uhr (15 * 12 + 3).

| Daten | Quelle | Anfragen pro Lauf |
|---|---|---|
| Kampfkraft, Spenden und Aktivität aller Gildenmitglieder | Gildenliste und Gildenseiten | 1 + 1 pro Gilde (auch ohne Mitglieder, solange sie eine Kasse hat: ihre Bosssiege zählen mit) |
| Ausrüstungswert (Summe der fünf Werte) der aktiven Mitglieder außerhalb der Top 100, jeder etwa einmal am Tag | Spielerseite | eine Scheibe von 1/180 (`SWEEP_RUNS`) |
| Top 100 nach Ausrüstungswert (mit den fünf Werten) | Rangliste | 1 |
| Die letzten 20 Kämpfe aller Kanäle | Kampfarchiv | 1 |
| Gefallene, Rollen, Schaden, Heilung, Verstärkung und Met-Runden jedes neuen Kampfes (nur Summen) | Kampfbericht | 1 pro neuem Kampf, etwa 3 pro Lauf |
| Durchschnittliche Kampfkraft und Empfehlung des zuletzt angezeigten Kampfes | laufender Kampf | 1 |
| Kanäle | Kanalliste, Live-Status | 1 |
| Regeln des Spiels (für den Änderungsverlauf) | Regeln | 1 |
| Erste Siege der Gilden über jeden Boss | Erstkills | 1 pro Tag |
| Spieler auf der Beobachtungsliste | Spielerseite | 1 pro Spieler |
| Top 100 der Rangliste (ohne Liste) | Spielerseite | 100 einmal am Tag im ersten Lauf, sonst nur, wessen Eintrag in der Rangliste sich seit dem letzten Profil geändert hat (höchstens 30 je Lauf, `TOP_READS`) |

Für Season 1 hebt der Sammler aus den Spielerseiten zusätzlich Stufe, Klasse, Spezialisierung, die fünf Werte, das
mittlere Item-Level und die getragenen Stücke (Item-Level, Seltenheit, Werte, Set) auf, aus den Gildenseiten die
Gebäudestufen und die Steuer. Ist die Seite des Spiels nicht erreichbar, fällt der Lauf aus. Gespeichert wird nur, was
sich geändert hat.

## Beobachtungsliste

`watchlist.txt` hat zwei Teile: oben die Kanalbetreiber und alle per Formular Eingetragenen, unten (ab der Zeile `# --- Top 100 ...`) die Top 100 der Rangliste. Den unteren Teil schreibt der Lauf selbst um (`src/watchlist.py --sync`, Schritt "Beobachtungsliste abgleichen" in `collect.yml`, Commit "Watchlist: Top 100 abgeglichen" nur bei einer Änderung): wer aus den Top 100 fällt, verschwindet, wer neu hineinkommt, wird ergänzt, Einträge oben bleiben immer. Gelesen werden nur die oberen Einträge bei jedem Lauf; die Top 100 wie bisher einmal am Morgen und wenn sich ihre Ausrüstung ändert.

Das Issue-Formular legt ein Issue mit dem Label `beobachtungsliste` an. Die Action `Beobachtungsliste` liest den
Issue-Text (untrusted: nur ein gültiger Twitch-Name, `^[a-z0-9_]{3,25}$`, und nur wenn es den Spieler im Spiel gibt),
ändert `watchlist.txt`, antwortet und schließt das Issue. Höchstens 150 Einträge, weil jeder eine Anfrage pro Lauf
kostet. Für diese Spieler kommen Schadensminderung, Leben, Erfolge, Statistiken und die Ausrüstung je Platz dazu. Einzelne Quests
und Kämpfe eines Spielers werden nicht gespeichert, nur Werte und ihre Änderungen.

Dieselben Angaben gibt es auch für die Top 100 der Rangliste, ohne Eintrag in die Liste. Ihre Spielerseiten werden im
ersten Lauf des Tages alle auf einmal gelesen. Bis zur nächsten täglichen Abfrage gilt dieser Stand
(`days.top` im Zustand merkt das Datum der letzten Lesung). Wer die Top 100 verlässt, verliert diese Angaben bis zum nächsten Eintrag.

## Aufbau der Seite

Die Beta-Ansicht bietet eine Startseite und vier Bereiche mit einer zweiten Tab-Zeile (Adresse `#/<Bereich>/<Unterseite>`).
Unter "Aktuelle Saison" sind vor dem Start die Startseite, die Spielregeln und die Änderungen der Seite verfügbar.
Die Regeln zeigen deutsche Namen, Einheiten und Erläuterungen für die bekannten Felder von Season 1. Dazu zählen
Reisemarken, Heimatbonus, Ruhebonus, Klassenwechsel, Sets und Bossbelohnungen. Unbekannte Felder erscheinen unter
"Sonstiges". Die Beta-Ansicht verwendet weiterhin ihre eigenen Erklärungen.

- **Start** (`#/start`, Standard): vier Kennzahlen (erfasste und aktive Spieler, Grenze zur Top 100, Kämpfe der letzten 30 Tage, Gilden), eine Karte mit Link zum Abspann (`#/saison/abspann`, nur im Archiv, wenn `abspann` in `summary.json` steht), die Spielersuche, die fünf Besten nach Ausrüstungswert, die drei besten Gilden mit mindestens 10 aktiven Mitgliedern nach Durchschnitt, "Zuletzt" (letzte Regeländerung und letzter Kampf, mit Links) und darunter eine Karte je Streamer (offline eingeklappt) (Kanal der Liste `channels`): Live-Status aus `/api/channels` (den Chat-Modus zeigt die Seite seit 0.25.0 nicht mehr: Quests laufen über die Seite des Spiels, der Chat-Modus sagt kaum noch etwas), Live-Anteil (Anteil der Läufe, in denen der Kanal live war, seit Beginn der Daten), Kämpfe der letzten 30 Tage in diesem Kanal mit Siegquote, Teilnehmern und Gefallenen, Link zum Twitch-Kanal und der Gildenname mit Link zur Gildenseite (Mitglieder und Kasse stehen seit 0.25.0 nur noch dort) und zur Spielerseite des Streamers. Die Liste der letzten Kämpfe steht nur unter `#/kaempfe/letzte`. Laufende Kämpfe zeigt die Startseite nicht, weil sie zwischen zwei Abrufen schon vorbei sein können. Zuschauerzahl und Titel des Streams gibt das Spiel nicht her, sie stehen nicht da.

- **Saisons und Archiv** (`#/saison`, Saisonauswahl oben rechts): Während der Saison öffnet sich der aktuelle Bericht als Seite. Nach Saisonende öffnet sich der Bericht als Film (`#/saison/abspann`, `viewAbspann` und `AB_SCENES` in `site/index.html`; jede Szene baut ihren Knoten einmal und zeichnet mit `update(p)`, der Spieler stellt Pause, Tempo ½/1/2/4, "Auto weiter" und Sprung zwischen den Kapiteln; `?kapitel=race` oder `?kapitel=race:0.5` startet beim Kapitel, im Test auch halb durch). Die Daten kommen aus `summary.abspann` (`finale.abspann`: `overtakes` Wechsel des ersten Platzes je Tag, davon bei gleichem Wert (Silber entschied) und die längste Serie; `growth` Zuwachs des höchsten Werts je Tag und die Tage mit Regeländerungen; `builds` Mittel der Anteile von Angriff, Verteidigung und Unterstützung je drei Tage aus den bekannten Aufteilungen, ab 30 Spielern; `guilds` Durchschnittswert der aktiven Mitglieder je Gilde ab 10 aktiven, auf 90 Punkte ausgedünnt), aus `toplapse.json` (Rennen, Zeitkapsel), `timelapse.json` (Platz 100) und dem Bericht (`finale`, `board`). Was das Spiel im eigenen Abspann zeigt, wiederholt die Seite nicht. Archive ohne `abspann`, und wer reduzierte Bewegung eingestellt hat, sehen den Bericht als Seite (`#/saison/seite`). Im Rennen zeigt das letzte Bild Rang, Wert und das Silber des letzten Laufs (`s.board`). Dein Abspann (`#/abspann/<login>`, `viewMyAbspann`, derselbe Spieler `abPlayer`) nimmt `p/<login>.json`: Ausrüstungswert (`series.gear`), das Feld aus `timelapse.json` (Median und beste 10 % der aktiven Spieler), den Rang in den Top 100 (`series.rank`, ohne die Zeiten außerhalb), die Aufteilung `split` neben dem Mittel der Klasse (`peers.cls.med`) und das Silber (`series.silver`, nur für Top 100 und Beobachtungsliste); Kapitel ohne Daten fallen weg. Er läuft nur für erfasste Spieler. Der Bericht als Seite: "Aktueller Saisonbericht" zeigt den laufenden Zwischenstand. Der Bericht ist seit 2026.10.25 wie ein Abspann von oben nach unten aufgebaut (`summary.json` -> `finale`, `src/finale.py`; ältere Archive ohne `finale` zeigen die kurze Fassung): das Podium (Platz 1 bis 3, auf dem Desktop mit Platz 1 in der Mitte); "Der Weg an die Spitze" mit dem Verlauf des höchsten Ausrüstungswerts, wer ihn als Erster erreicht hat (`first`, aus den Verläufen des Ausrüstungswerts) und wer ihn wie lange hielt (`alt`/`first_alt`: der zweite Höchstwert 680 (`finale.ALT_MAX`, ein Aufbau mit Zweihandwaffe) und wer ihn zuerst erreichte; `now` zählt Spieler auf beiden Werten; `holders`: Stunden, in denen der Spieler auf Platz 1 der Rangliste stand, ohne die Sperrstunde (`finale.open_hours` nach der Spielzeit aus den Regeln, Berliner Zeit, `History.window` mit jeder Änderung); bei gleichem Wert ordnet das Silber, ein geteilter Wert teilt die Spitze also nicht; die längste zusammenhängende Phase und die Zahl aller Halter stehen noch in den Daten, die Seite zeigt sie nicht; gemessen bei jedem Sammellauf (alle 5 bis 15 Minuten; `History.leader` hält jeden Wechsel des ersten Platzes, die Zeit bis zum nächsten Wechsel gehört dem Halter) ab 12 Stunden nach `GEAR_SINCE`, davor zählte die Rangliste Kampfkraft); "Rekorde" (`records`: größte Spender und höchste Kampfkraft laut Gildenseiten; der größte Zuwachs fiel weg, ihn führten späte Einsteiger an); "Die Saison in Zahlen" (Spieler, Kämpfe, Bosssiege aller Gilden (`guild_boss`: der Sammler liest auch eine Gilde ohne Mitglieder, solange sie eine Kasse hat; sie steht nicht in `guilds` und hat keine Seite, ihre Siege und Niederlagen zählen nur hier), Gespendetes und der Verlauf von Platz 100 als Einstiegshürde); "Das Podium" in Gold, Silber und Bronze; "Das Gildenfinale" (die Kacheln des Gildenvergleichs, also Durchschnitte je Mitglied, mit einer Tabelle); die Saisonmomente; Dauer, Platz 1, höchster Ausrüstungswert und aktive Spieler stehen in diesen Teilen; teilbare Abschlusskarten für Rangliste, Bosskämpfe, stärkste Gilde und den im Browser als "Das bin ich" gemerkten Spieler; Verlauf von Ausrüstungswert und Rang dieses Spielers (ohne Auswahl der aktuelle Erste); erste Gildensiege als Meilensteine; Top 10; bei einem Archiv der Vergleich mit der laufenden Saison, beim laufenden Bericht mit dem jüngsten Archiv. Die Auswahl von "Beta" setzt `?s=beta`. Ranglisten, Gilden, Kämpfe und Kataloge verwenden die eingefrorenen Dateien dieses Archivs. Ohne `s` in der URL wählt `DEFAULT_SEASON` in `site/index.html` (seit 09.12.2026 `"current"`) die aktuelle Saison; `?s=current` tut das ausdrücklich. Höchstwerte, Formen, Spezialitems und Verbessern beschreiben die Gegenstände der Beta und stehen nur im Archiv. Geteilte Spielerlinks enthalten die Saison ausdrücklich. `src/archive.py --data data --id beta --label "Beta"` baut das Beta-Archiv aus dem Datencommit `c570cce3`, dem ersten Sammelstand mit dem letzten Bosssieg. Es baut den letzten Stand neu, versieht dessen `summary.json` mit Beginn, Ende und Archivkennung, kopiert alle erzeugten öffentlichen Dateien unveränderlich nach `data/seasons/<id>/` und ergänzt `data/seasons.json`. Es überschreibt nie ein vorhandenes Archiv. Die rohen Tagesdateien bleiben erhalten. `src/build.py` kopiert den Index und die Archive danach in jedes Pages-Artefakt. Das Archivieren verändert den Sammlerstand nicht.

- **Ranglisten** (`#/rangliste/...`): `ausruestungswert` (Standard, die Rangliste des Spiels, `by=gear`, Top 100, mit ATK, DEF und SUP je Spieler; seit 0.31.0 gibt es die Karte "Rollen in der Top 100" (seit 0.34.1 auf der Startseite zwischen Top 5 / Gilden und der Verteilung der Ausrüstungswerte, vorher über dieser Rangliste): je Top 10, 25, 50 und 100 ein Balken mit dem Anteil Schildträger, Kämpfer und Unterstützer, gelesen am größten Wert der Ausrüstung (DEF, ATK oder SUP; bei Gleichstand gilt der erste in dieser Reihenfolge ATK, DEF, SUP), denn welche Rolle ein Spieler im Kampf wählt, nennt das Spiel nicht; gezählt werden die Spieler mit bekannter Verteilung, `summary.json` -> `top100.roles`),
  `kampfkraft` (seit 0.22.0: die Top 100 der Spieler mit verifizierter Kampfkraft (aktuell in einer Gilde, der Wert von der Gildenseite; Spieler nur vom Spielbrett oder mit altem Wert nach einem Gildenwechsel fehlen), mit der Veränderung in 24 Stunden aus dem Verlauf der Kampfkraft (nur bewertet, wenn der Spieler am Vortag schon in einer Gilde stand) und dem Ausrüstungswert daneben; das Spiel ordnet nur nach dem Ausrüstungswert, die beiden Reihenfolgen weichen deutlich ab) und
  `aufsteiger`. Die Ranglisten Silber, Errungenschaften und Quests des Spiels zeigt die Seite seit 0.22.0 nicht mehr, sie stehen im Spiel genauso; der Sammler fragt nur noch `by=gear`.
  **Zwei Werte:** Die Gildenseiten des Spiels nennen für jedes Mitglied und für die Gilde die Kampfkraft (Ausrüstung plus Talente; beim Spieler mit Ausrüstungswert 328 und 32 Talentpunkten ist es 360). Sie ist als Maß für die Stärke unzuverlässig (Talente zählen mit), deshalb rechnet die Seite mit dem Ausrüstungswert, der Summe aus Angriff, Verteidigung und Unterstützung. Den gibt es nur für die Top 100 (Rangliste) und im Profil eines Spielers. Darum liest der Sammler zusätzlich einmal am Tag das Profil jedes aktiven Gildenmitglieds außerhalb der Top 100 (rund 3.300 Spieler, in Scheiben von etwa 55 je Lauf, der Reihe nach nach Namen; die Top 100 liefern den Wert schon, die Beobachtungsliste ebenso). Daraus kommen Rang, Verlauf, Tempo, Aufsteiger, Prognose, Gilden-Durchschnitt, Vergleich mit ähnlichen Spielern (jetzt für alle mit der Verteilung aus dem Profil) und die Spielerseiten. Die Grenze zur Top 100 ist der Ausrüstungswert des Spielers auf Platz 100. Nicht aktive Spieler werden nicht gelesen: sie haben keinen Ausrüstungswert, kommen weder in Rang und Suche noch in die Prognose und haben keine Spielerseite. Bis alle aktiven Spieler einmal gelesen sind (am ersten Tag nach der Umstellung), fehlen auch von ihnen einige im Rang, der dann zu gut ausfällt. Kampfkraft bleibt für die Summen der Gilden (Veränderung in 24 Stunden und 7 Tagen), als Zeile auf der Spielerseite und seit 0.22.0 als eigene Rangliste; die Kampfseiten vergleichen ohnehin die Kampfkraft der Gruppe mit der Empfehlung.
- **Gilden** (`#/gilden/<Gilde>`): `vergleich` (Standard) stellt alle Gilden nebeneinander, sortiert wie `summary.json` sie liefert: nach der offiziellen Gesamt-Kampfkraft der Gildenseite absteigend, bei Gleichstand nach der Kasse und dann dem Login (Season 1; das Beta-Archiv sortiert nur nach dem offiziellen Wert); Gilden mit weniger als 10 aktiven Mitgliedern stehen unten und gewinnen keine Kachel (zwei Mitglieder würden jeden Durchschnitt anführen). Die Kacheln nennen den Streamer-Namen der Gilde. Der Vergleich zeigt auch den Verlauf des Silbers in allen Gildenkassen der letzten 30 Tage (`economy`). Spalten: Mitglieder, durchschnittlicher Ausrüstungswert der Aktiven, Kasse und ihre Veränderung in 7 Tagen, Spenden, Bossiege und -niederlagen (die Veränderung der Gilde in 24 Stunden und 7 Tagen zeigt die Seite seit 0.45.8 nicht mehr: Sie schwankt mit den Wechseln der aktiven Spieler und sagt wenig; `day`/`week` stehen weiter in `summary.json`). Kacheln (seit 2026.10.25 nur noch Durchschnitte, damit nicht einfach die größten Gilden gewinnen): höchster Durchschnitt des Ausrüstungswerts, höchster Anteil aktiver Mitglieder, größte Kasse je Mitglied, meist gespendet je Mitglied; die Tabelle hat dazu die Spalten "Kasse je Mitglied" und "Gespendet je Mitglied". Unter der Tabelle stehen die ersten Siege der Gilden über jeden Boss, je Boss eine Zeile ohne Stufe, denn es gibt nur noch eine (`/api/guilds/first-kills`, eine Anfrage pro Tag); die Gildenseite nennt die der eigenen Gilde. Dazu eine Unterseite pro Gilde, der Tab trägt den Namen des Streamers, die Überschrift den vollen Gildennamen. Gebäude und Bosse der Gilden zeigt die Seite nicht (das Spiel zeigt sie auf seiner Gildenseite genauso).
  **Grenze für den Welterst-Sieg** (seit 2026.12.22, außerhalb des Archivs): Solange noch keine Gilde den Boss
  besiegt hat, dürfen nur Mitglieder der beschwörenden Gilde kämpfen. Damit der Boss bleibt, müssen mindestens
  `need = max(5, aufrunden(active / 4))` antreten. Dafür zählt die Gildenangabe `active`, auch wenn einzelne Werte fehlen.
  Der Build sortiert aktive Mitglieder mit bekannter Kampfkraft (`gear`) absteigend, bei Gleichstand nach Login.
  Sind von den Stärksten `p` Prozent da (100, 90, 75 oder 50), ist die Grenze die Kampfkraft auf Platz
  `aufrunden(need * 100 / p)`. In `summary.json` steht je Gilde unter `limit` neben `need` die Liste `steps`
  mit Prozent, Grenze und Anzahl aller Mitglieder der Liste ab dieser Kampfkraft. Fehlt der Platz, entfällt die
  Stufe. Fehlt schon die erste Stufe, ist `limit` gleich `null` und die Karte entfällt.
  `limits.json` enthält je Gildenlogin Anzeigename, Login und Kampfkraft bis einschließlich aller Gleichstände
  an der letzten Grenze. Die Trennlinien stehen jeweils hinter dem letzten Mitglied mit diesem Wert.
  Die Grenze sagt nichts über die Siegchance aus.
  Die Karte nennt den nächsten Boss, den noch keine Gilde besiegt hat (`open_boss` in `summary.json`, aus `bosses` im
  Stand des Sammlers, das er bei jedem Lauf aus den Gildenseiten liest), und verschwindet, wenn alle besiegt sind.
- **Handy** (seit 0.45.3/0.45.4, `table()` und das CSS unter 600 Pixel in `site/index.html`): Eine Spalte mit `sm: false` fällt weg, `short` ist die kurze Überschrift ("AW", "KK"), `stick` hält Spalten beim seitlichen Wischen fest (mehrere möglich, der Versatz wird per JS gemessen), `opts.cards` zeigt jede Zeile als Karte (Gilden, Überfälle je Gilde, Rollen, Kämpfe). Die fünf Hauptbereiche sind unten angeheftet (`header .tabs`), die Gildenauswahl ist ein Aufklappmenü (`SECTIONS.gilden.dropdown`). "Das bin ich" speichert den Login in `localStorage` (`chat-rpg-me`, nur im Browser), die Startseite zeigt ihn als erste Karte. Zum Prüfen: Seite bei 360 Pixel laden und für jede Ansicht die `.wide-table` mit `scrollWidth > clientWidth` suchen.
- **Spiel, fünf Unterseiten (seit 2026.10.25; vorher drei):** `regeln` (die Regeln, darunter der Changelog der Regeln), `hoechstwerte`, `formen`, `spezial` und `verbessern`. Die Ausrüstung lag bis dahin als eine lange Seite `ausruestung` untereinander; die alten Adressen `#/spiel/ausruestung`, `aenderungen` und `maximum` leiten über `SECTIONS.spiel.alias` weiter (`ausruestung` und `maximum` auf `hoechstwerte`, `aenderungen` auf `regeln`; `formen` und `spezial` sind eigene Unterseiten). Die Beschreibungen der einzelnen Teile stehen unten.
- **Höchstwerte** (`#/spiel/hoechstwerte`, `viewMax`/`bestBuild` in `site/index.html`): je Klasse (Kämpfer ATK, Schildträger DEF, Unterstützer SUP) die Ausrüstung mit dem höchsten Hauptwert aus den Formen der höchsten bekannten Stufe (gemessene Werte vor der Tabelle): je Platz das Stück mit dem meisten Hauptwert (bei Gleichstand die höhere Summe), zwei Ringe (derselbe darf doppelt getragen werden), fünf Rüstungsteile und die beste von Zweihandwaffe, Einhandwaffe mit Schild oder zwei Einhandwaffen (eine Form darf doppelt getragen werden). Spezialitems zählen nicht mit: keines ist insgesamt besser als die Stücke der höchsten Stufe (21.10.2026); "voll ausgebaut" addiert +10 je Stück im Hauptwert (Ring +8, Zweihandwaffe +19, wie die Verbessern-Seite plus Stein +4). Rechnet nur im Browser aus `TIER_FORMS` und `OBSERVED`, keine neue Anfrage.
- **Spiel** (`#/spiel/...`): `regeln` (die Regeln aus `/api/rules`, nach Themen gruppiert mit deutschen Namen und einer Erklärung; die Erklärungen stammen aus dem Handbuch des Spiels (`/handbuch`) und seinen Seiten für Schmiede, Markt und Händler, geprüft am 10.10.2026, und wo das Spiel anders handelt als seine Regel, steht das dabei (die Abenteuer-Beute); oben steht, wann sich zuletzt eine Regel geändert hat, und jede Regel mit einer gemessenen Änderung nennt ihren Zeitpunkt; unbekannte neue Regeln erscheinen unter "Sonstiges") und `aenderungen` (Changelog, nach Tagen: jede gemessene Änderung einer Regel mit Zeitpunkt, Vorher und Nachher; das Changelog des Spiels gibt die Seite nicht wieder, es steht im Spiel; das Feld `playWindowOpenNow` wird nicht verglichen, es wechselt täglich). Der Sammler holt die Regeln bei jedem Lauf (eine Anfrage) und speichert sie nur bei Änderung. `formen` (Stand 20.10.2026: alle 40 Formen für Stufe 1 bis 14, 514 von 562 Werten gemessen, die Werte der Stufen 12 bis 14 aus der "echt"-Spalte der Community-Tabelle, wenn die Summe zur Stufe passt, sonst aus der "ca."-Spalte, und die Zeilen der Anteile-Tabelle folgen der höchsten gemessenen Stufe aus Profilen und Tabelle; ein Wert der Tabelle mit falscher Summe, etwa 40/15/22 beim Rüstungsteil des Kriegspriesters Stufe 14, gilt nur als Näherung); `formen` (seit 0.37.0 mit Auswahl der Stufe oben: statt der Anteile stehen die Werte dieser Stufe da, aus der Kompendium-Tabelle von fireworker2000, donmerkuzio und AirFighterKI (`TIER_FORMS`, "gemessen" oder "geschätzt"), wo die Profile die Stufe zeigen mit deren Werten (`OBSERVED`, seit 0.45.0 die Datei `data/observed.json`: der Bau (`src/observed.py`) nimmt die feste Tabelle `src/observed.json` (Marktfunde trägt man dort ein, die Seite liest den Markt nicht selbst) und ergänzt sie bei jedem Lauf um jedes saubere Stück aus den Profilen, Zeilen der Tabelle zeigen die höchste gemessene Stufe; Grundstock: alle gelesenen Stände vom 30.09. bis 13.10.2026 und, einmalig am 13.10.2026 gelesen, alle 2.100 offenen Marktangebote ohne Verbesserung (die Seite liest den Markt sonst nicht), Stufe 1 bis 14 (Stufe 13 und 14 erst fünf Stücke, am 14.10.2026 aus Profilen und Markt nachgetragen), je Form und Stufe die häufigste Wertekombination; ein Stück zählt einmal; Stein und Schriftrollenpunkte herausgerechnet, nur Stücke, deren Summe zur Stufe passt); "des Prinzen" ist keine Form, sondern gehört zur Waffe "Notwehr des Prinzen" und fehlt; seit 0.20.0: die Ausrüstungsformen, also wie jede Namensendung wie "des Schlächters" die Punkte auf Angriff, Verteidigung und Unterstützung verteilt, je Rüstung, Einhand-, Zweihandwaffe, Ring und Schild. Eine feste Tabelle in `site/index.html` (`FORMS`), kein Abruf: nach einer Übersicht von fireworker2000 (Discord), nachgeprüft am 09.10.2026 an den Ausrüstungsdaten der Beobachtungsliste und einmalig an rund 840 Marktangeboten. Am 11.10.2026 mit rund 300 Stücken aus den Profilen der Top 100 und der Beobachtungsliste ergänzt (14 Formen auf höheren Stufen bis 12; erzeugt mit einem einmaligen Skript über `state.json`, nicht im Sammler). Die Angebote waren nur mit Anmeldung lesbar; das ist die einzige Ausnahme vom Grundsatz "nur öffentliche Daten", eine einmalige Prüfung von Hand, nichts davon läuft im Sammler. Gezählt nur Stücke, deren Summe zur Stufe passt (5 je Stufe plus 3, Zweihänder doppelt, Ringe 3 je Stufe); seit 0.31.2 (12.10.2026) zählen auch verbesserte und gefasste Stücke, deren Punkte herausgerechnet werden: Schriftrollen +1 = 1, +2 = 3, +3 = 4, +4 = 6 Punkte (Ringe je Stufe 1) auf den Wert, auf den sie verbessert wurden (`upgradeFocus` des Profils, seit 0.30.0 im Stand), ein Stein auf den Wert aus seinem Namen ("Angriff +4"); Bossbeute (`bossLoot`) hat eigene Werte und fällt weg. Am 13.10.2026 mit den neuen Stücken der Stufe 11 und 12 erneut ausgewertet (zwanzig Formen kommen jetzt von diesen Stufen; Waffen in der Schildhand zählen als Einhandwaffen); fünf seltene Zweihandformen stehen noch auf niedrigen Stufen und sind dort durch Rundung ungenau. Geprüft an 298 verbesserten Stücken, deren unverbessertes Gegenstück auch bekannt war: kein Unterschied. Das Skript dafür ist wie das erste einmalig (nicht im Sammler); die Anteile von der höchsten gesehenen Stufe; "des Prinzen" war nicht zu finden und behält die Anteile der Vorlage).
- **Rüstung** (`#/spiel/ruestung`, seit 2026.12.17, `viewArmor` und `ARMOR_FIGHTS` in `site/index.html`, nur Season 1):
  Was Rüstung bringt, gemessen, nicht vom Spiel genannt.
  - **Profilwert:** Der Prozentwert der Spielerseite im Spiel folgt `round(100 x R / (R + 70))`. R ist die Rüstung aus
    der Ausrüstung (der fünfte Wert des Profils) plus feste Rüstung aus Talenten, die im Profil nicht steht. Gemessen
    am 16.12.2026 an rund 20.000 Profilständen von 2.960 Spielern aus den Tagesdateien der Season: K = 70 erklärt jeden
    Stand, wenn man je Spieler eine ganze Talentrüstung im Rahmen seiner Klasse zulässt (Krieger Schutz bis 26, Waffen
    bis 20, Priester und Jäger bis 6, Magier und Schurke bis 3; schon 69,5 oder 70,5 erklären deutlich weniger), und
    bei 2.621 von 2.629 Spielern steigt diese Talentrüstung über die Zeit nur an (der Rest sieht nach zurückgesetzten
    Talenten aus). Leben, Stufe, Haltbarkeit und Setboni ändern den Wert nicht. Talente mit "im Bosskampf" oder "in
    Abenteuern" (Drachenschild, Torwache) zählen dort nicht mit.
  - **In Kämpfen:** Seit Kampf 1063 (16.12.2026, 13:37 UTC) nennt der Kampfbericht je Kämpfer neben dem erlittenen
    auch den abgefangenen Schaden (`damageBlocked`), vorher war er überall 0. Abgefangen zählt den Anteil der Rüstung
    an jedem Treffer und ganz geblockte Treffer. Einmalig vom 16. bis 17.12.2026 wurden 23 Kampfberichte gelesen (eine
    Anfrage je Kampf, anonym wie der Sammler) und je Kämpfer nur Rolle, überlebt, Profilwert, erlittener und
    abgefangener Schaden ohne Namen behalten. Aus dem Profilwert folgt R; für jeden Kampf wird `1 - Minderung =
    (1 - Grund) x K / (R + K)` an die untere Kante der überlebenden Kämpfer ohne Schutzrolle gelegt (ganz geblockte
    Treffer heben einen Kämpfer nur darüber). In sauberen Kämpfen (15) liegen 40 bis 70 % genau auf der Kurve, fast keiner
    darunter. K wird je Kampfart über alle ihre Kämpfe zusammen gelegt (jeder Kampf behält seine eigene Grundminderung),
    der Bereich ist, was bis 3 % schlechter passt. Ergebnis (`ARMOR_FIGHTS`): Abenteuer K 75 (4 Kämpfe, 73 bis 78,
    Grund etwa 7 %), Überfälle 65 (3, 64 bis 67, 3 bis 8 %), Kra'uulmir 60 (4, 57 bis 62, etwa 9 %), Skelettprinz 38
    (4, 35 bis 40, in allen vier 14 %). Die Grundminderung gilt für alle und bleibt je Gegner fast gleich; ihre Ursache
    ist offen. Je schwächer der Gegner, desto kleiner K und desto mehr bringt die Rüstung. Der
    Profilwert entspricht also etwa einem Abenteuer. Offen: die nette alte Dame (zwei Kämpfe, keine saubere Kurve; das
    Handbuch nennt Magie, gegen die Rüstung nur halb zählt, und Rüstungsbruch). Kämpfe ohne Überlebende fallen weg.
    Die Messung läuft nicht weiter mit; neue Zahlen kommen nur durch eine neue Messung.
- **Talente** (`#/spiel/talente`, `viewTalents` in `site/index.html`): Die Bäume der fünf Klassen stehen von Hand in `TALENT_TREES` (Name, Ränge, Kosten, Keystone, Wirkung je Rang, bei Krieger und Priester die Spezialisierung, die das Talent allein sieht; die Namen der Schatten-Keystones der Priester (Schattenschleier in Reihe 3, Schattengestalt in Reihe 5) stehen nicht in den Spielerdaten, Spieler haben sie gemeldet); Reihe n öffnet sich mit 5 x (n - 1) Punkten. Nichts davon kommt aus der Sammlung, die Daten ändern sich nur mit Spielupdates, dann muss die Konstante von Hand nachgezogen werden. Der Lebensweg fehlt absichtlich. Die Fußzeile nennt die Bäume wie die Formen als Ausnahme von "nur öffentliche Daten".
- **Formen in Season 1** (`#/spiel/formen`, `viewFormsS1` in `site/index.html`): Eingefroren: Der Zweig `items` bekommt seit dem 15.12.2026 keine neuen Funde mehr, die Tabelle zeigt diesen Stand (Hinweis auf der Seite). Die Datei `item_forms.json` kommt vom Zweig `items` (vom Host geschrieben, nur Werte der Gegenstände: Platz, Grundgegenstand, Form, Stufe, Gegenstandsstufe, Seltenheit, Hauptattribut, Zahl der Funde, Minimum und Maximum der fünf Werte, Sockel). `collect.yml` klont den Zweig in `items/`, `build.py --items` prüft die Datei mit einer festen Liste erlaubter Felder (`clean_item_forms`; alles andere wird verworfen, eine kaputte oder fehlende Datei veröffentlicht nichts) und schreibt `data/item_forms.json`. Die Übersicht rechnet je Form den Anteil jedes Werts (gewichtet nach Funden) für die gewählte Stufe und Seltenheit; darunter, aufklappbar, stehen die Werte je Gegenstand. Das ist die einzige Stelle der Seite mit Daten, die nicht aus der öffentlichen Schnittstelle stammen; die Fußzeile nennt es.
- **Kämpfe > Grenze** (`#/kaempfe/grenze`, Season 1, seit 2026.12.22). Der Build schreibt die Bosse in Spielreihenfolge
  aus `bosses` nach `summary.json` unter `boss_limits`. Fehlt die Liste, gelten die Bosse aus `boss_rec` als besiegt.
  Vorausgewählt ist der letzte besiegte Boss. Die Tabelle zeigt die letzten zehn Kämpfe, neueste zuerst, auch ohne
  Schätzung. Der Anteil an der Empfehlung ist die gemessene Gruppenstärke `gg` geteilt durch die damalige Empfehlung
  `rec`. Für unbesiegte Bosse zeigt die Seite die Grenze für den Welterst-Sieg der ausgewählten Gilde.
  Die Gildenseite verlinkt von dieser Karte auf die Bossauswahl.
  Für besiegte Bosse nimmt `src/limits.py` bis zu zehn der jüngsten Kämpfe mit positiver Grenze, bekannter
  Gruppenstärke und unveränderter Empfehlung. Für jeden Kampf zählt die mittlere Kampfkraft aller bei Kampfende
  aktiven Spieler ab der gesetzten Grenze, bei reinen Gildenkämpfen nur die Mitglieder der Gilde des Kanals.
  Reine Gildenkämpfe sind alle bis zum ersten Sieg über den Boss (Regel des Spiels; das Archiv meldet `guildOnly` nie).
  Aktivstatus, Gilde und Kampfkraft stammen aus dem jeweils letzten Stand bis zum Kampfende. Leere Gruppen entfallen.
  Ab drei solchen Kämpfen ist der Faktor der Median der Quotienten aus Gruppenstärke und mittlerer Kampfkraft.
  Für Grenzen ab 0 in Zehnerschritten mit mindestens 100 Aktiven berechnet der Build den heutigen Mittelwert
  aus sortierten Kampfkraftwerten und ihren Suffixsummen. Gleichstände zählen vollständig. Faktor mal Mittelwert
  geteilt durch die aktuelle Empfehlung ergibt den geschätzten Anteil. Die erste Grenze ab 110 % gilt als
  "ziemlich sicher", aber keine unter der niedrigsten der letzten zehn Kämpfe (`tried`), denn dort fehlt die Erfahrung. Sonst erscheint die höchste angebotene Grenze, ab 100 % "machbar, aber offen", darunter
  "riskant". Im Rücktest vom 22.12.2026 mit jeweils nur früheren Kämpfen lag der typische Fehler bei etwa 4 %.
  In den drei Bereichen gab es 58 Siege in 61 Kämpfen, 24 in 33 und 10 in 19. Es gibt keine zusätzlichen Abfragen.
- **Kämpfe** (`#/kaempfe/...`): `vergleich` (Standard bei vorhandenen Vergleichsdaten), `uebersicht` (je Kampf Zahl, Siege, Teilnehmer, Gefallene in Siegen und Boss-Leben bei Niederlagen, darunter die Rollen und das Überleben, in Season 1 daneben die Karte "Met" bei vorhandenen Daten; in Season 1 seit 2026.12.10 die Karte "Rollen und Spezialisierungen" aus `fightstats.spec_rows` (`stats.specs`): Abenteuer und Bosse der letzten 30 Tage aus `cx`, je Klasse und Spezialisierung Anteil an allen Teilnehmern, Gefallene in Siegen, Ø Silber derer mit lesbarem Silber, Ø Schaden, erlitten, Heilung und Verstärkung je Teilnehmer (nur aus vollständigen `cx`-Einträgen), dazu je Rolle (`SPEC_ROLES`) eine nach Teilnehmern gewichtete Zwischensumme und "ohne Profil"; alle zehn Spezialisierungen stehen da, auch ohne Teilnehmer; auf dem Handy nur Anteil, Gefallen und Silber), `kraft` und `letzte` (mit Gilde und Kassenänderung, wo der Bericht sie nennt). Unter "Letzte Kämpfe" zeigt "Met" die vor dem Kampf ausgegebenen Runden Met. Fehlt ein Wert, steht dort "-". Die Überfälle und beschworenen Bosse je Gilde (aus `guildName`, `summonedBy` und `treasuryChange` der Kampfberichte; erst ab 0.12.0 gesammelt) stehen im Gilden-Vergleich; Kämpfe nach Uhrzeit, Kanal und Tag zeigt die Seite nicht mehr (die Kanäle stehen auf der Startseite).
- **Titel (seit 0.44.0):** "Chat-RPG Statistik" verlinkt auf den Quellcode auf GitHub (`REPO`, in einem neuen Tab); dahinter stehen die Version (`version` in `summary.json`, aus `pyproject.toml` beim Bau gelesen, `build.project_version`) und der Stand der letzten Aktualisierung (`generated`).
- **Zeitraffer Top 100** (`#/rangliste/zeitraffer`, seit 0.47.0): die Rangliste des Spiels alle zwei Stunden seit dem ersten Lauf (`toplapse.json`, aus den Ranglisten der Tagesdateien: `History.board_at`, `timelapse.top_lapse`; Namen, Werte und Reihenfolge so, wie das Spiel sie zeigte), als Wettlauf: jeder Spieler hat eine eigene Farbe (Goldener Winkel nach dem Zeitpunkt des ersten Auftauchens), die Zeilen gleiten an ihren neuen Platz, der Balken zeigt den Wert. Abspielen (1x ist ein Schritt je Sekunde, jeder Schritt ruht, gleitet und ruht), Regler, Tempo-Regler, Anzeige Top 10, 25, 50 oder 100 (bis 25 Zeilen je Spalte, Top 50 und 100 in 2 bis 4 Spalten nebeneinander, solange die Breite reicht; unter 560 Pixeln nur Top 10 und 25). Die Balken beginnen bei 97 % des niedrigsten gezeigten Werts, damit die Abstände sichtbar sind. Bis zum 05.10.2026 0 Uhr ordnete das Spiel nach Kampfkraft (der Hinweis neben den Knöpfen sagt es); beim Wechsel springen die Zeilen, statt sich zu verheddern.
- **Zeitraffer** (`#/gilden/zeitraffer`, seit 0.46.0): "Wert je Perzentil" (eine Linie je Gruppe, Alle weiß gestrichelt) und "Spieler je Wert" (Anteil der Spieler je Ausrüstungswert) über die Tage, mit Abspielknopf, Regler, Spieler verfolgen (seit 0.49.0: Name oder Login ins Feld; die Zeile bekommt einen Rahmen, die übrigen werden blasser, darunter steht der Platz, der Wert und die beste Platzierung, auch wenn der Spieler gerade außerhalb der Anzeige liegt), Tempo-Regler (seit 0.48.0, 0,25x bis 4x, logarithmisch, Doppelklick setzt 1x; 1x ist ein Schritt je Sekunde) und dem Datum; die Kurven gleiten zwischen zwei Frames, blass gestrichelt steht der Anfang, die gestrichelte Linie ist die Grenze zur Top 100. Unter dem Regler stehen die Durchschnitte der Gruppen zum gezeigten Zeitpunkt. Beide Diagramme zoomen (seit 0.47.1): über einen Bereich ziehen (Prozent bzw. Ausrüstungswert), Doppelklick oder "Alles zeigen" für alles; die Y-Achse folgt dem Bereich. Seit 2026.10.21 sind die beiden Animationen getrennt (`lapseCard`): jede Karte hat ihren eigenen Player, Regler, Tempo, Zoom und ihre Legende.
- **Diagramme (seit 0.29.0):** Jeder Verlauf lässt sich vergrößern: mit der Maus über einen Zeitraum ziehen (auf dem Handy mit zwei Fingern, seit 0.45.4 zeigt ein Finger nur die Werte und das senkrechte Wischen scrollt die Seite; seit 0.41.4 zoomt es durchgehend: Die Geste liegt außerhalb der Zeichnung, weil jeder Schritt das Diagramm neu zeichnet; seit 0.41.3 hält es bei zwei Fingern außerdem das Scrollen der Seite zurück), Doppelklick oder "Alles" zeigt wieder alles; die Knöpfe "24 h" und "7 T" zeigen den letzten Tag oder die letzte Woche (nur, wenn die Daten länger reichen). Die Achse passt sich dem sichtbaren Bereich an. Der Hinweis beim Darüberfahren nennt Wert, Zeit, die Änderung zum Wert davor und seit dem Anfang des sichtbaren Bereichs, bei einer Vergleichslinie auch deren Wert und den Abstand. Die Startseite zeigt die Verteilung der Ausrüstungswerte der aktiven Spieler (alle oder, seit 2026.12.12 über eine Auswahlliste, je Gilde) mit der Grenze zur Top 100.
- **Altstücke** (seit 0.50.3): `LEGACY` in `site/index.html` markiert Spezialitems, die das Spiel nicht mehr in seiner Beuteliste führt und die nicht mehr fallen (Robe des Nekromanten), mit dem Hinweis "Altstück, fällt nicht mehr"; der Eintrag bleibt, weil Spieler sie noch tragen. Zusätzlich eine Zeile in `SPECIAL_LOG`.
- **Änderungen an Spezialitems** (seit 0.50.0): `SPECIAL_LOG` in `site/index.html` ([Datum, Name, vorher, jetzt, Anmerkung], neueste zuerst; vorher/jetzt als [Stufe, ATK, DEF, SUP], vorher kann fehlen) füllt die Karte "Änderungen" unter der Bossbeute und den Hinweis "geändert <Datum>" hinter dem Namen (`CHANGED`). Bei jeder geänderten oder neu gemessenen Zahl in `SPECIAL` eine Zeile oben anfügen.
- **Schrift** (seit 0.51.2): Inter, als woff2 in `site/fonts/` (SIL Open Font License); der Bau kopiert den Ordner mit (`src/build.py`), die Seite lädt nichts von fremden Servern.
- **Verbessern** (`#/spiel/verbessern`, seit 0.51.0; seit 2026.10.25 mit einer zweiten Tabelle: die Summe der besten Ausrüstung je Klasse ohne und voll ausgebaut, aus denselben `bestBuild`-Werten wie die Höchstwerte): was das Verbessern mit Schriftrollen bringt: die Punkte je Schritt (Einhandwaffe, Rüstung und Schild +1/+2/+1/+2 bis +6, Zweihandwaffe +3/+2/+3/+3 bis +11, Ring +1 je Schritt bis +4; dieselben Werte wie `UPGRADE_POINTS` in `src/observed.py`, gegen den Gewinn einer Stufe gestellt), die Kosten (Rollen je Versuch = `upgradeScrollsPerThreeTiers` aus den Regeln mal aufgerundet Stufe durch drei, eine Zeile statt Tabelle; bei dem Wert 1 steht kein "mal 1" im Text); die Spalte "Punkte der nächsten Stufe" vergleicht mit einem Stück der nächsten Stufe. Chancen zeigt die Seite bewusst nicht: Einzelbeobachtungen sagen nichts, sie sollen später gemeinsam mit der Community gesammelt werden. Gezählt wird aber weiter: `src/upgrades.json` (`{"steps": {"1": {"tries": n, "ok": m}, ...}}`, Versuche und Erfolge je Schritt auf +1 bis +4, von Hand oder über den Abgleich fortgeschrieben; nicht ausgeliefert).
- **Spezialitems** (`#/spiel/spezial`, seit 0.38.0): besondere Waffen und Bossbeute (Notwehr des Prinzen, Kutchers linker Haken, Gumayushis Bogen) mit ihren festen Werten ohne Verbesserungen, Stufe, Teil und Quelle. Eine feste Tabelle in `site/index.html` (`SPECIAL`, zwei Karten: besondere Waffen und Bossbeute nach Boss gruppiert) aus der Kompendium-Tabelle von fireworker2000, donmerkuzio und AirFighterKI, kein Abruf. Unter dem Namen steht der Unterschied zu einem normalen Stück derselben Stufe und Art (5 je Stufe + 3, Zweihänder doppelt, Ringe 3 je Stufe), bei Bossbeute auch zu einem im niedrigsten Loot-Tier des Bosses (`LOOT_TIER`, aus dem Kompendium: Lek'Mhir 6, Finanzamt 7, Loserqueue 9, Mel'Khmal 11, Ostmauer 13).
- **Verlauf des Ausrüstungswerts (seit 0.38.6):** Ein Einbruch um mindestens 5 %, der innerhalb einer Stunde (bis zu drei Messungen) wieder mindestens zur Hälfte aufgeholt ist, wird weggelassen (`gear_series`, nur im Verlauf der Spielerseite; Änderung, Tempo und Rang rechnen mit den echten Werten).
- **Wo ein neues Stück am meisten bringt (seit 0.42.0, Spielerseite, nur mit bekannter Ausrüstung):** `upgradePlanCard` rechnet je getragenem Platz mit einem einfachen Stück der gewählten Stufe: "Jetzt" = Punkte des neuen Stücks (5 je Stufe + 3, Zweihänder doppelt, Ringe 3 je Stufe) minus alle Punkte des getragenen (mit Schriftrollen und Stein), "Voll ausgebaut" = das neue Stück mit vier Schriftrollen-Stufen (6, Ring 4) und Stein (4), Zweihandwaffe 11 + 2 Steine (+19), gegen das getragene, wie es jetzt ist (bis 2026.10.20 wurde auch das getragene Stück ausgebaut gerechnet, der Abstand blieb dadurch fast gleich). Es zählen nur Plätze mit niedrigerer Stufe; von zwei Ringen der schwächere; Ringe zählen beim Sortieren 3 Punkte weniger.
- **Platzierungskurve:** Fällt ein Rang um mindestens 5 Plätze und ist im nächsten Lauf (innerhalb einer Stunde) wieder zur Hälfte zurück, wird der Ausreißer weggelassen; fehlt ein Spieler weniger als 6 Stunden in der Rangliste, bleibt die Linie ohne Lücke (meist abgelegte und wieder angelegte Ausrüstung).
- **Spieler** (`#/spieler/<Name>`): eine Seite pro Spieler, erreichbar über die Suche. Der Knopf "Teilen" kopiert eine kurze Zusammenfassung (Ausrüstungswert, Rang, Gilde, Link) in die Zwischenablage. "Vergleich" nennt den Anteil der erfassten Spieler mit niedrigerem Ausrüstungswert. Von oben nach unten: die Karte "Ausrüstungswert" (seit 0.25.0, wie auf der Charakterseite des Spiels: große Zahl, die Kampfkraft daneben, der Rang als Pille, die Änderung in 24 Stunden, der Abstand zum nächsten Rang oder auf Platz 1 der Vorsprung auf Platz 2, das Tempo, Balken für ATK, DEF und SUP mit Strich und Band für ähnliche Spieler derselben Klasse) neben dem Verlauf des Ausrüstungswerts (seit 0.29.0 mit Vergleichslinie: Grenze zur Top 100, Platz 1, der nächste Platz darüber oder ein beliebiger Spieler), Gilde und Prognose, Rang und Silber, seit 0.29.0 die Karte "Verteilung der Werte" (jeder Spieler mit bekannter Verteilung als Punkt in einem Dreieck aus ATK, DEF und SUP, gefärbt nach Hauptwert, kräftig die mit ähnlichem Ausrüstungswert, der Spieler als Ring) und die Verteilung der Ausrüstungswerte der aktiven Spieler als Säulen (Spieler und Platz 100 stehen seit 0.41.2 in einer Legende unter dem Diagramm; seit 0.39.0 nur aktive, mit Reitern "Alle" und je Gilde ab 10 aktiven Mitgliedern (seit 2026.12.12 eine Auswahlliste statt Reitern), seit 0.40.0 mit Umschalter auf "Wert je Perzentil": eine Linie je Gruppe (Alle weiß gestrichelt, tolkin rot, karni lila, sola blau), X der Anteil der Spieler darunter (`percentileChart`; seit 0.41.0 zoombar: über einen Bereich ziehen, Doppelklick für alles; die Y-Achse folgt dem Bereich), alle mit derselben Achse der Ausrüstungswerte (Bereich und Balkenbreite aus allen Spielern, die Höhe passt sich jeder Auswahl an; darunter Anzahl, Median und Durchschnitt); `players.json` trägt dafür als fünften Wert, ob ein Spieler aktiv ist; mit dem Spieler und Platz 100), bei Spielern der Beobachtungsliste zuletzt Kämpfe, Statistik und Ausrüstung.

## So rechnet die Seite
 Seit 0.33.0 ist die Seite so geordnet, dass das Wichtigste oben steht und das Seltene eingeklappt ist: Kopf mit Ausrüstungswert und Verlauf, Ausrüstung (wo bekannt), Prognose und Gilde in einer Karte, Rang und Silber, Kämpfe und Statistik mit der Schadensminderung samt Kurve, zuletzt eingeklappt "Vergleich mit allen Spielern" (Dreieck der Verteilung und Säulen der Ausrüstungswerte, die Diagramme entstehen erst beim Aufklappen). Die Texte sind kurz gehalten, die Methode steht in diesen Dokumenten (bei den Formen in einem Aufklappfeld).
- **Rang:** In den Top 100 der Rang aus der Rangliste des Spiels. Darunter "etwa": der Platz unter allen erfassten
  Spielern (Gildenmitglieder und Top 100); wer in keiner Gilde ist, fehlt dort. Gleiche Werte teilen sich einen Platz.
  Die Rangliste des Spiels hinkt der Gildenseite ein paar Minuten nach; die Tabelle zeigt deshalb ihren eigenen Wert.
- **Rangverlauf (seit 0.25.0):** beginnt am 04.10.2026 22:00 UTC (`GEAR_SINCE`; davor ordnete die Rangliste nach Kampfkraft), ohne die Zeit vor dem ersten Platz in den Top 100 und ohne kurze Aussetzer (höchstens eine Stunde zwischen zwei Rängen, etwa eine während eines Updates gelesene Seite, `build.rank_series`). Längere Zeiten außerhalb der Top 100 bleiben Lücken.
- **Tempo:** Zuwachs an Ausrüstungswert pro Tag, gemittelt über die letzten 7 Tage (oder seit Beginn der Aufzeichnung,
  frühestens nach 12 Stunden).
- **Nächster Rang:** Punkte bis über den nächsthöheren Wert, und wie lange das bei deinem Tempo dauert (ohne dass der
  andere weiter wächst).
- **Top 100:** Punkte bis über den Wert von Platz 100. Die Dauer rechnet mit deinem Tempo abzüglich des Tempos an der
  Grenze (Median der Plätze 90 bis 100), denn die Grenze steigt mit.
- **Vergleich mit ähnlichen Spielern:** Seit 0.28.0 nur innerhalb der Klasse: Spieler mit bekannter Verteilung (Top 100,
  Beobachtungsliste und die gelesenen Profile), deren größter Wert derselbe ist wie deiner (ATK, DEF oder SUP als Hauptwert)
  und deren Ausrüstungswert höchstens 10 % (mindestens 10 Punkte) von deinem abweicht; sind das weniger als 20, die 20
  nächsten dieser Klasse (seit 0.28.1; vorher 5 % und 8). Der Strich auf dem Balken ist ihr Median, das helle Band dahinter
  reicht von 10 bis 90 % (ab 4 Spielern; die 10 % ganz oben und unten fehlen, damit Ausreißer es nicht aufblähen; 0.28.0
  zeigte nur die mittlere Hälfte). Vorher war der Strich das Mittel über alle Klassen, und der Angriff eines Schildträgers neben dem von Kämpfern
  sagte wenig. Das Tempo ("Spieler mit ähnlichem Wert legen im Mittel ... zu") zählt weiter alle Klassen. Angriff ist rot,
  Verteidigung blau, Unterstützung grün. Die Aufteilung kommt aus der Ausrüstung je Platz, wenn sie zum Ausrüstungswert passt: Die Rangliste des Spiels nennt ATK, DEF und SUP ohne Verbesserungen und Steine (geprüft am 11.10.2026), seit 0.25.0 ersetzt der Sammler sie durch die Summen der Ausrüstung aus dem letzten Profil, solange diese zum Wert passen. Das gilt auch für die Spalten ATK, DEF und SUP der Rangliste.
- **Gilde:** Mitglied seit (Beitrittsdatum aus der Gildenliste), Platz bei Ausrüstungswert und Spenden innerhalb der Gilde,
  Anteil der Kampfkraft am Gildenwert, Abstand zur nächsten Spende und Anteil an allen Spenden der Gilde.
- **Quest-Fehlerquote (Beobachtungsliste):** gescheiterte Quests geteilt durch alle Quests (geschafft plus gescheitert),
  in Klammern hinter der Zeile "Quests".
- **Schadensminderung (Beobachtungsliste):** der Wert "Mindert Schaden" der Spielerseite im Spiel (`survivalPercent`), also
  der Anteil des eingehenden Schadens, den die Verteidigung abfängt. Das Spiel rechnet ihn als 100 x DEF / (DEF + 80)
  (auf ganze Prozent gerundet, an den Werten der Profile geprüft). Seit 0.32.0 zeigt die Karte "Statistik" diese Kurve bis
  Verteidigung 500 mit dem Wert des Spielers und darunter, wie viel zehn Punkte mehr noch bringen (bei Verteidigung 234:
  +0,8 Punkte); die Zeile "Schadensminderung" steht direkt über der Kurve.
  Season 1 (seit 2026.12.17): Die Spielerseite nennt den Wert des Profils als "Schadensminderung" mit der Rüstung aus der
  Ausrüstung und, wo es aufgeht, der Rüstung aus Talenten (das kleinste t von 0 bis 40 mit
  `round(100 x (R + t) / (R + t + 70)) = Wert`), darunter die Kurve mit K = 70 und den beiden Bosskurven. Herleitung
  unter Rüstung.
- **Ausrüstung** (nur Beobachtungsliste): eine Zeile je Stück mit Haltbarkeit (D), Stufe (T, nach Material eingefärbt, mit kleinem Schloss unten rechts bei gebundenen Stücken), Name ohne das "+4" der Verbesserung und ATK/DEF/SUP; seit 0.30.0 steht, was Schriftrollen und Stein einem Stück geben, als grünes "+x" hochgestellt rechts neben dem Wert, den sie erhöhen (zusammengezählt, die Aufteilung beim Überfahren oder Antippen; die Punkte der Schriftrollen sind, was das Stück über einem einfachen seiner Stufe hat, 5 je Stufe plus 3, Zweihänder doppelt, Ringe 3 je Stufe, abzüglich des Steins; Bossbeute hat eigene Werte, dort gilt ein volles +4 als 6 Punkte, beim Ring 4; ohne bekannten Wert steht die Stufe als Marke hinter dem Namen, so auch bei Lesungen vor 0.30.0, denen Stufe und Ziel der Verbesserung fehlen); eine Legende darunter, und auf dem Handy zeigt ein Antippen von Schloss oder "+x" den Text des Tooltips; darunter die
  Summe und die Kampfkraft. Die Zahlen tragen die Farben des Spiels (ATK rot, DEF blau, SUP grün) mit einem kurzen Balken im Verhältnis zum
  stärksten Wert; eine Haltbarkeit unter 50 % ist gelb, unter 25 % rot. Auf dem Handy rutschen die Werte unter den Namen.
- **Siegquote** (nur Beobachtungsliste): gewonnene von den Kämpfen, an denen der Spieler teilgenommen hat, je Art
  (Abenteuer, Überfälle, Bosse), aus den Gesamtwerten seit Spielbeginn. Dazu Fallquote und Schaden pro Kampf.
- **Silber:** Silber über die Zeit (Top 100 und Beobachtungsliste).
- **Aufsteiger:** größter Zuwachs in 24 Stunden bzw. 7 Tagen, gezählt über dem eigenen Höchstwert der sieben Tage davor (`build.gain`), nicht über dem Wert am Anfang des Zeitraums, und nur mit Werten ab dem 04.10.2026 22:00 UTC (`GEAR_SINCE`): davor war die Rangliste des Spiels die Kampfkraft, deren Höchstwerte jeden Anstieg verdeckten; die 7-Tage-Liste füllt sich deshalb erst ab dem 11.10.2026. Grund: Bei manchen Spielern bricht der gemessene Ausrüstungswert zwischendurch ein und kehrt zurück (am 08. und 09.10.2026 bei etwa zwei Dutzend auf 0 bis 60 %, die Ursache ist unbekannt); ein Wiederanstieg auf das alte Niveau zählt nicht, sonst führten diese Spieler die Liste mit +300 an. Die Verläufe selbst bleiben unverändert.
- **Kämpfe:** Siegquote pro Kampfart der letzten 30 Tage, Bosse nach Name und Stufe, Abenteuer nach Name mit den beobachteten Beutestufen (feste Tabelle `ADVENTURE_LOOT` in der Seite, das öffentliche Archiv nennt keine Beute), Überfälle nach Name und Schwierigkeit. Sortiert nach Zahl der Kämpfe (mehr zuerst), bei gleicher Zahl nach Siegquote; Arten mit weniger als 5 Kämpfen stehen seit 0.24.0 nur als Zeile unter der Tabelle.
  Das Kampfarchiv des Spiels hält nur die letzten 20 Kämpfe, deshalb sammelt der Sammler sie fortlaufend. Die Kampfseiten nennen dazu den Beginn der Erfassung (`since` in `summary.json`, der erste Lauf); frühere Kämpfe fehlen, die Quoten gelten also nur für die Zeit danach. Derselbe Zeitpunkt steht im Seitenfuß.
  Kampfstatistik (`src/fightstats.py`, `summary.json` -> `stats`, letzte 30 Tage), ab 0.9.0:
  - Für jeden neuen Kampf holt der Sammler die Kampfbericht-Daten des Archivs (`/api/combat/history/{id}`, eine Anfrage je Kampf, nur einmal) und speichert daraus nur Summen: Teilnehmer und Gefallene je Rolle (Schildträger, Kämpfer, Unterstützer), Schaden, erlittener Schaden, Heilung und Verstärkung (insgesamt und je Rolle, seit 0.14.0), Runden, Leben des Bosses, mittleres Silber der Überlebenden und der Gefallenen. Für `met` sucht `collect.mead_count` in allen Zeilen von `log` nach dem Satz zur Runde Met und zählt die genannten Personen plus die Zahl vor "weitere". Ohne diesen Satz zählt der Kampf mit null Runden, ohne gültige Liste fehlt `met`. Namen und Einzelwerte einzelner Spieler werden nicht gespeichert. Beim ersten Lauf nach der Einführung kommen die 20 Kämpfe des Archivs nach; ältere fehlen.
  - Der laufende Kampf (`/api/combat?kompakt=true`, eine Anfrage je Lauf) nennt als Einziger Durchschnitt der Kampfkraft und der Ausrüstung, die Empfehlung und die Kampfwerte (Dauer, Wut, Gruppenstärke), dazu die Mindestgrenze (`min`), die dafür verlangte Zahl an Kämpfern (`mf`) und die gezählten Kämpfer (`fc`; beide seit 22.12.2026 gespeichert, die Seite zeigt sie noch nicht); das Archiv hat dort nur Nullen. Der Sammler übernimmt sie für den Kampf, den das Spiel gerade noch anzeigt, einmal je Kampf. Kämpfe, die zwischen zwei Läufen verschwinden, haben keine Kampfkraft; die Seite weist aus, für wie viele sie vorliegt.
  - **Überleben:** Anteil der Gefallenen (Gefallene durch Teilnehmer, alle Kämpfe mit Einzelheiten zusammen), getrennt nach Siegen und Niederlagen. Wer einen Kampf verliert, fällt mit der ganzen Gruppe (bei Bossen durchweg 100 %); deshalb zeigen die Tabellen nach Rolle, Kampfart, Kampf, Kanal, Tag und Kampfkraft-Abstand und die Streamerkarten nur den Anteil in gewonnenen Kämpfen. Die Durchschnitte für Schaden, erlittenen Schaden, Heilung und Verstärkung ("Verstärkt" nennt das Spiel den Schaden, den Unterstützer anderen dazugeben) gelten je Teilnehmer und Kampf und lassen Geschichten ohne Kampf aus (deren Summen sind alle 0). Die Karte "Was jede Rolle leistet" zeigt sie je Rolle, über alle Kampfarten gemittelt; sie füllt sich erst mit Kämpfen, die seit 0.14.0 gesammelt wurden. Der Anteil je einzelnem Kampf steht in den Listen der letzten Kämpfe (unter Start/Kämpfe/Letzte und in der Kampfkraft-Liste), allerdings nur für Kämpfe mit Einzelheiten; dazu Schaden, Heilung, Runden und für Niederlagen das Leben, das der Boss noch hatte.
  - **Met in der Übersicht von Season 1** (`stats.mead`) zeigt insgesamt und je Kampfart die Zahl der Kämpfe, die ausgegebenen Runden, die Runden je Kampf und den Anteil an allen Teilnehmern (Summe der Runden geteilt durch die Summe der Teilnehmer aus `roles`, in Prozent). Es zählen nur Kämpfe der letzten 30 Tage mit `roles` und `met`, auch Überfälle und Kämpfe mit null Runden. Das Datum unter der Tabelle gehört zum frühesten dieser Kämpfe.
  - **Spielversion:** Am 04.10.2026 hat das Spiel Abenteuer zu Geschichten umgebaut (kein Mythic mehr, keine Runden). Unter Übersicht und Kampfkraft steht die Auswahl standardmäßig auf "Seit dem Update" (seit 0.24.0; ab `fightstats.UPDATE`, 03.10.2026 20:33 UTC) ; "Alle" und "Davor" sind wählbar (`eras.after` / `eras.before` in `summary.json`, dieselben Zahlen wie `stats`, nur für diese Kämpfe); die Auswahl merkt sich der Browser. Sie erscheint, solange beide Seiten Kämpfe haben, also bis die alten aus dem 30-Tage-Fenster laufen.
  - **Werte und Überleben (seit 0.27.0):** Für jeden neuen Kampfbericht zählt der Sammler die Teilnehmer nach Rolle und Werten in Stufen von 10 (`collect.stat_digest`, `sx` im Digest): Schildträger nach Verteidigung (mit dem eingesteckten Schaden), Kämpfer nach Angriff (Schaden) und Verteidigung, Unterstützer nach Unterstützung (Verstärkung) und Verteidigung; je Stufe nur Zahl, Gefallene und Summe, keine Namen. Die Werte kommen aus `collect.player_stats`: aus der Ausrüstung des letzten Profils (Top 100, Beobachtungsliste, mit Verbesserungen und Steinen), sonst aus der letzten Lesung. Die Seite zeigt sie unter Kampfkraft je Boss für die Siege der letzten 30 Tage (`fightstats.stat_curves`): drei Rollenkarten mit der Stufe des Werts in Schritten von 20 (zwei der gesammelten Zehnerstufen): oben der Anteil Gefallener nach Verteidigung als Kurve mit einem Band für den Bereich, in dem er mit 95 % Sicherheit liegt (Wilson-Intervall, seit 0.29.0; die Punkte sind nach Zahl der Teilnahmen größer), darunter seit 0.35.1 was der Hauptwert der Rolle bringt (Schildträger: eingesteckter Schaden nach Verteidigung, Kämpfer: Schaden nach Angriff, Unterstützer: Verstärkung nach Unterstützung). Vorher stand der Anteil Gefallener auch bei Kämpfern und Unterstützern nach ihrem Hauptwert (Angriff, Unterstützung), der mit dem Fallen wenig zu tun hat (die Kurve ist flach); gefallen wird nach der Verteidigung, die bei beiden Rollen nur wenig ausmacht (bei Kämpfern von etwa 40 % bei Verteidigung 30 auf etwa 32 % ab 70); Stufen mit weniger als 15 Teilnahmen fehlen. Die Verteidigung von Kämpfern und Unterstützern wird gesammelt, aber nicht gezeigt. Keine zusätzliche Anfrage.
  - **Gruppenstärke (seit 0.43.0, `fightstats.strength_basis`):** Die Kampfkraft eines Kampfes (`averagePower`: Ausrüstung plus Talente) rechnet Met, Tränke und andere Boosts nicht mit, deshalb lag die Siegchance-Kurve bei etwa 76 % der Empfehlung auf 50 %. Der Sammler liest darum auch `groupGear` (`gg`, mit `groupGearFinal` als `ggf`) aus dem laufenden Kampf, die Gruppenausrüstung des Spiels in der Einheit der Empfehlung. Haben mindestens `GG_MIN` (10) der Bosskämpfe im Fenster diesen Wert, rechnen Siegchance und Siegquote nach Abstand damit (nur Kämpfe, die ihn haben), sonst weiter mit der Kampfkraft; `basis` ("gg" oder "power") sagt es der Seite, die Achse und der Hinweis ändern sich mit.
  - **Auszahlung (`#/kaempfe/auszahlung`, `fightstats.payout`):** Der Kampfbericht nennt je Kämpfer das Silber des Kampfes. Der Sammler speichert davon nur das Mittel der Überlebenden und der Gefallenen je Kampf (`pay` im Digest). Die Seite zählt jeden Kampf seit dem Story-Update (3.10.2026) einmal und rechnet je Kampfart (Boss nach Name, Abenteuer nach Name; Überfälle zahlen nichts) Mittel, Standardabweichung (Stichprobe, über die Kämpfe), Varianz, Variationskoeffizient (Std in Prozent des Mittels), Minimum, Median, Maximum, Spanne (Maximum minus Minimum; im Diagramm die dünne Linie) sowie das Mittel nach Siegen, nach Niederlagen und der Gefallenen. Die Streuung zwischen einzelnen Spielern lässt sich daraus nicht berechnen; deshalb speichert der Sammler seit 27.10.2026 je Kampf zusätzlich die Verteilung des Silbers aller Kämpfer (`pg` im Digest: je Gruppe der Überlebenden und der Gefallenen Anzahl, Summe, Quadratsumme, Minimum, Maximum und ein Histogramm in 50-Silber-Stufen, ohne Namen). `fightstats.pooled` fasst sie über alle Kämpfe eines Typs zusammen (Mittel, Std und Varianz aus den Summen, Quartile aus dem Histogramm); die Karte "Einzelne Spieler" zeigt das. Ältere Kämpfe haben keine Einzelwerte, das Spiel löscht Berichte nach einer Woche; die letzten Tage holt `src/backfill.py` einmalig nach (siehe unten). Die Rohdaten, eine Zeile je Kampf, liegen als `data/payout.csv` und `data/payout.json`.
  - **Beute (`#/kaempfe/beute`, `fightstats.loot`, seit 27.10.2026):** Im Kampfbericht trägt jeder Teilnehmer seine Beute (`lootItems`, `lootEligible`). Der Sammler speichert je Kampf nur Zahlen (`lt` im Digest, `collect.loot_digest`): Teilnehmer mit Anteil an der Beute (keine Begleiter), Stücke je Stufe, garantierte Schicksalsstücke und wie viele Spieler mindestens ein Stück bekamen, nie wer. Die Seite fasst je Kampfart zusammen: Kämpfe, Teilnehmer, Stücke, Stücke je 100 Teilnehmer, Stücke je Kampf (Mittel, Std, Min, Max) und die Stufen. Überfälle droppen nichts und fehlen. Ältere Kämpfe haben keine Beutedaten, das Spiel löscht Berichte nach einer Woche; die Kämpfe der letzten Tage vor dem Start holt `src/backfill.py` einmalig nach (siehe unten). Die Rohdaten (eine Zeile je Kampf) liegen als `data/loot.csv` und `data/loot.json`.
  - **Siegchance (`fightstats.win_odds`, `site/js/odds.mjs`):** Bosskämpfe der letzten 30 Tage, zusammen oder je Boss, auf derselben Messbasis. Standard: 5 Prozentpunkte zwischen 80 und 120 %, außen gröber. Alternativen: 2,5, 10 oder die bisherigen 20 Punkte. Untergrenze inklusive, Obergrenze exklusiv. Punkte zeigen die Siegquote bei mittlerer relativer Stärke je belegtem Bereich; die Größe steigt mit der Kampfzahl. Tabelle und CSV zeigen 95-%-Wilson-Intervalle. Bei „Gefallen“ zählen Teilnahmen in Siegen mit Bericht.
  - **Schätzung:** Unabhängig von der Gruppierung passt `odds_model` je Auswahl eine logistische Kurve an Einzelkämpfe an (mindestens 20 Kämpfe, je 5 Siege und Niederlagen, 3 verschiedene Stärken). Das punktweise 95-%-Band ist eine Wald-Näherung auf der Logit-Skala. Ziele nur bei deutlich positiver Steigung (mehr als 1,96 Standardfehler), mindestens 5 Beobachtungen auf jeder Seite und 10 innerhalb von ±5 Prozentpunkten. Keine Extrapolation. Wiederkehrende Gruppen und unterschiedliche Bosse können die Schätzung verzerren. Ältere Archive ohne Modelldaten behalten die bisherige Darstellung.
  - **Kampfkraft:** Durchschnitt der Teilnehmer gegen die Empfehlung (Bereiche unter 80 %, 80 bis 100 %, 100 bis 120 %, über 120 %, jeweils mit Siegquote), Kampfkraft der Siege gegen die der Niederlagen je Kampf. Seit 0.35.0 zählen Bosskämpfe nur, wenn ihre Empfehlung noch die heutige des Bosses ist: Der Sammler liest einmal am Tag das Kompendium (`/api/compendium`, eine Anfrage, `boss_rec` im Stand) und `fightstats.current` lässt die Kämpfe gegen einen Boss weg, der seither stärker (oder schwächer) gemacht wurde, aus Siegchance, Tabelle nach Abstand und der Tabelle je Kampf (Zahl, Siege und Rollen der Kämpfe bleiben unberührt, die Zeiträume davor und danach trennen sie ohnehin); die Tabelle je Kampf ist nach Empfehlung (Bosse zuerst, die Abenteuer ohne Empfehlung zuletzt) und dann nach der durchschnittlichen Kampfkraft sortiert. Seit 0.34.0 steht die Siegchance oben (die Durchschnitte in einer Zeile unter dem Diagramm, die frühere Karte "Kampfkraft gegen Empfehlung" entfällt), dann die Tabelle nach Abstand zur Empfehlung, die Tabelle je Kampf ist eingeklappt.
  Links ins Spiel (öffnen in einem neuen Tab, nur feste Adressen und die Kampf-ID aus dem Archiv): der Kampfname in den Listen der letzten Kämpfe führt zu `/kampfbericht/{id}`, die Spieler- und Gildenseiten zu `/spieler/{login}` und `/gilden/{login}`, die Kampfseiten zu `/kampf`, der Seitenfuß zu Kämpfen, Bestenliste, Gilden, Markt und Kanälen. Es kommen keine zusätzlichen Anfragen dazu.

Alle Werte sind Schätzungen aus dem, was seit Beginn der Aufzeichnung gesammelt wurde. Am Anfang und bei neuen
Spielern fehlen Tempo und Prognose.

Versionsregel: CalVer JJJJ.MM.TT, genau eine Version pro Kalendertag ohne Suffix. Die erste Änderung eines Tages setzt die Version in `pyproject.toml`, führt `uv lock` aus und beginnt den Tagesabschnitt in `CHANGELOG.md`. Weitere Änderungen desselben Tages behalten die Version und ergänzen denselben Eintrag. Keine Git-Tags. Ältere Angaben wie "seit 0.45.0" sind historische SemVer-Nummern und bleiben erhalten.

**Änderungen der Seite** (`#/changelog`, Link im Fuß): `src/build.py` liest `CHANGELOG.md` beim Bau und schreibt `data/changelog.json` mit Version, Datum und Gruppen von Stichpunkten. Die Seite lädt diese Datei erst beim Öffnen aus dem aktuellen Bau, auch bei gewähltem Archiv. Sie zeigt die aktuelle Version sowie den Stand des neuesten Eintrags und listet die Tage absteigend. Die gemessenen Regeländerungen unter Spiel bleiben eine eigene Ansicht.

## Persönliche Übersicht und Vergleiche

- `progress.json` enthält in `scores` pro Berliner Tagesende den Median und die Grenzen der besten 1, 5, 10 und 25 Prozent der bis dahin bekannten Ausrüstungswerte (Anzahl mal Anteil aufgerundet, absteigend). Heute zählt der letzte Stand. Die Stufenmeilensteine zeigen für jede Zehnerstufe den ersten Tagesstand mit entsprechendem Maximum unter den heute Aktiven.
- Für die Rangänderung zählt der Rang vor 24 Stunden minus der heutige. Bei voller damaliger Liste erhalten auch die übrigen damals bekannten Spieler einen Schätzwert. Fehlt eine der offiziellen Platzierungen, ist die Änderung geschätzt. Übersteigt der Wert außerhalb der Liste die offizielle Grenze, steht zusätzlich der rechnerische Platz nach Wert im Profil. Der Gildenmedian umfasst aktive Mitglieder mit bekanntem Ausrüstungswert.
- Der Suchindex `players.json` enthält je Zeile Login, Name, Ausrüstungswert, Gilde, Aktivkennzeichen, Änderung in 24 Stunden, Klasse und Spezialisierung. "Das bin ich" speichert den Login nur lokal. "Rund um mich" zeigt bis zu drei Nachbarn je Richtung. Bei voller Rangliste stehen die offiziellen 100 zuerst, danach folgen die übrigen erfassten Spieler nach Ausrüstungswert. Gleiche Werte teilen sich den geschätzten Platz. Gilden- und Klassenfilter berechnen die Plätze innerhalb der bekannten Gruppe neu. Die Klassenübersicht teilt je Spezialisierung durch die Zahl der bekannten Spezialisierungen in der jeweiligen Gruppe.
- `thresholds` enthält die Werte der Plätze 1, 3, 10, 25, 50, 100, 250, 500, 1000, 2000 und 5000, soweit vorhanden. Auf der Rangliste zählt der jeweilige Inhaber jetzt und vor 24 Stunden, sonst der entsprechende Wert der absteigend sortierten bekannten Ausrüstung zum jeweiligen Zeitpunkt. Ziel ist die nächste bessere dieser Marken. Eigener Zuwachs minus Zuwachs der Grenze ergibt den aufgeholten Abstand. Ein zusätzlicher Punkt über dem Gleichstand übertrifft den Wert unabhängig vom Silber. Profile und Rangliste können zeitversetzt sein.
- `slot_benchmarks` vergleicht pro getragenem Platz das Item-Level mit dem Median von mindestens fünf anderen beobachteten Profilen derselben Klasse mit höchstens drei Stufen Unterschied. Die Stichprobe enthält vor allem starke Spieler. Die Anzeige nennt ihre Größe. Die Gildenansicht sortiert alternativ nach gesamter Kampfkraft und ihrer Differenz über 24 Stunden einschließlich Mitgliederwechseln.
- `fightstats.comparisons` gruppiert abgeschlossene Kämpfe nach `fight_key` für die letzten 24 Stunden, sieben Tage und die Saison. Der Beginn des Fensters ist ausgeschlossen. Siege zählen über alle Berichte. Silber summiert die vorzeichenbehafteten Beträge aus beiden Gruppen von `pg` und teilt durch die Zahl dieser Abrechnungen. Bei der Beute wird die Summe von `wn` durch die Summe von `el` geteilt, ohne garantierte Stücke oder Überfälle. Fehlende Werte bleiben außen vor. Unter fünf Kämpfen steht ein Stern. Beim Händlerpreis zeigt die Seite die relative Änderung und den neuen Satz mal 30 als Beispiel.

## Gleichstand in der Rangliste

Das Spiel ordnet gleiche Ausrüstungswerte nach Silber (mehr Silber steht weiter oben; gemessen an den gespeicherten Ranglisten: in über 99,9 % der Gleichstände). Wo die Seite selbst nach Ausrüstungswert ordnet (Gildenseite "Höchster Ausrüstungswert", Gildenplatz auf der Spielerseite, Spielersuche), gilt dieselbe Reihenfolge (`build.gear_key`); das Silber kennt sie nur für die Top 100 und die Beobachtungsliste, alle anderen stehen bei Gleichstand hinten. `build.board_gap` gibt jeder Zeile der Top 100 den Abstand zum Platz davor (Platz 1: zu Platz 2; die Tabellen zeigen für ihn nichts an, die Spielerseite schon): bei gleichem Ausrüstungswert die Silberdifferenz, sonst die Punktedifferenz. Dieselbe Regel gilt für die Kampfkraft-Rangliste (dort ordnet die Seite selbst, zuerst nach Kampfkraft, dann nach Silber) und für die Reihenfolge der Aufsteiger "Nach AW". Das Silber stammt aus der Ranglisten-Antwort, es kommt keine Anfrage dazu.

## Nachtrag älterer Kämpfe (`src/backfill.py`)

Einmalig von Hand: liest die Berichte der Kämpfe der letzten gut sechs Tage noch einmal (das Spiel löscht Berichte nach einer Woche), die noch keine Beute- und Silberverteilung haben (keine Überfälle), eine Anfrage alle 2 Sekunden wie im normalen Lauf. Geschrieben wird eine eigene Tagesdatei `<Tag>-backfill.jsonl` im Datenzweig mit einem Eintrag `{"part": "backfill", "fightx": ...}`, der nur `pg` und `lt` je Kampf enthält. `build.History` mischt ihn ein und zählt ihn weder als Lauf noch als Zeitpunkt. Der Sammler selbst hat dafür keinen Schritt: Neue Kämpfe bekommen die Daten beim Sammeln. Mit `--cx` (seit 2026.12.10, mit `--season`) liest es stattdessen Kämpfe ohne vollständige `cx`-Summen und schreibt `cx` neu (Klassen aus den Profilen im Sammelstand); am 10.12.2026 einmal für die 17 Abenteuer und Bosse von Season 1 gelaufen. Mit `--met --season season1` liest es auch Überfälle, trägt fehlende `met`-Werte nach und überspringt Kämpfe mit bekanntem Wert.

**Saisonende.** Für die Beta gilt `seasons.BETA_END` (28.10.2026, 18:15:54 Uhr Berliner Zeit, erster Sammelstand
nach dem Sieg um 18:13:12 Uhr). Für Season 1 ist kein Ende vorgegeben. Der Bau kann über `--season-end` einen
Zeitpunkt in Unix-Sekunden verwenden. Sobald der Stand diesen Zeitpunkt erreicht, setzt der Bau in `summary.json`
unter `season` die Felder `end` und `ended`. Danach zeigt die Saisonseite "Saison beendet" mit den Tagen bis zum Ende, die Spielerseite nennt die Karte "Endstand" ohne Tempo und Tage bis zu einem Rang, und die Fußzeile sagt, dass die Sammlung beendet ist. Der Sammler-Timer des Hosts ist abgeschaltet; die Seite bleibt auf dem letzten Stand stehen. Der Bericht "Als Seite lesen" (`viewSeason`) folgt den Kapiteln des Films (Podium, Weg an die Spitze mit den Wechseln, Wachstum und Bauweise aus `summary.abspann`, Rekorde, Zahlen, Gilden zum Schluss, erste Bosssiege) und benutzt nach dem Saisonende (`season.ended`) die Wörter des Rückblicks statt "aktuell".

## Tagesstände und Saisondaten (Season 1)

Der Bau von Season 1 (`--season season1`) schreibt zusätzlich `data/daily.json` und ergänzt `summary.json` und die
Spielerprofile; Beta-Archive bleiben ohne diese Dateien und Schlüssel (nur Season 1 bekommt sie, wie `boss_limits`
und `progress.json`).

**Kampfkraft gilt als verifiziert, solange der Spieler in einer Gilde ist** (`guild` gesetzt und `gear` bekannt): der
Wert stammt aus den Gildenseiten. Spieler ohne Gilde (bei ihnen ist der Wert der Ausrüstungswert der Rangliste) und
Gilden-Austritte (der Stand behält die letzte Kampfkraft) bleiben aus jeder Kampfkraft-Rangliste und -Statistik
heraus. Gleichstände ordnen Wert absteigend, Silber absteigend, Login aufsteigend.

**`data/daily.json`** (`src/analytics.py`, `daily_snapshots`): ein Eintrag je Berliner Kalendertag mit mindestens
einem Lauf, aufsteigend; `date` ist der Tag, `ts` der letzte Lauf des Tages, `runs` die Zahl der Kern-Läufe (die
Profilhälfte zählt zum selben Lauf, die Nachträge `days/<Tag>-backfill.jsonl` nicht). Ein Tag ohne Lauf fehlt; der
heutige, noch unvollständige Tag steht drin. Je Tag: `players` (bekannte Spieler, Aktive, mit bekanntem
Ausrüstungswert, mit verifizierter Kampfkraft, mit bekannter Klasse und Spezialisierung und die Lücken), `aw_top`
(die offizielle Rangliste des Tages, bis zu 100 Zeilen `[login, Wert, Klasse, Spezialisierung, Gilde, Stufe]`),
`kk_top` (bis zu 100 verifizierte Kampfkraftwerte in der Reihenfolge oben), `aw_cutoff` und `kk_cutoff` (Wert von
Platz 100, sonst null), `classes_active` und `specs_active` (aktive Spieler je Klasse bzw. Klasse/Spezialisierung;
Unbekanntes zählt als `UNBEKANNT`, beide Summen sind exakt die Zahl der Aktiven), `cls_by_level` (aktive Spieler je
Klasse und Stufe) und `guild_counts` (aktive Spieler je Gilde).

**Gilden und Kampfkraft-Rangliste in `summary.json`:** Die Gildenliste steht in einer Reihenfolge (offizielle
Gesamt-Kampfkraft absteigend, dann Schatzkammer absteigend, dann Login) und jede Zeile bekommt `kk_rank` darin,
dazu `kk_sum` (Summe der verifizierten Kampfkraft der Mitglieder mit bekanntem Wert) und `kk_source` ("page" bei
offiziellem Gildenwert, sonst "sum" aus der Mitgliedersumme). Die Kampfkraft-Rangliste (`power_board`) zählt nur
verifizierte Werte.

**Spielerprofile (`p/<login>.json`):** `kk_verified` sagt, ob die Kampfkraft verifiziert ist. Ohne Gilde gibt die Seite keine Kampfkraft aus (`power` bleibt null). `benchmarks` vergleicht
den Ausrüstungswert mit den aktiven Spielern bekannter Werte derselben Klasse, Spezialisierung und Gilde (`n`,
`aw_p50` und `aw_p90` als Rangwerte, `aw_pct` = Anteil der Gruppe auf oder unter dem eigenen Wert und `lvl_matched`
für die Mitglieder mit höchstens zwei Stufen Unterschied); Gruppen unter 8 Spielern fehlen, `lvl_matched` ist dann
null. `peer_growth` stellt den eigenen Zuwachs über 7 und 14 Tage und seit Saisonbeginn (`me`) neben den Median
derselben Gruppen; unter 8 Werten oder ohne Daten alt genug steht null, die Saison nimmt sonst den ersten bekannten
Wert. Die 7- und 14-Tage-Zuwächse brauchen Werte vor Beginn des Zeitraums.

**Patch-Marker und Frische in `summary.json`:** `patches` listet jede beobachtete Regeländerung (`rules_log`,
angezeigt unter Spiel > Regeln) als Marker `[ts, Datum, Titel]` auf, aufsteigend, ohne zukünftige; nur beobachtete
Regeländerungen, Änderungen, die keine der beobachteten Regeln berühren, erscheinen nicht als Marker.
`patch_stats` beschreibt zu den neuesten drei Markern mit mindestens zwei vollen Tagen Kampfdaten auf beiden Seiten
die Kämpfe davor und danach (`days` = volle Tage je Seite, 3 wo die Daten so weit reichen, sonst 2; `fights`,
`win_pct` und `payout_median` = Median des mittleren Silbers der Überlebenden je Kampf). Das ist Beschreibung, kein
Beweis einer Ursache. `freshness` nennt `last_run`, `stale` (außerhalb der Nachtpause länger als 40 Minuten ohne
Lauf) und `paused` (Nachtpause 00:05 bis 08:55 Uhr Berliner Zeit; in ihr ist nichts veraltet).

Die Anfragetabelle oben bleibt unverändert: der Sammler liest weiter genau dieselben Endpunkte, all das entsteht
aus denselben Läufen.

**Wie die Seite die Tagesstände zeigt (2026.12.29):** `site/js/app.mjs` hält die Rechenlogik (auch für die
Node-Tests in `site/tests`), `site/index.html` baut damit die Ansichten.

- **Ranglisten > Zeitvergleich** (`viewCompare`): zwei `<select>` wählen zwei erfasste Tage, ein Umschalter die
  Metrik (AW = die offizielle Rangliste, KK = verifizierte Kampfkraft). `compareDays` stellt jeden Spieler des
  jüngeren Tages mit seiner Bewegung hin (alter Rang minus neuer, positiv heißt geklettert), Ein- und Aussteiger
  bekommen eigene Tabellen, und der Reiter "Alle Bewegung / ±5 / ±10 / ±25 / ±50 Plätze" filtert nach dem Betrag der
  Bewegung. "Tage oben" zählt mit `daysInTop` die erfassten Tage in der Top-100-Liste der Metrik (bis zum jüngsten
  Tag, bei Aussteigern bis zum älteren). Der Notizzettel nennt die Platz-100-Grenze beider Tage. Das Beta-Archiv
  führt den Reiter nicht.
- **Spiel > Klassen, "Verteilung im Trend"** (`trendsCard`): `topTrend` zählt je Gruppe (Klasse, Klasse mit
  Spezialisierung) die Anteile unter Aktiven mit bekannter Gruppe oder in den Top 10/25/50/100 nach AW oder KK.
  Der Gildenfilter greift erst nach Auswahl der globalen Top-Liste. Der Faktor vergleicht mit allen Aktiven.
  Stufenbereinigt wird die beobachtete Anzahl durch die Summe der aktiven Gruppenanteile auf den jeweiligen
  Stufen der ausgewählten Spieler geteilt (`cls_by_level`, `spec_by_level`). Unbekannte Gruppen und nicht
  vergleichbare Stufen entfallen dabei. Die Tages-CSV umfasst die ganze Saison, je Tag und vertretene Gruppe
  eine Zeile. Das Vergleichsfenster (7 Tage, 14 Tage, Saison) nimmt den
  nächstliegenden erfassten Tag davor (`dayAt`), die Saison den ersten; reichen die Daten nicht so weit zurück,
  bleiben die Vergleichsspalten leer. Die Änderung steht in Prozentpunkten, die Spalten "Median Stufe" (Median der
  Stufen) und "Gilden" (Zahl der Gilden in diesem Kreis) ergänzen das Bild. Ohne `daily.json` zeigt die Seite
  weiterhin die alte statische Tabelle.
- **CSV-Dateien**: `csvString` schreibt UTF-8 mit Byte-Order-Mark (damit Excel utf-8 und Semikolon versteht),
  Semikolon als Trenner, ISO-Datum (`YYYY-MM-DD`), deutsche Zahlen (Dezimalkomma) und verdoppelt Anführungszeichen
  in Feldern mit Semikolon, Anführungszeichen oder Zeilenumbruch. Das Datum richtet sich nach Berliner Zeit.
  Bei Text mit einem möglichen Formelanfang (=, +, - oder @) steht ein Apostroph vor dem Feldinhalt.
  Negative Zahlen bleiben Zahlen. Jede CSV-Schaltfläche lädt genau die Zeilen, die
  die Tabelle gerade zeigt - auch nach einem umgeschalteten Reiter (Aufsteiger, Gildenvergleich, Zeitvergleich,
  Verteilung im Trend) oder einem gewählten Boss (Kämpfe > Grenze). Die Dateinamen nennen Inhalt und Tag
  (`chat-rpg-zeitvergleich-bewegung-ausruestungswert-2026-12-01_bis_2026-12-29.csv`).
- **Frische**: Die Kopfzeile zeigt neben dem Stand einen Knopf mit dem letzten Sammellauf ("Lauf 14:35", in der
  Nachtpause "Nachtpause", ohne Lauf seit über 40 Minuten "veraltet"). Ein Klick wirft die gemerkten Dateien der
  Seite weg und rendert neu. Bei Rückkehr zum Tab lädt die Live-Saison nach mehr als zehn Minuten neu;
  keine Hintergrundabfragen und kein automatisches Nachladen von Archiven.
- **Spielerseiten**: "Vergleich mit ähnlichen Spielern" (`benchmarks`) und "Zuwachs im Vergleich" (`peer_growth`)
  zeigen die Werte aus dem Profil als Tabelle; Gruppen unter 8 Spielern fehlen, fehlende Werte stehen als "-".
- **Spiel > Regeln**: "Kämpfe um Regeländerungen" (`patch_stats`) nennt je Regeländerung die Kämpfe davor und
  danach (volle Tage, Kämpfe, Siege in Prozent, Median des mittleren Silbers der Überlebenden) - als Beschreibung,
  ohne Aussage über die Ursache.
- **Navigation**: Die sechs Hauptreiter bleiben. "Beute" und "Auszahlung" teilen sich eine Seite (`beute`, der alte
  Link `auszahlung` gilt weiter, `SECTIONS.alias`), "Rüstung" steht auf der Seite der Talentbäume (`talente`, der
  alte Link `ruestung` gilt weiter). Ranglisten bekamen den Reiter "Zeitvergleich"; die Talentbäume liegen als
  strukturierte Daten in `site/js/talents.mjs`, die geteilten Helfer in `site/js/app.mjs` - `src/build.py` kopiert
  `site/js` in jede Ausgabe, auch in das Beta-Archiv, weil die geteilte Index-Seite die Module in jeder Saison lädt.

## Entwicklung

Python 3.13 ohne Laufzeit-Abhängigkeiten, verwaltet mit [uv](https://docs.astral.sh/uv/). Die Seite ist eine einzelne
HTML-Datei ohne Build-Schritt.

```
uv run python src/collect.py --data data    # ein Lauf
uv run python src/build.py --data data --out _site   # die Dateien für die Seite
PYTHONPATH=src uv run python src/archive.py --data data --id beta --label "Beta"  # Saisonende
uv run python -m http.server -d _site            # ansehen unter http://localhost:8000
PYTHONPATH=src uv run python -m unittest discover tests
uv run ruff check
uv run prek install                              # Git-Hooks: ruff, Tests, Dateihygiene, einfache Satzzeichen
```

Eigene Kopie (Fork): unter Settings -> Pages als Quelle "GitHub Actions" wählen. Die Action `CI` prüft jeden Push und
jeden Pull Request (dieselben Hooks wie lokal, dazu die Testabdeckung, aus der das Badge entsteht). Neue Fassungen der
Actions und Abhängigkeiten werden als Änderungsvorschläge geprüft.
