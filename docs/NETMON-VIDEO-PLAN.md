# NetMon-Videothek für netmonroots.com

**Aufnahmeplan für die deutsche Oberfläche von Suite 17** · Die Reihenfolge ist ein Vorschlag. Die Zeitangaben sind Zielwerte. Die verlinkten Menüpfade führen zum passenden Abschnitt im [Handbuch](USER_GUIDE.md).

**Stand 19.12.2026 · Planung pausiert.** Die Liste umfasst 42 Folgen in vier Themenbereichen. Die Videothek ist noch nicht auf der Webseite eingebunden.

**Vorgeschlagener Wiedereinstieg** ist Folge 03 „Wie hilft mir Chad bei der Bedienung?“ als Mustervideo. Dafür zunächst 1–2 Stunden einplanen. Sprache, Lesbarkeit, Tempo und Klickfolge gemeinsam beurteilen. Den tatsächlichen Aufwand festhalten und die Schätzung vor den weiteren Aufnahmen anpassen.

## Einbindung auf netmonroots.com

Empfohlen ist ein eigener Menüpunkt **Videos** mit einem Überblick oben und kurzen Erklärvideos nach Themen darunter. Die bestehende Rundgang-Seite kann unter den Screenshots auf passende Folgen verweisen.

- Die MP4-Dateien auf dem eigenen Webspace unter `public_html/videos/` bereitstellen. So bleibt die Wiedergabe ohne externen Videodienst möglich. Speicherplatz und Datenverkehr fallen beim eigenen Hoster an. Als Alternativen wurden YouTube und Vimeo besprochen.
- Einen HTML5-Player mit Vorschaubild, Wiedergabe, Pause, Zeitleiste, Lautstärke und Vollbild einsetzen. Videos erst auf Klick laden. Deutsche Untertitel vorsehen, englische können später folgen.
- Als Überblick kommt das vorhandene Challenge-Video infrage. Die lokale Datei dauert knapp fünf Minuten und hat rund 13,3 MB bei 1920 × 1080 Pixeln mit H.264 und AAC.
- Vor der Veröffentlichung den Website-Paketbau um die ausgewählten Videodateien ergänzen. Auf dem Webspace Dateityp und Spulen prüfen, anschließend Wiedergabe und Untertitel auf Desktop und Smartphone testen.

## Erste Aufwandsschätzung

| Umfang | Geplante Laufzeit | Geschätzte Arbeitszeit |
|---|---:|---:|
| Gemeinsames Intro, Gestaltung und Vorlage | – | 1–2 Stunden |
| Einfache Folge | 1–3 Minuten | 30–60 Minuten |
| Komplexe Folge | 1–3 Minuten | 1–2 Stunden |
| Erste acht Folgen zusammen | 14 Minuten | 8–12 Stunden |
| Alle 42 Folgen zusammen | 79 Minuten 15 Sekunden | 40–65 Stunden |

Die Gesamtwerte schließen die jeweiligen Einzelfolgen ein. Die Schätzung umfasst Full-HD-Aufnahmen, Erklärtexte, deutsche Sprecherstimme, Hervorhebungen, Schnitt, Abstimmung von Bild und Ton, Untertitel, Vorschaubilder und Qualitätskontrolle. Für die Umsetzung der Webseite liegt noch keine eigene Schätzung vor.

## 1. Zum Start der Videothek

