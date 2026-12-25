# Debian Packaging Plan

Diese Datei beschreibt die Soll-Struktur fuer `netmon` als `.deb` auf Basis des aktuellen Repository-Stands.

Aktueller dokumentierter Paketstand: `1.1.31` (Endbau zur Abnahme).

Die stabile AMD64-Suite baut auf dem geprüften Paket `netmon_1.1.26_amd64.deb`
mit SHA-256 `3cc275d553aee6f6ca57dccf91c6efc3bf848d12a01eae145efb11891b49f0f0` auf.
Auch gleich benannte Pakete mit anderer Prüfsumme sind ausgeschlossen.
Der Bau prüft eine private Kopie und verwendet diese zum Entpacken.
Die Zielversion muss höher sein. Suite 17 ist als Download gesperrt.

`packaging/component-sources.json` ordnet die Komponenten ihren Git-Commits
und DEB-Prüfsummen zu. Die Suite enthält diese Zuordnung und die Prüfsummen
der überlagerten Dateien in `/usr/share/doc/netmon/` als `component-sources.json`
und `browser-build-inputs.json`.

### Reader-Laufzeit und Sicherheitsupdates

Der Reader enthält eigene Kopien von Systembibliotheken. Ein Systemupdate
ersetzt diese Kopien erst mit einem neuen Reader-Paket. Die Zuordnung zum
Reader-DEB steht in `packaging/reader-runtime.json`. Die Prüfsumme dieser
Datei steht im Eintrag für den Reader in `packaging/component-sources.json`.
Neue AMD64-Suites installieren beide Dateien unter `/usr/share/doc/netmon/`.
Beim Einzelpaket bleibt das Inventar im zugehörigen NetMon-Quellstand.

Für den festgelegten Reader enthält das Inventar die Herkunft der 91
Systembibliotheken, 19 Python-Erweiterungen und 85 Bibliotheken aus Wheels.
Es erfasst die Paketversionen und SHA-256-Werte der Hostdateien einschließlich
der Quellen zu 155 Modulen in `base_library.zip`, den Hash des ganzen Archivs
sowie Python, ensurepip, das pip-Wheel, Git und dpkg. Die Zuordnung der
Python-Quellen erfolgt über die Modulnamen. Der bytegleiche Nachbau des
gesamten Reader-DEBs ist eine eigene Prüfung.

Bei neu erzeugten Inventaren kommen die Python-Quelldateien aus den beiden
Debian-Paketen der Standardbibliothek hinzu. Damit erfasst der Hostvergleich
auch Quellen von Modulen, die im Reader-Programm selbst eingefroren sind.
Die Liste umfasst vorsorglich auch Standardmodule, die der Reader nicht
verwendet. Historische Inventare behalten ihren ursprünglichen Umfang.

Vor dem Nachbau vergleicht das Skript den Bauhost mit diesem Inventar.
Für die Freigabe auf dem gepflegten AMD64-System zuerst die APT-Listen
einschließlich der Sicherheitsquellen aktualisieren und Fehler beim Abruf
klären. Dann beide Prüfungen aus dem NetMon-Verzeichnis ausführen.

```bash
/usr/bin/python3 -IB scripts/netmon_reader_runtime.py --check-host
/usr/bin/python3 -IB scripts/netmon_reader_runtime.py --check-updates
```

Beim Website- und Update-Bau setzt der Release-Snapshot `NETMON_RELEASE_COMMIT`.
Dann vergleicht die Vorprüfung die erfassten Debian-Pakete mit dem lokalen
APT-Index. Bei einer neueren oder fehlenden Version bricht sie ab. Für einen
lokalen Metadatencheck ohne Release-Snapshot entfällt die APT-Abfrage.
Der Vergleich lädt keine Listen und bewertet weder die Aktualität der
Quellen noch einzelne Sicherheitsmeldungen. `--package-only` bleibt auf
Metadaten beschränkt. Ein historischer Offline-Nachbau bleibt möglich,
sofern die geprüfte Bauumgebung noch vorhanden ist.

