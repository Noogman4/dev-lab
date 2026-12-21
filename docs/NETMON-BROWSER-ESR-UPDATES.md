# Firefox-ESR-Updates für den NetMonRoots Browser

Das Laufzeitpaket `netmon-web-browser-esr` hat einen eigenen Update-Weg.
Das NetMon-Komplettpaket enthält weiterhin eine Firefox-Basis. Eine NetMon-Version mit
Unterstützung für das separate Paket wählt beim Browserstart die neuere geprüfte Laufzeit.

## Prüfpaket vorbereiten

```bash
python3 scripts/prepare_netmon_browser_esr.py --output dist/netmon-browser-esr-candidates
```

Der Job liest Mozillas aktuelle ESR-Version und lädt das AMD64-Archiv sowie die
signierten Prüfsummen vom Mozilla-Archiv. Der vorhandene Builder prüft die
Mozilla-Signatur mit dem im Projekt hinterlegten öffentlichen Schlüssel und
prüft den Hash des Archivs vor dem Entpacken. Eine erfolgreich gebaute Version
liegt mit ihrer Prüfsumme in einem eigenen Kandidatenordner. Wiederholte Läufe
verwenden denselben geprüften Kandidaten. Mit `--published-version` lässt sich
die bereits freigegebene ESR-Version angeben, sodass der Job erst für eine
neuere Version ein weiteres Paket baut.

Für einen täglichen Lauf liegen unter `packaging/browser-esr/` eine
systemd-Benutzer-Service- und eine Timer-Vorlage. Ihre Instanz ist der mit
`systemd-escape --path` kodierte absolute Pfad zum Build-Checkout. Der Job
schreibt Kandidaten in das Benutzer-Zustandsverzeichnis
`netmon-browser-esr/candidates`. Auf einem dedizierten Build-System braucht er
Python 3.12 oder neuer, `gpgv` und `dpkg-deb`. Die Vorlagen aktivieren sich
erst, wenn sie im Benutzerdienst installiert und der Timer eingerichtet wird.

## Geprüften Kandidaten signieren

Nach dem Browsertest erzeugt der Freigabelauf aus dem geprüften Paket einen
vollständigen APT-Snapshot. Dafür wird der geprüfte Paket-Hash zusammen mit dem
Fingerabdruck des APT-Signierschlüssels angegeben. Der Build-Job braucht diesen
Schlüssel nicht.

```bash
python3 scripts/build_netmon_browser_apt.py /pfad/zum/geprüften-paket.deb \
  --sha256 GEPRÜFTE_SHA256_PRÜFSUMME \
  --gpg-home /pfad/zum/apt-signierkonto \
  --fingerprint VOLLSTÄNDIGER_APT_SCHLÜSSELFINGERABDRUCK \
  --output dist/netmon-browser-esr-apt
```

Der Snapshot enthält ausschließlich das ESR-Laufzeitpaket, die Paketindizes,
die signierte Datei `InRelease` und den öffentlichen APT-Schlüssel. Lokal kann
derselbe Ablauf mit `--test` und einem temporären Schlüssel verwendet werden.
Die Testquelle erhält einen eigenen APT-Origin. Die signierten Paketlisten
gelten 45 Tage. Wenn in dieser Zeit kein neues Paket erscheint, kann derselbe
freigegebene Paketstand erneut mit frischen Paketlisten signiert werden.

Die Veröffentlichung erfolgt nach Freigabe als vollständiger Snapshot.

## Einmalig auf dem Zielsystem einrichten

Für die spätere Produktivquelle braucht das Zielsystem das aktualisierte
NetMon, den über einen verifizierten Kanal bezogenen öffentlichen Schlüssel und
das einmalig aus der Paketquelle installierte Paket `netmon-web-browser-esr`.
Die URL im folgenden Beispiel ist ein Platzhalter.

```text
Types: deb
URIs: https://example.invalid/netmon-browser-esr/
Suites: esr
Components: main
Architectures: amd64
Signed-By: /etc/apt/keyrings/netmon-browser-esr.gpg
```

Für automatische Installationen kann `unattended-upgrades` diesen Origin nach
separater Freigabe zusätzlich berücksichtigen:

```text
Unattended-Upgrade::Origins-Pattern:: "origin=NetMonRoots Browser ESR,suite=esr,codename=esr";
```

Der Knopf **Auf Firefox-Update prüfen** im Setup zeigt weiterhin die
Mozilla-Version und die Paketverfügbarkeit laut den lokalen APT-Paketlisten.