| Nr. | Videotitel | Einstieg und Vorführung | Dauer |
|---|---|---|---|
| 01 | **Wo finde ich was in NetMon?** | [Hauptfenster → Ampel](USER_GUIDE.md#ampel-und-systemrechte) · Eine Statusanzeige erklären, den Weg zu den Tabs zeigen und unter [Setup → Tour](USER_GUIDE.md#geführte-touren) eine einzelne Tour starten. | 1:30 |
| 02 | **Wie richte ich Chad ein?** | [Chad Setup → Zugang](USER_GUIDE.md#chatgpt-konto-und-api-key) · ChatGPT-Konto und API-Key unterscheiden, Modell wählen, Antwortstil einstellen. Mit vorbereitetem Testkonto filmen. | 2:00 |
| 03 | **Wie hilft mir Chad bei der Bedienung?** | [Chad → NetMon-Hilfe einschalten](USER_GUIDE.md#netmon-hilfe-im-chat) · Häkchen setzen, „Wie öffne ich meine Festplatte?“ fragen und den genannten Weg in NetMon nachvollziehen. Erklären, welche Handbuchauszüge mitgesendet werden können. | 1:15 |
| 04 | **Was bedeutet diese Fehlermeldung?** | [Log → NetMon → Analyse mit Chad](USER_GUIDE.md#netmon-log-markieren-und-analysieren) · Eine Beispielmeldung markieren, den vorbereiteten Auftrag in Chad prüfen und zeigen, wann die Online-Analyse beginnt. | 1:45 |
| 05 | **Wie öffne ich Media oder Container?** | [System → HDD](USER_GUIDE.md#hdd-slots-einrichten) · Testlaufwerk zuordnen. Rechts [Mount, Laufwerksname, Info und Unmount](USER_GUIDE.md#festplatte-öffnen-und-aushängen) zeigen. Im Dateimanager kontrollieren, welcher Ordner geöffnet wurde. | 1:45 |
| 06 | **Wie prüfe ich einen Download vor dem Öffnen?** | [D-Scan → Vor-Quarantäneordner](USER_GUIDE.md#vor-quarantäne-für-downloads) · Eine harmlose Beispieldatei prüfen, den Status lesen und den Unterschied zwischen temporärem Eingang und Zielordner zeigen. | 2:00 |
| 07 | **Welches Programm ist mit dem Internet verbunden?** | [Netz → Verbindungen](USER_GUIDE.md#verbindungen-nach-prozess-filtern) · Liste aktualisieren, nach einem bekannten Prozess filtern und die lokale Adresse von der Gegenstelle unterscheiden. | 1:30 |
| 08 | **Wie sichere ich NetMon vor einem Update?** | [Setup → Backup → NetMon verwalten](USER_GUIDE.md#netmon-sichern) · Voll- und Teilsicherung erklären, Testordner wählen und die Sicherung prüfen. Den Unterschied zu Timeshift kurz zeigen. | 2:15 |

**Drehidee für Folge 03 bis 05** · Dieselbe Testfestplatte „Media“ verbindet die drei Folgen. Chad erklärt den Weg. Eine vorbereitete Logmeldung erklärt, warum das Laufwerk noch nicht geöffnet werden kann. In der HDD-Folge sieht man das Ergebnis im Dateimanager. Jede Folge funktioniert auch einzeln.

## 2. Netzwerk und Fehlersuche

| Nr. | Videotitel | Einstieg und Vorführung | Dauer |
|---|---|---|---|
| 09 | Welcher DNS-Server ist gerade aktiv? | [DNS → DNS-Steuerung](USER_GUIDE.md#dns-guard-und-resolver) · Gewünschten und erkannten Resolver vergleichen und die DNS-Guard-Anzeige erklären. | 2:00 |
| 10 | Was bedeuten DoT und DNSSEC? | [DNS → DNS over TLS](USER_GUIDE.md#dot-und-dns-over-tls) · An zwei Statusanzeigen erklären, was die jeweiligen Prüfungen aussagen. | 1:45 |
| 11 | Wie lege ich ein VPN auf einen Schnellslot? | [System → VPN Slots](USER_GUIDE.md#vpn-slots-zuordnen) · Vorbereitetes WireGuard-Profil zuordnen, benennen und rechts wiederfinden. Schlüssel bleiben ausgeblendet. | 2:00 |
| 12 | Was passiert, wenn das VPN ausfällt? | [Links → Killswitch](USER_GUIDE.md#killswitch-und-ipv6) · An vorbereiteten Zuständen erklären, wie VPN, Killswitch und IPv6 angezeigt werden. | 2:00 |
| 13 | Wo stockt meine Verbindung? | [Trace](USER_GUIDE.md#trace-starten-und-hops-lesen) und [Tools → MTR](USER_GUIDE.md#mtr-und-paketverlust) · Dieselbe Strecke einmalig und über mehrere Messungen betrachten. Einen fehlenden Hop mit dem Ergebnis am Ziel vergleichen. | 2:30 |
| 14 | Was belegt meine Bandbreite? | [Tools → iftop](USER_GUIDE.md#iftop-und-datenverkehr) · Schnittstelle und Dauer wählen, eine Momentaufnahme lesen und die Messung mit dem [Speedtest](USER_GUIDE.md#speedtest-und-server-id) vergleichen. | 2:00 |
| 15 | Warum ist mein Rechner langsam? | [System → System](USER_GUIDE.md#systemmonitor-und-temperatur) und [Tools → htop](USER_GUIDE.md#htop-und-prozessdetails) · Von hoher CPU-Last zum verantwortlichen Prozess wechseln und dessen Details lesen. | 2:00 |
| 16 | Wo stehen die Linux-Fehlermeldungen? | [Log → System-Logs → Protokolle](USER_GUIDE.md#system-logs-und-protokolle) · Quelle und Zeitraum wählen, filtern und die Vorschau vor einer Weitergabe prüfen. | 2:00 |
| 17 | Wie finde ich einen Eintrag in einer Systemdatei? | [Log → System-Logs → Systemdateien](USER_GUIDE.md#systemdateien-lesen-und-prüfen) · Beispieldatei öffnen, nach Text suchen und zwischen Treffern springen. | 1:30 |
| 18 | Wie melde ich einen Fehler nachvollziehbar? | [Setup → Support](USER_GUIDE.md#supportpaket-und-fehlerbericht) · Letzten Schritt und erwartetes Verhalten beschreiben, Beispielpaket prüfen und private Angaben erkennen. | 1:45 |

## 3. Sicherheit verstehen

| Nr. | Videotitel | Einstieg und Vorführung | Dauer |
|---|---|---|---|
| 19 | Wie trenne ich meine Browserprofile? | [Secure Browser](USER_GUIDE.md#secure-browser-starten) · Profilverwaltung öffnen und zwei Testprofile auseinanderhalten. Bestehenden Testclip prüfen. | 1:30 |
| 20 | Was prüft der Security Systemcheck? | [Chad Setup → Systemcheck Profile](USER_GUIDE.md#security-systemcheck-ausführen) · Auswahl rechts zeigen. Vor dem Start erklären, dass die Zusammenfassung direkt online an Chad geht. Mit dem [Systemcheck-Prompt](USER_GUIDE.md#systemcheck-prompt-und-bisherige-ergebnisse) für vorhandene Ergebnisse vergleichen. | 2:15 |
| 21 | Was bedeutet eine offene Verbindung für die Firewall? | [Security → Firewall](USER_GUIDE.md#firewall-und-ufw) · An einem lokalen Beispieldienst die zugehörige Regel, den Port-Abgleich und die Guard-Ereignisse zeigen. | 2:30 |
| 22 | Was sagen lokale Portbefunde aus? | [Tools → Nmap](USER_GUIDE.md#nmap-und-lokale-ports) · Einen vorbereiteten Bericht vom eigenen Testrechner lesen und mit der lokalen Diensteliste vergleichen. | 1:45 |
| 23 | Wie prüfe ich Dateien und bewerte einen Fund? | [Security → ClamAV](USER_GUIDE.md#clamav-und-schnellscan) · Schnellscan und Ordnerprüfung unterscheiden, Fortschritt lesen und anhand einer Musterfundliste die Quarantäne erklären. | 2:30 |
| 24 | Welcher Prozess greift auf ein Gerät zu? | [Security → Devices](USER_GUIDE.md#devices-und-eingabegeräte) und [Prozesse](USER_GUIDE.md#prozesse-und-process-guard) · Einen bekannten Prozess anhand seiner PID zuordnen und den Programmpfad prüfen. | 2:00 |
| 25 | Was startet bei der Anmeldung? | [Security → Startup](USER_GUIDE.md#startup-guard-und-autostart) und [Path](USER_GUIDE.md#path-und-path-guard) · Einen bekannten Autostart mit dem gespeicherten Stand vergleichen und erklären, wie sich Startbefehl und Suchpfad unterscheiden. | 2:15 |
| 26 | Welche Paketquellen sind neu? | [Security → Repos](USER_GUIDE.md#repos-und-paketquellen) · Herkunft und Veränderungen einer Beispielquelle nachvollziehen. | 1:45 |
| 27 | Welche Systemdateien haben sich verändert? | [Security → Roots](USER_GUIDE.md#roots-und-systemintegrität) · Referenzstand und aktuellen Zustand vergleichen, eine erwartete Änderung öffnen und einordnen. | 2:00 |
| 28 | Wie lese ich eine Sicherheitsprüfung? | [Security → Lynis → Baseline](USER_GUIDE.md#lynis-und-security-baseline) und [Lynis-Audit](USER_GUIDE.md#lynis-audit) · Profil, Soll- und Istwert sowie einen Audit-Hinweis erklären. | 2:30 |
| 29 | Was sollte ich vor einer Härtung prüfen? | [Security → Lynis → Haertung](USER_GUIDE.md#härtung-und-rollback) · Bestehenden Testclip mit der aktuellen Vorschau und den Hinweisen zur Wiederherstellung abgleichen. | 2:00 |
| 30 | Wie bewerte ich eine Rootkithunter-Warnung? | [Security → Rootkithunter](USER_GUIDE.md#rootkithunter-prüfen) · Eine Beispielwarnung, die Paketprüfung und die Bedingungen für die Übernahme einer Referenz zeigen. | 2:15 |
| 31 | Wofür ist ein Paketmitschnitt gut? | [Security → Capture](USER_GUIDE.md#capture-und-wireshark) · An einem vorbereiteten, anonymisierten Testmitschnitt erklären, welche Daten sichtbar sind und wie man die Datei in Wireshark öffnet. | 1:45 |

## 4. Wartung, Alltag und Extras

| Nr. | Videotitel | Einstieg und Vorführung | Dauer |
|---|---|---|---|
| 32 | Wo kann ich Speicherplatz freigeben? | [Tools → Cleanup Assistant](USER_GUIDE.md#cleanup-assistant-und-übersicht) · Von der Übersicht über Module zu Kandidaten und Protokoll wechseln. Schätzung und tatsächlich freigegebenen Platz unterscheiden. | 2:00 |
| 33 | Was sind Paketreste? | [Tools → Cleanup Assistant → Paketreste](USER_GUIDE.md#paketreste-entfernen) · Auf einem unterstützten Testsystem verbliebene Konfigurationen, Auswahl und Vorschau zeigen. | 1:30 |
| 34 | Wie spiele ich eine Sicherung zurück? | [Setup → Backup → NetMon verwalten](USER_GUIDE.md#sicherung-wiederherstellen) · Die Testsicherung aus Folge 08 auswählen, prüfen und im Testsystem das Ergebnis kontrollieren. | 2:30 |
| 35 | Wie richte ich meinen Arbeitsplatz ein? | [Setup → Allgemein](USER_GUIDE.md#startoptionen-und-sprache) und [System → Links](USER_GUIDE.md#links-im-schnellzugriff) · Sprache und Startverhalten wählen, einen Programm-Slot anlegen und rechts wiederfinden. | 2:00 |
| 36 | Wie arbeite ich mit Terminal und Chad nebeneinander? | [Ampel → Terminal](USER_GUIDE.md#terminal-und-analysemodus) · Andocken, Größe verändern, eine harmlose Beispielausgabe markieren und ins Eingabefeld kopieren. | 1:30 |
| 37 | Wie finde ich einen Linux-Befehl? | [Tools → Linux → Linux Reader starten](USER_GUIDE.md#linux-reader-starten) · Im Reader einen Befehl suchen, Erklärung und Hinweise lesen. Vorhandenes Beispiel prüfen. | 1:30 |
| 38 | Wie finde und speichere ich Radiosender? | [Tools → Radio](USER_GUIDE.md#radio-hören-und-sender-finden) · Sender suchen, Favoriten anlegen und den Miniplayer zeigen. | 1:30 |
| 39 | Wie organisiere ich Radioaufnahmen? | [Tools → Radio → Aufnahme- und Radioeinstellungen](USER_GUIDE.md#radioaufnahmen-pro-sender) · Ordner pro Sender, [Mehrfachaufnahme](USER_GUIDE.md#mehrfachaufnahme) und Wiederfinden einer Testaufnahme zeigen. | 2:15 |
| 40 | Wie starte ich die Musikvisualisierung? | [Tools → Radio → Lokale Medien](USER_GUIDE.md#lokale-medien-und-playlist) und [Visualisierung](USER_GUIDE.md#visualisierung-mit-projectm) · Einen eigenen Titel abspielen, projectM starten und das Vollbild verlassen. | 1:30 |
| 41 | Wie gestalte ich NetMon in meinen Farben? | [Tools → Theme Studio](USER_GUIDE.md#theme-studio-und-pop) · Pop-Profil laden, Akzentfarbe ändern, Kontrast prüfen und den Entwurf speichern. | 1:30 |
| 42 | Wo finde ich die Spiele? | [Tools → Fun](USER_GUIDE.md#fun-und-spiele) · Spieleordner und Liste zeigen, ein eigenes Beispiel starten und beenden. | 1:00 |

## Vorhandenes Material zuerst sichten

Die Dateien liegen lokal unter `dist/challenge-video/`. Die Laufzeiten sind gerundet. Vor einer Veröffentlichung Bild, Ton und Menüpfade mit der aktuellen Oberfläche abgleichen.

| Vorhandene Datei | Länge | Verwendung |
|---|---:|---|
| `NetMonRoots-Challenge-Gesamt-Test.mp4` | 5:00 | Kandidat für den längeren Überblick oberhalb der Videoliste |
| `NetMonRoots-Hauptdesktop-Darkmode-Test.mp4` und `NetMonRoots-Hauptdesktop-Test.mp4` | 1:00 und 0:54 | Für Folge 01 die besser lesbare Variante wählen |
| `NetMonRoots-Secure-Browser-Test-v2.mp4` | 1:29 | Folge 19 |
| `NetMonRoots-Lynis-Haertung-Test.mp4` | 1:00 | Folge 29 |
| `NetMonRoots-Linux-Command-Reader-Test.mp4` | 1:18 | Folge 37 |
| `NetMonRoots-Nachspann.mp4` | 0:13 | Abschluss des Überblicks, für Kurzfolgen genügt ein Verweis zur nächsten passenden Folge |

## Leitfaden für die Aufnahme

- Mit einer konkreten Frage beginnen und den Menüpfad kurz einblenden. Die Klicks im echten Fenster zeigen, das Ergebnis erklären und mit einem passenden nächsten Schritt schließen.
- Die Oberfläche möglichst einheitlich aufnehmen. Im dunklen Design mit weinroten Buttons auf gut lesbare Beschriftungen und einen sichtbaren Mauszeiger achten.
- Mit einem Testprofil und Beispieldaten aufnehmen. Zugangsdaten, private IP-Adressen, persönliche Pfade und echte Protokolle aus dem Bild halten. Für Tonbeispiele eigene oder freigegebene Aufnahmen verwenden.
- Pro Video ein Vorschaubild, deutsche Untertitel und den passenden Handbuchlink vorsehen. Der Videotitel auf der Webseite entspricht der Frage in der Tabelle.
