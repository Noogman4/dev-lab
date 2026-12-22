# Secure Browser – Standalone-Anleitung

Secure Browser verwaltet getrennte Firefox-Profile. Du legst pro Profil eine
Startseite, erlaubte Domains und die Regeln für Cookies, Logins und weitere
Browserfunktionen fest. Diese Anleitung beschreibt das eigenständige AMD64-Paket
`netmon-secure-browser-standalone` in Version `0.1.0~local2+standalone2`.

## Installation und Start

1. Öffne die [NetMonRoots-Downloadseite](https://netmonroots.com/downloads.html)
   und lade bei **Secure Browser** die Datei `secure-browser-amd64.deb` herunter.
2. Öffne die DEB im Dateimanager und wähle in Zorin Software **Installieren**.
3. Starte **Secure Browser** aus dem Zorin-Menü. Die Profilverwaltung öffnet
   sich. Unter **Übersicht** findest du den Systemstatus, die erkannte
   Firefox-Basis und die Anzahl vorhandener Profile.

| Ansicht | Aufgabe |
|---|---|
| **Übersicht** | Status der Komponenten und vorhandenen Profile prüfen. |
| **Profile** | Firefox starten, Details lesen, Regeln bearbeiten und Profile entfernen. |
| **Neuer Browser** | Ein neues Profil einrichten und zur Prüfung vorbereiten. |
| **Einstellungen** | Firefox-Basis, Updates, Sicherung und Wiederherstellung verwalten. |
| **Info** | Informationen zur Anwendung öffnen. |

## Firefox-Basis einrichten

Wenn **Übersicht** noch keine verwendbare Firefox-Basis anzeigt, öffne
**Einstellungen → Firefox-Basis einrichten → Firefox ESR herunterladen und
einrichten**. Warte auf die Rückmeldung. Für einen passenden entpackten
Firefox-Programmordner gibt es **Lokale Firefox-Quelle verwenden**.

Unter **Einstellungen → Firefox-Updates prüfen …** kannst du für die lokal
eingerichtete Basis nach Updates suchen und das angebotene Update prüfen.
**Beim Start automatisch nach Firefox-Updates suchen** steuert die automatische
Prüfung. Bei einer von NetMon verwalteten Basis siehst du den Status in
**Einstellungen**.

## Profil erstellen und öffnen

Wenn mehrere Profile denselben Downloadordner nutzen sollen, aktiviere beim
Anlegen oder unter **Profil → Bearbeiten** die Option **System-Downloadordner
für dieses Profil freigeben**. Prüfe die Vorschau, wende die Änderung an und
starte das Profil neu. Firefox verwendet dann den in Linux eingestellten
Downloadordner unter deinem Home-Verzeichnis. Andere Profile verwenden
weiterhin ihren eigenen Downloadordner. Die Freigabe erlaubt dem gewählten
Profil auch, vorhandene Dateien im System-Downloadordner zu lesen und zu ändern.

Für Uploads, etwa im cPanel-Dateimanager, aktiviere **Systemordner für Uploads
freigeben**. Mit **Ordner auswählen** kannst du mehrere eigene Ordner unter
deinem Home-Verzeichnis hinzufügen. Prüfe die Vorschau, speichere die Änderung
und starte das Profil neu. Im Firefox-Dateidialog findest du die Freigaben unter
**Persönlicher Ordner → Uploads**. Firefox hat dort Leserechte. Mit **Ordner
entfernen** nimmst du einzelne Freigaben zurück. Durch Abschalten der Checkbox
entfernst du alle Uploadfreigaben für den nächsten Start.

1. Öffne **Neuer Browser**. Wähle einen Namen, eine Ziel-Webseite und die
   Domains, die dieses Profil benötigt.
2. Du kannst eine Kategorie und eine Service-Vorlage auswählen oder mit
   **Preset importieren** eine eigene Profilvorlage einlesen. Prüfe danach die
   ausgefüllte Webseite und die Domainliste.
3. Wähle unter **Sicherheitsprofil** die Grundeinstellungen für den Zweck des
   Profils. Prüfe die einzelnen Optionen darunter.
4. Klicke **Dry-Run vorbereiten**. Das ist die Vorschau. Kontrolliere die
   geplanten Einstellungen und bestätige erst dann **Profil erstellen**.
5. Wechsle zu **Profile** und wähle am passenden Eintrag **Browser starten**.
   Ab jetzt arbeitest du im zugehörigen Firefox-Profil.

Eine Vorlage liefert Startwerte. Bei einem Dienst, der als **in Prüfung**
gekennzeichnet ist, kann sich die passende Domainliste noch ändern. Prüfe
Login, Hauptseite und benötigte Funktionen mit dem angelegten Profil.

## Sicherheitsprofile und Webseiten

| Sicherheitsprofil | Vorgaben |
|---|---|
| **Standard** | Website-Filter aktiv, Cookies und Firefox-Passwortspeicher standardmäßig erlaubt. |
| **Streng** | Website-Filter aktiv, Cookie-Persistenz und Firefox-Passwortspeicher deaktiviert. |
| **Medien** | Voreinstellung für Streaming, mit optionaler Hardwarebeschleunigung. Die Wiedergabe hängt auch von Dienst, Firefox und Rechner ab. |

In **Neuer Browser** und **Bearbeiten** findest du die Optionen für das
jeweilige Profil:

- **Website-Filter aktivieren** begrenzt die erlaubten Webseiten anhand der
  Profilregeln. Unter **Details** siehst du die gespeicherte Domainliste.
  Vergleiche bei einer blockierten Anmeldung die Adresse mit dieser Liste.
- **Nur-HTTPS-Modus aktivieren** ist für neue Profile vorausgewählt.
- **DNS über HTTPS für dieses Profil verwenden** ist standardmäßig aus. Nach
  dem Aktivieren wählst du Quad9 oder Cloudflare. Firefox ab ESR 128 verwendet
  den gewählten Anbieter für DNS-Anfragen von Webseiten. Bei einem Ausfall
  schlägt deren Auflösung fehl. Für interne VPN-Namen und lokale DNS-Filter
  lässt du die Option aus, damit das Profil System-DNS verwendet. Die Auswahl
  gilt ab dem nächsten Browserstart.
- **Cookies behalten** und **Login-/Passwortspeicher erlauben** steuern
  unterschiedliche Dinge. Die Cookie-Einstellung beeinflusst Anmeldesitzungen.
- **Verlauf beim Schließen löschen** betrifft den Surf- und Download-Verlauf
  beim vollständigen Beenden. **Benachrichtigungsanfragen blockieren** steuert
  Anfragen von Webseiten.
- **uBlock Origin** kann als verwaltete Erweiterung pro Profil aktiviert werden.
- **Kinderschutz-Passwort verlangen** steht beim Anlegen zur Verfügung.
  **USB-Sicherheitsschlüssel (YubiKey) erlauben** und **WebRTC für dieses
  Profil erlauben** sind eigene Freigaben pro Profil.

Die Profile trennen Browserdaten wie Cookies und Sitzungen. Die Auswahl der
erlaubten Domains bleibt deshalb auch bei Service-Vorlagen Teil deiner
Profilkonfiguration.

## Bestehende Profile verwalten

Schließe bei einer geplanten Änderung zuerst die Firefox-Fenster des
betreffenden Profils.

| Menüpfad | Funktion |
|---|---|
| **Profile → Bearbeiten → Update-Dry-Run vorbereiten → Profil aktualisieren** | Startseite, Domainliste, Sicherheitsprofil und verfügbare Optionen prüfen und übernehmen. |
| **Profile → Details → Reparatur pruefen → Profil reparieren** | Verwaltete Start- und Konfigurationsdateien nach Vorschau wiederherstellen. |
| **Profile → Details → Rename Preview vorbereiten → Profil umbenennen** | Den Namen mit Vorschau ändern und die Starter aktualisieren. |
| **Profile → Details → Preset exportieren** | Die Profilkonfiguration als `.sbprofile.json` für spätere Neuanlagen speichern. |
| **Profile → Entfernen** | Zeigt die Löschvorschau. Die Bestätigung entfernt das Profil mitsamt seinen Browserdaten. |

**Bearbeiten**, **Reparieren** und **Umbenennen** erhalten die vorhandenen
Browserdaten des Profils. **Details** zeigt dir unter anderem den Profilpfad,
den Startstatus und die verwalteten Dateien. Prüfe bei Meldungen dort zuerst
das betroffene Profil.

## Sicherungen und Daten

**Einstellungen → Sicherung erstellen** exportiert Profileinstellungen in
eine `.sbbackup.json`-Datei. Unter **Sicherung einspielen** wählst du diese
Datei und prüfst die Vorschau für die neu zu erstellenden Profile. Nach der
Wiederherstellung meldest du dich bei den Diensten erneut an.

Ein **Preset** enthält die Einstellungen eines Profils als Vorlage.
Eine **Sicherung** bündelt die Profileinstellungen für eine spätere
Wiederherstellung. Cookies, gespeicherte Anmeldungen, Browserverlauf und
eigene Downloads gehören nicht zu diesem Einstellungs-Export.

Den tatsächlichen Profilpfad siehst du unter **Profile → Details**. Standardmäßig
liegt die Anwendungsablage unter `~/.local/share/secure-browser`. Downloads
eines geschützten Profils findest du im Ordner `downloads` dieses Profils.
Kopiere Dateien, die du behalten möchtest, vor **Profile → Entfernen** heraus.

## Deinstallation und Hilfe

Zum Entfernen der Standalone-App unter Zorin öffnest du **Software → Installiert
→ Secure Browser → Deinstallieren**. Dieser Weg entfernt das Debian-Paket.
Profile mit ihren persönlichen Browserdaten verwaltest du in der App.

- **Browser starten ist deaktiviert:** Prüfe unter **Übersicht** die
  Firefox-Basis und unter **Profile → Details** den Startstatus des Profils.
- **Die Dienstseite oder die Anmeldung bleibt hängen:** Prüfe Ziel-Webseite und
  Domainliste über **Profile → Bearbeiten**. Kontrolliere Änderungen in der
  Update-Vorschau.
- **Ein Profil hat keinen Ton:** Prüfe die Audioausgabe des Desktops und den
  Hinweis beim Profilstart. Bei einem ausgefallenen privaten Audio-Dienst kann
  das Profil geschützt ohne Ton starten.
- **USB-Sicherheitsschlüssel fehlt:** Prüfe die Freigabe am
  Profil. Stecke den vorgesehenen FIDO-Schlüssel vor dem nächsten Start ein.

## Schlagwortregister

- **Browser starten, Dienstvorlage, Dry-Run, Whitelist** → [Profil erstellen und öffnen](#profil-erstellen-und-öffnen)
- **Cookies, HTTPS, Medien, Passwörter, Streng, uBlock Origin, YubiKey** → [Sicherheitsprofile und Webseiten](#sicherheitsprofile-und-webseiten)
- **DEB, Zorin-Menü** → [Installation und Start](#installation-und-start)
- **Downloads, Profilordner, Sicherung, Wiederherstellung** → [Sicherungen und Daten](#sicherungen-und-daten)
- **Firefox ESR, Updates** → [Firefox-Basis einrichten](#firefox-basis-einrichten)
- **Preset exportieren, Profil entfernen, Reparatur, Umbenennen** → [Bestehende Profile verwalten](#bestehende-profile-verwalten)

Zum Aufruf aus der Suite siehe [Secure Browser im NetMon-Benutzerhandbuch](USER_GUIDE.md#secure-browser).