**Auslöser für einen Neubau** sind verfügbare Sicherheitsupdates für
mitgelieferte Bibliotheken, Python oder Wheels. Bei einer entsprechenden
Sicherheitsmeldung den Reader sofort prüfen, auch zwischen NetMon-Releases.
Das gilt insbesondere für OpenSSL und Python. Bei anderen Versionsänderungen
zuerst deren Auswirkungen klären. Interpreter, Systempakete und betroffene
Wheels in der isolierten Bauumgebung aktualisieren. Den Reader mit höherer
Debian-Version neu bauen und die neuen Eingaben separat prüfen. Erst nach
Überprüfung der geänderten Dateien und Versionen die Pins übernehmen.

Für eine neue, bereits im Arbeitsstand gepinnte Reader-Eingabe erzeugt
dieser Befehl einen Vorschlag für das Inventar. Er verändert keine Pins.

```bash
/usr/bin/python3 -IB scripts/netmon_reader_runtime.py --inventory "$WHEELS" "$READER_REPO" > "$NEUES_INVENTAR"
```

Nach Prüfung das Inventar und seinen SHA-256-Wert gemeinsam übernehmen,
den unabhängigen Nachbau wiederholen und Suite sowie Reader-Einzelpaket
erneut bauen, signieren und als Upgrade testen. Prüfprotokolle und
Paketversionen zum Release archivieren. Die Liste der Pakete ersetzt kein
Archiv des Bausystems. Für den langfristigen Nachbau ist weiterhin eine
festgehaltene Bauumgebung einschließlich der Zorin-Pakete erforderlich.

#### Sicherheitsneubau des Readers

Für ein Update der Systembibliotheken den geprüften Reader-Commit, seinen
lokalen Tag und die Wheels beibehalten. Die betroffenen Debian-Pakete auf
dem isolierten Bausystem aktualisieren. Der folgende Aufruf erstellt einen
privaten Prüfvorschlag. Das Ziel muss neu sein, sein Elternordner existieren.

```bash
/usr/bin/python3 -IB scripts/build_netmon_reader_update.py \
  "$READER_REPO" "$WHEELS" "$VORSCHLAG" --revision 1
(cd "$VORSCHLAG" && sha256sum -c SHA256SUMS)
```

Die erste Revision nach dem bisherigen Git-Datumsformat ist 1. Für jeden
weiteren verteilten Bau eine neue, größere Zahl reservieren. Vom zuletzt
übernommenen Stand ausgehen. Parallele Prüfvorschläge aus derselben Basis
teilen keinen Zähler. Die Nummer steht in `0.1.0~dev0+reader.N.gCOMMIT`
vor der Git-Kennung. Beide Paketvarianten müssen laut dpkg höher sein.
Neue Quellen oder Wheels erfordern eine eigene Prüfung und neue Pins.

1. In `changes.json` die Hostpakete, Laufzeitdateien und beide DEBs prüfen.
   Der Vergleich umfasst Inhalt, Typ, Rechte, Eigentümer, Gruppe und Linkziel.
   Unveränderte Laufzeitdateien belegen nur eine Bauprobe.
2. `proposal/` enthält die zwei DEBs, Inventar, Pins und Downloadseiten
   unter ihren relativen Projektpfaden. Die Ordner r3 und r4 bezeichnen
   Ablageorte. Die Version steht im Paket. Den bisherigen Stand archivieren.
   Die Dateien erst nach Gegenprüfung in eine getrennte Baukopie übernehmen.
3. Beide Komponenten und Einzelpakete erneut bauen und byteweise vergleichen.
   Die Suite höher als die letzte verteilte NetMon-Version nummerieren.
   Den Suite-Bau aus der geprüften Basis 1.1.26 durchführen. Die eingebettete
   Reader-Version in `Provides` und `Replaces` sowie das Inventar kontrollieren.
4. Vor Freigabe den signierten Stand in der VM als Upgrade von Suite und
   Einzelpaket testen. Die geladene Bibliothek prüfen und einen Reader-Start
   mit vorhandenen Daten, Sicherung und Wiederherstellung durchführen.

#### Tägliche Prüfung zwischen Releases

Auf dem gepflegten Baukonto können die beiden Benutzervorlagen aus
`packaging/maintenance/` unter `~/.config/systemd/user/` eingerichtet
werden. Die Instanz bezeichnet den absoluten Pfad eines vertrauenswürdigen
Checkouts. Nach bewusster Einrichtung den Timer im Benutzerkonto aktivieren.

