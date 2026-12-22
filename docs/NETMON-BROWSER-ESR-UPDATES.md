# Firefox-ESR-Updates für den NetMonRoots Browser

## Direkt von Mozilla aktualisieren

**Einstellungen → Browser → Firefox ESR aktualisieren** fragt das offizielle
Mozilla-APT-Repository ab. NetMon nutzt dafür eine temporäre APT-Konfiguration
wie der Secure Browser. APT prüft die signierten Paketlisten. Der NetMon-Helfer
prüft die Paket-Prüfsumme vor der Installation des originalen `firefox-esr`-DEB.

Beim ersten Wechsel kann NetMon auch dieselbe ESR-Version als Mozilla-Paket
installieren. Polkit fragt nach Administratorrechten. NetMon bereitet die
Browser-Basis aus dem geprüften DEB in einem geschützten Laufzeitordner vor.
Erst wenn APT die erwartete Version meldet, schaltet NetMon auf die vorbereitete
Basis um. Ein abgebrochenes Update lässt die bisherige Auswahl erhalten.

Eine bereits laufende Sitzung verwendet ihre bisherige Basis weiter. Beim
nächsten Browserstart lädt NetMon die neue Version mit dem bestehenden Profil,
der Sandbox, den Richtlinien und dem Downloadordner. Nach einem Systemneustart
räumt der nächste Update-Lauf ältere, inaktive Kopien auf. Die Sperre gilt
nur zwischen privilegierten Update-Vorgängen.

Beim Umstieg von NetMon-Versionen, die direkt aus `/usr/lib/firefox-esr`
starteten, vor dem ersten ESR-Update noch offene Browserfenster der älteren
NetMon-Version schließen.

Der Ablauf benötigt einen installierten NetMon-Build mit ESR-Helfer und Polkit
(`pkexec`). Die temporäre Paketquelle wird nach jedem Lauf aufgeräumt. Mozilla
liefert die fertigen ESR-Updates, die über den Button in NetMon angestoßen werden.

Bei aktivem NetMon-Browser prüft NetMon im Hintergrund den verfügbaren
ESR-Stand und zeigt bei Bedarf einen Hinweis im Browser-Setup. Die Anzeige
berücksichtigt, ob die Firefox-Basis tatsächlich verwendbar ist. Dieselbe
offizielle ESR-Version lässt sich bei einer beschädigten Basis über den
Update-Knopf und die Systemfreigabe reparieren.

NetMon greift für die Verbindung der Browser-Sandbox weiterhin auf den
Host-Resolver und in einer Wayland-Sitzung auf den Host-Compositor zurück.
Der systemweite rkhunter-APT-Hook arbeitet unabhängig vom ESR-Update. Seine
Konfiguration liegt unter `/etc/apt/apt.conf.d/89netmon-rkhunter-reference`.

## Bisheriger NetMonRoots-Paketweg

Das Laufzeitpaket `netmon-web-browser-esr` hat einen eigenen Update-Weg.
Das NetMon-Komplettpaket enthält weiterhin eine Firefox-Basis. Eine NetMon-Version mit
Unterstützung für das separate Paket kann diese Basis weiterhin verwenden.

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
