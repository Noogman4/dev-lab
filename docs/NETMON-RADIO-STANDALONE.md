# NetMon Radio – Standalone-Anleitung

NetMon Radio spielt Internetradio und lokale Audiodateien ab. Du kannst Sender
verwalten, Mitschnitte durchsuchen, Playlists speichern und Musik mit projectM
visualisieren. Diese Anleitung beschreibt das eigenständige AMD64-Paket
`netmon-radio` in Version `1.1.22+radio11`.

## Installation und Start

1. Öffne die [NetMonRoots-Downloadseite](https://netmonroots.com/downloads.html#netmon-radio)
   und lade bei **NetMon Radio** die Datei `netmon-radio-amd64.deb` herunter.
2. Öffne die DEB im Dateimanager und wähle in Zorin Software **Installieren**.
3. Öffne **NetMon Radio** im Zorin-Menü. Nach der Startanimation erscheint das
   Radiofenster. Weitere Starts holen das offene Radio in den Vordergrund.
4. Wähle im Tab **Radio** einen Sender und klicke **Start**. Mit **Stop** beendest
   du die Wiedergabe.

Wenn NetMon meldet, dass das Radio bereits integriert läuft, beende zuerst
laufende Mitschnitte. Wechsle in NetMon zu **Tools → Radio → Radio lösen**.
Du kannst das ausgelöste Fenster weiterverwenden. Vor einem Start aus dem
Zorin-Menü schließt du ein gegebenenfalls bereits geöffnetes Radiofenster.

## Radio und Senderverwaltung

| Menüpfad | Funktion |
|---|---|
| **Radio → Alle Sender / ★ Favoriten** | Zwischen vollständigem Katalog und Favoriten wechseln. Die Suche grenzt die aktuelle Liste ein. |
| **Radio → Filter …** | Kategorien, Land und Mindestbitrate wählen. Über **Filter übernehmen** anwenden. |
| **Radio → Senderliste → Rechtsklick** | Abspielen, Favoriten verwalten, Stream-URL kopieren oder einen Sender bearbeiten. |
| **Sender verwalten → Senderdatei importieren** | Eine unterstützte XSPF-, M3U- oder PLS-Senderliste einlesen. |
| **Sender verwalten → Datenbanken → Datenbank aktualisieren** | Gewählte Online-Quellen abrufen. Die Importzusammenfassung zeigt übernommene, übersprungene und doppelte Einträge. |
| **Sender verwalten → Erreichbarkeit prüfen** | Die sichtbaren Sender prüfen, wenn Streams aussetzen oder sich eine Stream-URL geändert hat. |
| **Aufnahme- und Radioeinstellungen → Senderliste** | Die sichtbaren Tabellenspalten auswählen. |

Unter **Sender verwalten → Zufallssender** kannst du automatisch zwischen
passenden Sendern wechseln. Die Einstellungen erreichst du über **⋯**. Lege
unter **Wechsel nach (Minuten)** das Intervall fest und kontrolliere deine
Senderfilter. Unter **Verlauf** siehst du die zuletzt ausgewählten Sender und
ihren Status. Während einer Aufnahme bleibt der Sender fest.

Unter **Steuerung & EQ** regelst du Lautstärke, Bass, Mitten und Höhen.
**Miniplayer** öffnet die kompakte Steuerung.

## Aufnahmen und Suche

1. Öffne **Aufnahme- und Radioeinstellungen → Speicherort für Aufnahme**.
   Wähle den Speicherort und entscheide, ob **Aufnahmen in Unterordnern pro
   Sender speichern** aktiv sein soll.
2. Klicke den gewünschten Sender mit der rechten Maustaste an und wähle
   **Aufnahme starten**. Kontrolliere den Status im Player.
3. Wähle **Aufnahme stoppen** und warte auf den Abschluss. Öffne danach
   **Aufnahmen** oder **Aufnahmeordner öffnen**.

Im Tab **Aufnahmen** durchsucht der Katalog den ausgewählten Aufnahmeordner mit
seinen Unterordnern. **Suche** findet Dateinamen, Sender und Ordner. Wenn ein
Titelverlauf vorliegt, kannst du auch nach Liedtitel oder Interpret suchen.
Ein Liedtreffer verweist auf die zugehörige Aufnahme.

Mit **Sender / Ordner** und **Alle Zeiträume** grenzt du die Treffer weiter ein.
Zur Auswahl stehen die letzten 7, 30 oder 365 Tage. **Aktualisieren** liest
den Aufnahmeordner nach neuen Mitschnitten erneut ein. Esc im Suchfeld setzt
Suche und Filter zurück.

Für parallele Mitschnitte wählst du bei den gewünschten Sendern per Rechtsklick
**Zur Mehrfachaufnahme hinzufügen**. Öffne **Aufnahmen → Mehrfachaufnahme …**,
prüfe die Auswahl mit bis zu zehn Sendern und stelle die maximale Aufnahmedauer
ein. **Prüfen & starten** prüft unter anderem Verbindung und Encoder. Kontrolliere
die Statuszeile jedes Senders. Mit **Sender stoppen** beendest du einen
Mitschnitt, mit **Alle stoppen** die ganze Gruppe. Warte vor dem Schließen des
Radios oder dem Aushängen des Aufnahmeziels auf die Abschlussmeldungen.

## Lokale Medien und Playlists

Unter **Lokale Medien → Medienordner wählen** öffnest du deine Musiksammlung.
Die Pfeile wechseln das Verzeichnis. **Pfad öffnen** zeigt es im Dateimanager.
Wähle eine Audiodatei zum Abspielen oder füge sie über **Rechtsklick → Zur
Playlist hinzufügen** zu einer Wiedergabeliste hinzu.

Im Tab **Playlist** kannst du Einträge abspielen, **Entfernen** oder die
**Playlist leeren**. **Playlist speichern** sichert die Zusammenstellung.
**Playlist laden** öffnet sie wieder. Die Liste verweist auf die Audiodateien
an ihrem Speicherort. Verschobene Dateien musst du erneut hinzufügen.

## Visualisierung und Presets

Das Standalone-Paket bringt die projectM-Engine und den Preset-Manager mit.
Die visuellen Vorlagen lädst du bei Bedarf separat.

1. Öffne **Visualisierung → Preset-Manager**.
2. Klicke **Rund 50.000 MilkDrop-Visualisierungen herunterladen (SourceForge)**.
   Speichere das angebotene Archiv `mdpresets.zip` im Browser.
3. Wähle im Preset-Manager **Lokales ZIP-Paket importieren** und öffne das ZIP.
   Für eine vorhandene Sammlung kannst du **Eigenen Preset-Ordner importieren**
   wählen.
4. Warte auf die Importmeldung. Der grüne Ladebalken zeigt den Fortschritt.
   **In der Bibliothek** ist die Anzahl verfügbarer Vorlagen. **In projectM
   geladen** bezieht sich auf die laufende Visualisierung.
5. Starte einen Sender oder einen lokalen Titel und wähle **Visualisierung →
   projectM starten**. Wenn projectM beim Import schon offen war, verwende
   zuerst **projectM stoppen** und starte es erneut.

Erkennt der Import eine identische Sammlung, verwendet er den vorhandenen
Bestand. Wenn sich eine gleichnamige Sammlung geändert hat, zeigt der
Preset-Manager die Unterschiede und fragt vor dem Import einer weiteren Version
nach.

Mit Rechtsklick ins Visualisierungsfenster öffnest du das projectM-Menü.
**Presets** bietet die Motivwahl und den automatischen Wechsel. Unter
**Darstellung**, **Auflösung**, **CPU-Leistung** und **Rendern** stellst du
die Bildausgabe ein. Doppelklick oder **Vollbild** vergrößert das Fenster.
Esc verlässt das Vollbild. **Details anzeigen** im Dialog **Visualisierung**
hilft, wenn der geschützte Start fehlschlägt.

## Datenordner und Deinstallation

NetMon Radio verwendet den Dokumentenordner deines Linux-Kontos. Internes und
Standalone-Radio teilen für dasselbe Benutzerkonto die verwendeten Radiodaten.

| Inhalt | Standardpfad |
|---|---|
| Senderdatenbank, Favoriten und Radioeinstellungen | `Dokumente/NetMon/Radio` |
| Mitschnitte | `Dokumente/NetMon/Radio/Aufnahmen` oder der ausgewählte Aufnahmeordner |
| projectM-Vorlagen | `Dokumente/NetMon/projectM Visualizer/Presets` |

Über **Aufnahmen → Aufnahmeordner öffnen** und **Visualisierung →
projectM-Preset-Ordner öffnen** erreichst du die tatsächlichen Speicherorte.
Sichere eigene Aufnahmen, Playlists und Vorlagen bei Bedarf separat.

Zur Deinstallation unter Zorin öffnest du **Software → Installiert → NetMon
Radio → Deinstallieren**. Das entfernt das Standalone-Paket. Deine
Benutzerdaten bleiben im persönlichen Ordner.

## Hilfe bei Problemen

- **Zu wenige Sender sichtbar:** Stelle auf **Alle Sender** um, leere die
  Suche und verwende im Filter **Zurücksetzen**.
- **Ein Sender bleibt stumm:** Prüfe Lautstärke und Status, teste einen anderen
  Sender und öffne bei Bedarf **Aufnahme- und Radioeinstellungen → Ton
  einrichten…** für den Status der geschützten Audioausgabe.
- **Aufnahme fehlt in der Liste:** Kontrolliere den gewählten Ordner, den
  Senderfilter und den Zeitraum. Klicke anschließend **Aktualisieren**.
- **Keine Visualisierungen geladen:** Prüfe im Preset-Manager zuerst die
  Bibliothekszahl. Starte danach einen Titel und projectM neu. Lies bei einer
  Fehlermeldung **Details anzeigen**.

## Schlagwortregister

- **Aufnahmeordner, Interpret, Liedtitel, Mehrfachaufnahme** → [Aufnahmen und Suche](#aufnahmen-und-suche)
- **Datenbank, Favoriten, Senderfilter, Zufallsmodus** → [Radio und Senderverwaltung](#radio-und-senderverwaltung)
- **DEB, Zorin-Menü** → [Installation und Start](#installation-und-start)
- **Deinstallation, Speicherorte** → [Datenordner und Deinstallation](#datenordner-und-deinstallation)
- **Ladebalken, MilkDrop, projectM, Vollbild** → [Visualisierung und Presets](#visualisierung-und-presets)
- **Medienordner, Musikdateien, Wiedergabeliste** → [Lokale Medien und Playlists](#lokale-medien-und-playlists)

Für das integrierte Radio siehe [NetMon-Benutzerhandbuch](USER_GUIDE.md#radio-hören-und-sender-finden).