```bash
instanz=$(systemd-escape --path "$(pwd -P)")
systemctl --user daemon-reload
systemctl --user enable --now "netmon-reader-check@$instanz.timer"
journalctl --user -u "netmon-reader-check@$instanz.service"
```

Der Timer holt verpasste Läufe beim nächsten Start des Benutzermanagers
nach. Der Dienst prüft die APT-Paketstände und den Bauhost unabhängig
voneinander. Er meldet auch, wenn die APT-Erfolgsmarke fehlt, älter als
48 Stunden ist oder in der Zukunft liegt. Jeder Fehler steht im Journal
und lässt den Dienst fehlschlagen. Die Release-Pflege aktualisiert die
APT-Listen und prüft die Wheels gesondert.

### Komponenten offline nachbauen

Im NetMon-Checkout auf dem geprüften AMD64-Bausystem mit Python 3.12,
venv, Git und dpkg die beiden lokalen Git-Repositories und das Verzeichnis
mit allen in `packaging/component-wheels.sha256` gelisteten Wheels angeben.
Das Ausgabeverzeichnis muss neu sein.

```bash
bash scripts/rebuild_netmon_components.sh "$READER_REPO" "$BROWSER_REPO" "$WHEELS" "$NEUE_AUSGABE"
```

Der Nachbau liest die Commits mit `git archive`. Er prüft die Wheels vor der
Installation in temporäre Python-Umgebungen. PyInstaller übernimmt die
Qt-Bibliotheken aus einem separaten Verzeichnis als reguläre Dateien.
RECORD-Einträge für externe pip-Starter entfallen, weil sie vom temporären
Pfad abhängen. Der Vergleich mit den DEB-Prüfsummen ist verbindlich.
Abweichungen bei Systembibliotheken oder Werkzeugen können andere Bytes ergeben.
In diesem Fall zuerst die Unterschiede untersuchen. Für einen Release sind
ein sauberer NetMon-Commit, der signierte Paketbau und die praktische Abnahme erforderlich.

`scripts/build_netmon_deb.sh` bleibt für lokale Einzelpakete verfügbar.
Das Installationspaket der Website enthält auch den Secure Browser,
den Linux Command Reader und die zur Suite gehörende Browser-Laufzeit.

Der stabile Build ersetzt die mitgebrachte Firefox-Laufzeit durch die
geprüfte Mozilla-ESR-Version. Die Release-Eingaben für den gebündelten
Firefox stehen in `packaging/release-assets.sha256`. Ein unabhängiges
Sicherheitsupdate für den internen Browser kann als Paket
`netmon-web-browser-esr` gebaut werden.

```bash
python3 scripts/build_netmon_browser_runtime_deb.py 153.9.0esr \
  --source dist/netmon-firefox-esr/153.9.0esr \
  --output /tmp/netmon-web-browser-esr_153.9.0esr+netmon1_amd64.deb
```

Der Quellordner enthält das offizielle englische Linux-amd64-Archiv und
die Dateien `SHA256SUMS` und `SHA256SUMS.asc` der gleichen Mozilla-Version.
Der interne Browser prüft beide installierten Laufzeiten und wählt die
neuere beim nächsten Start.

Der tägliche Build-Job und das signierte APT-Repository sind in
[Firefox-ESR-Updates für den NetMonRoots Browser](NETMON-BROWSER-ESR-UPDATES.md)
beschrieben.

## Ziel

Die `.deb` soll die startfaehige NetMon-Anwendung enthalten, inklusive aller zur Laufzeit benoetigten Python-Module aus dem Repo, der Desktop-Integration und der statischen App-Daten. Entwicklungsdateien, Tests, Backups und Build-Artefakte gehoeren nicht ins Paket.

## Vorgeschlagene Paketstruktur

### Debian-Metadaten

- `DEBIAN/control`
- `DEBIAN/postinst`
- `DEBIAN/prerm`

### Starter und Desktop-Integration

- `/usr/bin/netmon`
- `/usr/bin/netmon-uninstall`
- `/usr/share/applications/netmon.desktop`
- `/usr/share/applications/netmon-uninstall.desktop`
- `/usr/share/icons/hicolor/256x256/apps/netmon.png`

