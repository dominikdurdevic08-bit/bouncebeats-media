# BounceBeats – Werkzeuge

Ein Ball springt in 11 sich drehenden Ringen herum. **Jeder Aufprall spielt die nächste Note einer Melodie.** Fliegt der Ball durch die Lücke eines Rings, zerplatzt der Ring. Sind alle Ringe weg, ist der Ball frei („ESCAPED!“), und das Video blendet zurück in den Anfang (für eine nahtlose Schleife).

Ausgabe: 1080×1920 (9:16), 30 fps, H.264 + AAC-Ton, ca. 24–36 Sekunden.

## Einrichtung

```bash
pip install -r requirements.txt     # numpy + Pillow
# außerdem ffmpeg installieren (apt install ffmpeg / brew install ffmpeg)
```

## Ein Video bauen

```bash
cd werkzeuge
python3 bounce_gen.py songs/jingle-bells.json ausgabe/jingle-bells.mp4
```

Alle Songs auf einmal bauen (4 parallel, landen in `ausgabe/`):

```bash
./alle_bauen.sh
```

Rendern dauert etwa 3–4 Minuten pro Video.

## Ein neues Video mit einem neuen Lied

1. Eine vorhandene Song-Datei kopieren, z. B. `cp songs/fuer-elise.json songs/mein-lied.json`.
2. In der neuen Datei `slug`, `song`, `melody`, `hook`, `sub`, Farben und `wave` anpassen (Felder siehe unten).
3. Einen passenden Seed suchen und eintragen:
   ```bash
   python3 seed_suche.py songs/mein-lied.json --schreiben
   ```
   Der Seed bestimmt die ganze Physik. Gesucht wird einer, bei dem der Ball nach 20–35 s entkommt und die Melodie ganz durchläuft. Seeds anderer Songs werden übersprungen, damit keine zwei Videos gleich aussehen.
4. Bauen: `python3 bounce_gen.py songs/mein-lied.json ausgabe/mein-lied.mp4`

Nur die Physik testen, ohne zu rendern (dauert ca. 1 Sekunde):

```bash
python3 bounce_gen.py songs/mein-lied.json x --sim
# -> {"escaped_at": 21.9, "notes": 47, "melody_len": 47}
```

## Felder einer Song-Datei (`songs/*.json`)

| Feld | Bedeutung |
|---|---|
| `slug` | Dateiname ohne Endung |
| `song` | Name des Lieds (nur zur Info, erscheint nicht im Video) |
| `hook` | Große Zeile oben im Video (wird automatisch kleiner, wenn sie zu lang ist) |
| `sub` | Gelbe Zeile darunter |
| `melody` | Noten, mit Leerzeichen getrennt, z. B. `E5 D#5 C5 Bb4` (siehe „Ton“) |
| `wave` | Klang: `bell`, `piano` oder `pluck` |
| `seed` | Zufallszahl für die Physik (mit `seed_suche.py` bestimmen) |
| `rings` | Anzahl der Ringe (11) |
| `step` | Abstand zwischen den Ringen in Pixeln (36); der innerste Ring hat Radius 110 |
| `gap` | Größe der Lücke in jedem Ring in Grad (52) |
| `palette` | Ringfarben als RGB, werden reihum verwendet |
| `ball` | Ballfarbe (RGB) |
| `bg_top`, `bg_bot` | Hintergrund-Verlauf oben/unten (RGB) |
| `snow` | Fallender Schnee im Hintergrund an/aus |
| `youtube` | Nur Info: Titel, Beschreibung und geplante Zeit des Posts in Buffer; wird beim Bauen nicht benutzt |

Optional (sonst Standardwert): `counter` („Rings left: {}“), `escaped` („ESCAPED!“), `end1` („Did you get it?“), `end2` („Comment the song!“), `tail` (Sekunden nach dem Entkommen bis zur Rückblende, 2.6), `maxdur` (Abbruch nach 45 s), `human` (`true` = Töne klingen legato bis zum nächsten Aufprall, Anschlag schwankt leicht), `chord` (Akkord beim Zerplatzen passend zur Tonart, Standard `C4 E4 G4 C5`).

## Ton: wie aus Aufprallen eine Melodie wird

- **Noten:** `melody` ist eine Liste von Notennamen: Buchstabe `C D E F G A B`, optional `#` (Kreuz) oder `b` (B), dann die Oktave. `A4` = 440 Hz, `C5` = 523,25 Hz. Umrechnung: gleichstufige Stimmung, `f = 440 · 2^((midi − 69) / 12)`.
- **Aufprall = nächste Note:** Jedes Mal, wenn der Ball vom innersten noch vorhandenen Ring abprallt, wird die nächste Note der Liste gespielt. Ist die Liste zu Ende, beginnt sie von vorn. Der Rhythmus entsteht also allein aus der Physik, die Tonhöhen aus der Liste.
- **Instrumente** (in `bounce_gen.py`, Funktion `tone`, alles synthetisch mit Sinuswellen, keine Samples):
  - `bell`: Grundton + leicht verstimmte Oktave (×2,01) + Quinte darüber (×3), jeweils schneller abklingend → Glocke/Glockenspiel.
  - `piano`: Grundton + 2. und 3. Oberton mit schnellem Abklingen, etwas längerer Ausklang → weiches Klavier.
  - `pluck`: 5 Obertöne mit 1/k Lautstärke, höhere klingen schneller ab → gezupfte Saite.
  - Jede Note dauert 0,9 s mit sehr kurzem Anschlag und exponentiellem Ausklingen.
