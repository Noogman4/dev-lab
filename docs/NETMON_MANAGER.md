# Eigenständige NetMon-Verwaltung

Das Paket `netmon-manager` stellt „NetMon verwalten“, `netmon-manage`,
`netmon-install` und `netmon-uninstall` bereit. Es benötigt keine installierte
NetMon-App. Seine eigenen Backup- und Prüfhilfen liegen geschützt unter
`/usr/lib/netmon-manager`; gemeinsam benutzte Dateien gehören nie beiden Paketen.

- **Installieren oder aktualisieren** zeigt noch laufende NetMon-Programme mit
  Namen und Prozess-ID im Terminal. Nach deiner Zustimmung sendet der Assistent
  ein reguläres Beendigungssignal an den Prozess deines Kontos. Hängt das
  Programm weiter, fragt der Assistent erneut, bevor er das Beenden erzwingt.
- Direkt aus dem Projektordner gestartete NetMon-Sitzungen, etwa über
  `python3 app.py`, werden ebenfalls erkannt.
- **Sicherung erstellen** sichert den kompletten NetMon-Ordner oder ausgewählte
  Unterordner an ein externes Ziel und prüft die Sicherung anhand der Prüfsummen.
- **Sicherung prüfen und wiederherstellen …** zeigt nach der Prüfung eine
  Vorschau. Die Übernahme ist erst nach Auswahl im Terminal möglich.
  Abweichende Zieldateien können erhalten bleiben oder nach Sicherung der
  Originale ersetzt werden. Vor beiden Vorgängen NetMon, Radio und Secure
  Browser schließen.
- **Entfernen – Daten behalten:** entfernt die App; Verwaltung und Daten bleiben.
- **Entfernen – Daten löschen:** bisherige Vorschau und Bestätigungen bleiben.
  „NetMon verwalten ebenfalls entfernen“ ist zunächst ausgeschaltet. Erst die
  abschließende Bestätigung entfernt gegebenenfalls beide Pakete.
- **Verwaltung entfernen …:** entfernt nur `netmon-manager`. App, Benutzerdaten
  und externe Sicherungen bleiben erhalten. Neuinstallation der Verwaltung ist
  später mit ihrer Paketdatei möglich.
- Externe Sicherungen werden in keinem dieser Abläufe gelöscht. Vor einer
  Datenlöschung eine eigenständige, geprüfte Sicherung erstellen.

Die einmalige Umstellung von den kombinierten Beta-1/2-Paketen erfordert App
`1.1.22~beta3` oder neuer und das Verwaltungspaket in derselben APT-Transaktion.
`Breaks`/`Replaces` übergeben die bisherigen Verwaltungsdateien an das neue Paket.
Ältere App-Pakete enthalten diese Dateien noch und können nicht gleichzeitig
mit der eigenständigen Verwaltung installiert werden. Kein Erzwingen mit dpkg.

Lokaler Build: `python3 -B scripts/build_netmon_manager_deb.py`.
Das Verwaltungspaket ist ein lokales Testpaket ohne Herausgebersignatur. Die
bestehenden Signatur- und Release-Belegprüfungen werden nicht verändert. Eine
öffentliche gemeinsame Auslieferung beider Pakete ist gesondert vorzubereiten.

Die optionale Bereinigung systemweiter VPN-/Firewall-Einstellungen im bisherigen
Deinstaller bleibt getrennt und ausdrücklich bestätigungspflichtig. „Verwaltung
entfernen“ führt sie nicht aus. Aktive oder ungeklärte Firewall-Transaktionen
blockieren App-Entfernung und App-Installation weiter. Geschützte Prüfhilfen sind
auch verfügbar, wenn die App bereits entfernt wurde.