### Applikationscode

Basisziel: `/usr/lib/netmon/netmon/`

Direkt unter `/usr/lib/netmon/netmon/`:

- `__init__.py`
- `__main__.py`
- `main.py`
- `app.py`
- `netmon_ops.py`
- `netmon_network_service.py`
- `netmon_state_coordinator.py`
- `netmon_security_parser.py`
- `netmon_security_store.py`
- `netmon_projectm_sidecar.py`
- `netmon_radio_app.py`
- `netmon_radio_core.py`
- `linux-befehle.csv`

Unterverzeichnisse, die komplett mitgenommen werden sollen:

- `/usr/lib/netmon/netmon/config/`
- `/usr/lib/netmon/netmon/core/`
- `/usr/lib/netmon/netmon/features/`
- `/usr/lib/netmon/netmon/lang/`
- `/usr/lib/netmon/netmon/modules/`
- `/usr/lib/netmon/netmon/services/`
- `/usr/lib/netmon/netmon/ui/`

## Statische Daten und Assets

### Mitliefern

- `/usr/share/netmon/assets/log-pics/`
  - Quelle: `tools/Log-Pics/`
  - Zweck: Seed-Bilder fuer Log-/Overlay-Funktionen

- `features/Code-the-Classics.zip`
  - Zielpfad: `/usr/lib/netmon/netmon/features/Code-the-Classics.zip`
  - Soll offiziell Teil des Pakets sein

- projectM-Presets
  - Sollen offiziell mit ausgeliefert werden
  - Quellen:
    - `tools/MD2 Presets Edited for projectM 4.x/`
    - optional zusaetzlich ausgewaehlte Inhalte aus `tools/mdpresets/`, falls wir diese kuratieren wollen
  - Aktueller Paketpfad: `/usr/lib/netmon/tools/`
  - Hintergrund: Der Laufzeitcode sucht die gebuendelten Preset-Quellen aktuell repo-relativ unter `tools/`

### Optional mitliefern

- derzeit nichts weiter

## Nicht in die `.deb`

- `tests/`
- `backups/`
- `dist/`
- `.venv/`
- `venv/`
- `__pycache__/`
- `.pytest_cache/`
- `.ruff_cache/`
- Repo-interne Hilfsskripte ausser dem eigentlichen Paket-Build
- alternative Icons und Dev-Artefakte ohne Laufzeitbezug

## Abhaengigkeiten

Die bisherige `control`-Datei im Build-Skript ist zu schmal und teilweise veraltet. Sie basiert noch auf einem kleineren Altpaket.

### `Depends`

Diese Abhaengigkeiten sind fuer einen normalen GUI-Start plausibel und sollten als erste Zielmenge gelten:

- `python3`
- `python3-tk`
- `python3-psutil`
- `python3-pil`
- `python3-pil.imagetk`
- `udisks2`
- `cryptsetup`

### `Recommends`

Diese Tools werden laut Code aktiv genutzt, sind aber eher Feature-bezogen als fuer den nackten Start zwingend:

- `network-manager`
- `systemd-resolved`
- `dnsutils`
- `wireguard-tools`
- `ufw`
- `traceroute`
- `mtr`
- `nmap`
- `iproute2`
- `iftop`
- `htop`
- `lynis`
- `rkhunter`
- `clamav`
- `clamav-freshclam`
- `speedtest-cli`
- `mpv`
- `whois`

### `Suggests`

Diese Komponenten sind optional oder eher Zusatzfunktionen:

- `projectm`
- `projectm-pulseaudio`
- `wireshark`
- `tshark`
- `python3-pypdf2`
- `python3-docx`
- `python3-pygame`
- `python3-pgzero`

## Hinweise zur Python-Laufzeit

- `requirements.txt` nennt aktuell `psutil` und `PySide6`.
- Der aktuelle Startpfad `python -m netmon` laeuft aber ueber `netmon/main.py` und `netmon/app.py`, die auf `tkinter` setzen.
- `Pillow` wird im Startpfad fuer Bildfunktionen verwendet.
- `requests` ist derzeit nicht hart erforderlich, weil der Online-Service auf `urllib` zurueckfallen kann.
- `PySide6` wirkt nach heutigem Stand nicht wie eine Kernabhaengigkeit des Debian-GUI-Starts von `netmon`.