- **Ring zerplatzt:** C-Dur-Akkord (C4, E4, G4, C5, 1,4 s) plus ein kurzes Rauschen als „Knall“.
- **Ball entkommt:** schnelles Arpeggio aufwärts (C5, E5, G5, C6).
- **Mischung:** alles wird zusammenaddiert, auf 90 % Lautstärke normalisiert, die letzten 0,45 s ausgeblendet. Mono, 44,1 kHz, im Video als AAC 192 kbit/s.

## Physik und Bild in Kürze

- Schwerkraft 1100 px/s², 8 Rechenschritte pro Bild. Nach jedem Abprall wird der Ball auf mindestens 720 px/s gebracht und bekommt einen kleinen seitlichen Zufallsstoß (aus dem `seed`), damit es lebendig bleibt. Der Ball wächst pro Aufprall minimal (bis 34 px).
- Die Ringe drehen abwechselnd links/rechts herum, äußere schneller.
- Partikel beim Zerplatzen, kurzer Farbblitz, Leuchten (unscharfe Kopie in ¼ Auflösung), 2-fach Supersampling für glatte Kanten.
- Der Zufall für Schnee und Partikel ist von der Physik getrennt, `--sim` und das fertige Video verhalten sich also identisch.

## Bisherige Songs

| Datei | Lied | Hook | Klang | Seed | Noten | Post (Berlin) |
|---|---|---|---|---|---|---|
| `jingle-bells` | Jingle Bells | 99% can't name this song | bell | 190 | 49 | 03.12. 17:00 |
| `stille-nacht` | Stille Nacht | Name it before the last ring | bell | 88 | 46 | 04.12. 12:00 |
| `ode-an-die-freude` | Ode an die Freude | Only music geniuses get this | piano | 24 | 47 | 04.12. 17:00 |
| `morgen-kommt` | Morgen kommt der Weihnachtsmann (= Twinkle Twinkle) | You've heard this 1000 times | bell | 147 | 42 | 05.12. 12:00 |
| `fuer-elise` | Für Elise | Name this in 3 seconds | piano | 12 | 35 | 05.12. 17:00 |
| `o-tannenbaum` | O Tannenbaum | Guess this Christmas song | bell | 34 | 45 | 06.12. 12:00 |
| `we-wish-you` | We Wish You a Merry Christmas | Comment the song if you get it | pluck | 96 | 30 | 06.12. 17:00 |
| `deck-the-halls` | Deck the Halls | Bet you can't name this one | bell | 48 | 51 | 07.12. 12:00 |
| `beethoven-5th` | Symphony No. 5 "Fate" motif (Beethoven) | Everyone knows these 4 notes. Do you? | piano | 47 | 24 | 12.12. 20:00 |
| `greensleeves` | Greensleeves (English traditional) | A 500-year-old love song, in bounces | pluck | 22 | 24 | 13.12. 12:00 |
| `flight-of-the-bumblebee` | Flight of the Bumblebee (Rimsky-Korsakov) | Can you guess this at bounce-speed? | bell | 149 | 36 | 13.12. 20:00 |
| `bergkoenig` | In der Halle des Bergkönigs | Only 1% know this classic | pluck | 32 | 54 | 07.12. 17:00 |
| `happy-birthday` | Happy Birthday | Everyone knows this song... | pluck | 176 | 25 | 08.12. 12:00 |
| `hark-the-herald` | Hark! The Herald Angels Sing (Mendelssohn, 1840) | Name it before ring 5 | bell | 130 | 63 | 10.12. 17:00 |
| `canon-in-d` | Canon in D (Pachelbel) | You heard this at a wedding | piano | 3 | 48 | 11.12. 12:00 |
| `god-rest-ye` | God Rest Ye Merry Gentlemen (traditional) | Guess it in 3 seconds | pluck | 23 | 64 | 11.12. 17:00 |
| `can-can` | Can-Can / Infernal Galop (Offenbach, 1858) | Name it before it ends | bell | 13 | 49 | 12.12. 12:00 |

Alle Lieder sind gemeinfrei. Die Noten wurden von Hand eingegeben und nicht gegen Notenblätter geprüft; bei *Bergkönig* und dem zweiten Teil von *O Tannenbaum* können einzelne Töne abweichen.

## Weitere Dateien

- `alle_bauen.sh` – baut alle (oder die angegebenen) Songs parallel; Anzahl paralleler Jobs mit `JOBS=2 ./alle_bauen.sh`.
- `seed_suche.py` – findet einen passenden Seed (siehe oben).
- `kanal_grafiken.py` – erzeugt Profilbild und Banner für den YouTube-Kanal: `python3 kanal_grafiken.py <zielordner>`. Nachbau der ursprünglichen Grafiken; die Ringe können leicht anders liegen.
- `prototyp/make_video.py` – die allererste Version (deutsches Jingle-Bells-Video `schneeball-jingle-ringe.mp4`). Feste Werte im Code, Einstellungen über Umgebungsvariablen: `NR=11 STEP=36 DUR=40 GAPDEG=52 SEED=7 python3 prototyp/make_video.py out.mp4`. Nur zur Dokumentation, für neue Videos `bounce_gen.py` benutzen.
- `fonts/Inter-ExtraBold.otf` – die verwendete Schrift (Inter, SIL Open Font License 1.1, siehe `fonts/LICENSE-Inter.txt`). Die Skripte finden sie automatisch.