## Konsequenz fuer den Builder

Der aktuelle Builder in `scripts/build_netmon_deb.sh` sollte von einer Datei-fuer-Datei-Auswahl auf eine bewusst gepflegte Paketliste umgestellt werden.

Stand `1.1.18`:

- `scripts/build_netmon_deb.sh` liefert bereits eine explizite Datei-/Ordnerliste.
- `udisks2` und `cryptsetup` sind fuer den installierten LUKS-/Mount-Pfad als `Depends` hinterlegt.
- Die AppStream-Datei `packaging/netmon.metainfo.xml` wird mit ausgeliefert, damit Software-Center die Lizenz korrekt erkennen.
- Privater Laufzeitcode liegt Debian-konform unter `/usr/lib/netmon`; gemeinsame Assets liegen unter `/usr/share/netmon`.
- Paketdokumentation, Copyright und komprimierter Changelog liegen unter `/usr/share/doc/netmon`.
- Manpages, `md5sums`, normalisierte Dateirechte und ein auf 256 x 256 skaliertes Hicolor-Icon werden beim Build erzeugt.

Empfohlene Richtung:

1. Vollstaendige Laufzeit-Unterpakete `config`, `core`, `features`, `lang`, `modules`, `services`, `ui` uebernehmen.
2. Die benoetigten Top-Level-Dateien aus `netmon/` explizit kopieren.
3. Assets getrennt unter `/usr/share/netmon/assets/` ablegen.
4. `Depends`, `Recommends` und `Suggests` aus der aktuellen Feature-Registry in `netmon/app.py` ableiten.
5. Tests und Repo-Ballast explizit ausschliessen, statt implizit wegzulassen.

## Festgelegte Entscheidungen

- `Code-the-Classics.zip` wird standardmaessig im Paket enthalten sein.
- projectM-Presets werden offiziell mit ausgeliefert.
- Konfigurations-Defaults bleiben direkt im Paket unter `netmon/config/`.
- Es wird nur `netmon` als Produktpaket gepflegt.
- `netmon.png` ist das Hauptprogramm-Icon.
- `netmon-radio.png` ist das Radio-spezifische Icon.

## Deinstaller-Stand

Der aktuelle Paketstand liefert `netmon-uninstall` als eigenen Launcher und CLI-Weg mit aus.

Der Deinstaller fragt optional per `y/n` ab:

- Paket entfernen
- Launcher-/Menue-Reste entfernen
- Benutzerdaten und Dokumente entfernen
- installierte Secure Browser separat entfernen oder standardmaessig behalten
- NetMon-VPN-/WireGuard-Reste entfernen
- alle Profile unter `/etc/wireguard` auf Testsystemen entfernen
- NetMon-NetworkManager-WireGuard-Connections entfernen
- DNS-/DoT-/NetworkManager-Reste zuruecksetzen
- UFW zuruecksetzen
- optionale Test-Abhaengigkeiten purgen

Hinweis:

- Die aggressive Option fuer `/etc/wireguard` ist bewusst nur als Testsystem-Option gedacht.
- Die normale NetMon-VPN-Bereinigung versucht weiterhin, NetMon-bezogene Reste gezielt statt pauschal zu entfernen.

## `netmon-dark`

`netmon-dark` sollte nicht als separates Debian-Paket weitergefuehrt werden.

Begruendung:

- Der Dark Mode ist bereits im Hauptprogramm eingebaut.
- In `netmon/app.py` sind `LIGHT_THEME`, `DARK_THEME`, `BEIGE_THEME` und `POP_THEME` direkt Teil von `THEMES`.
- `netmon/main.py` unterstuetzt bereits `--theme`.
- `scripts/build_netmon_dark_deb.sh` startet nur einen separaten Test-Launcher `python3 -m netmon.dark_test`.

Konsequenz:

- `netmon-dark` ist als historischer Test-/Migrationspfad zu behandeln.
- Fuer die Debian-Auslieferung sollte nur `netmon` gebaut werden.
- Falls gewuenscht, koennen wir den separaten `netmon-dark`-Builder spaeter entfernen oder archivieren.
