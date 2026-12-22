# NetMon – To-dos und Brainstorming

Stand: 19.11.2026. Gemeinsame, frei ergänzbare Wunschliste.

Hier können wir Ideen sammeln, umsortieren und konkretisieren. Ein offener Punkt
ist noch keine umgesetzte Funktion. Erledigte Punkte mit `[x]` markieren; eigene
Gedanken einfach unter dem passenden Thema oder ganz unten ergänzen.

## Aktuellen Umbau abschließen

- [ ] **NetMon-Startbild beim nächsten Paketbuild austauschen.**
  Das bestätigte Wurzelleuchten aus `tools/netmon_roots_wurzelleuchten.gif`
  als Startanimation von NetMon übernehmen. Das Startbild wie im Linux
  Command Reader und im Secure Browser für 6.000 ms anzeigen. Das fertige
  Paket auf das ausgelieferte GIF und die Anzeigedauer beim Start prüfen.
- [ ] **Startbilder von Secure Browser und Command Reader in den nächsten Paketbuild übernehmen.**
  Beide Programme zeigen im Quellstand den originalen NetMon-Roots-Schriftzug
  unter der Baum-Animation. Darunter steht der jeweilige Programmname in
  Baumblau und in der größeren, geprüften Schrift. Für Suite und separate
  Downloads die Komponenten aus den aktualisierten Quellen bauen und die
  gepinnten Paket-Eingaben für den Release aktualisieren. Im Paket jeweils das
  Startbild mitsamt Schriftzug und die sechs Sekunden Anzeigezeit prüfen.
- [x] **DNS-Anzeigen für die Beta vereinheitlichen.**
  Am 15.11.2026 lokal korrigiert: DNS-Status, Health-Bericht, Konfigurationsprüfung
  und DNS-Guard-Details verwenden dieselbe Darstellung der Routing-Auswertung.
  VPN-DNS und zusätzlich konfigurierte globale Resolver werden getrennt benannt;
  domänenspezifische DNS-Routen bleiben sichtbar. Bei passendem VPN-DNS-Routing
  führen ausgeschaltetes DoT/DNSSEC nicht mehr pauschal zu einem roten Gesamtstatus.
  Sicherheitsmerkmale beziehen sich auf die angezeigten Resolverkontexte.
  Der bisherige Leak-Check heißt jetzt DNS-Konfigurationsprüfung und kennzeichnet,
  dass tatsächlicher DNS-Verkehr nicht gemessen wurde. 459 gezielte isolierte
  Tests bestanden, einschließlich vollständigem GUI-Aufbau mit simulierten
  Systemabfragen. Bestehende DNS-/VPN-Mutationsmethoden unverändert.
- [ ] DNS-Anzeigen über `app.py` praktisch prüfen: VPN mit global vorgehaltenen
  Resolvern, DNS-Guard-Details und die umbenannte Konfigurationsprüfung müssen
  verständliche, zusammenpassende Ergebnisse anzeigen. Die isolierten Prüfungen
  sind kein Nachweis tatsächlich übertragener DNS-Anfragen.
- [ ] Versionierten Export und Restore mit einem echten Paket-/Versionswechsel
  in einer wegwerfbaren VM prüfen. Die bisherigen isolierten Tests ersetzen
  diesen abschließenden Test nicht.
- [ ] Beim echten Installationstest Radio mit gewähltem Medienordner schließen,
  neu starten und `Lokale Medien` öffnen: derselbe zuletzt besuchte Ordner muss
  ohne erneute Auswahl erscheinen; bei nicht erreichbarem Ordner muss die
  Ordnerauswahl angeboten werden.
- [ ] Beim echten Paket-/Versionswechsel zusätzlich einen Restore unter anderem
  Benutzernamen bzw. Dokumentenpfad prüfen: Medienordner und Playlist-Einträge
  innerhalb von NetMon müssen auf das neue Ziel zeigen. Eine gespeicherte
  M3U-/M3U8-Playlist mit Leerzeichen/Umlauten laden und eine wiederhergestellte
  lokale Datei abspielen. Vorschau-Pfadanpassung und Konfliktbehandlung prüfen.
  Externe Medienpfade dürfen nicht umgeschrieben oder automatisch mitkopiert
  werden; auf dem Ziel erreichbare externe Medien separat bereitstellen.
- [ ] Beim echten Installationstest SVG-Sendericons mit Pfaden, Verläufen und
  Transparenz laden; die empfohlenen Bibliotheken `librsvg2-2` und `libcairo2`
  im Paket prüfen. Aktive/externe SVG-Inhalte, Animationen und SVG-Textelemente
  müssen kontrolliert abgewiesen werden; PNG/JPEG müssen auch ohne SVG-Laufzeit
  weiter funktionieren. Dafür nur die wegwerfbare VM verwenden.
- [ ] Danach die folgenden vorgemerkten Wünsche gemeinsam wieder aufgreifen.

## Gemeinsamer Datenordner unter Dokumente

- [ ] **`Dokumente/NetMonRoots` als gemeinsamen Standard einführen.** NetMon,
  Standalone-Radio, Linux Command Reader und Secure Browser verwenden den
  Dokumentenordner des Benutzers (XDG). Jede App legt ihre eigenen Unterordner
  unter `NetMonRoots/Daten` bei Bedarf an und funktioniert auch einzeln installiert.
  Internes und Standalone-Radio teilen `Daten/Radio` mit Aufnahmen, Favoriten
  und projectM-Presets.
- [ ] **Sicherungen und Exporte bündeln.** `NetMonRoots/Sicherungen` als
  Standardziel neben `Daten` vorsehen. Update-Assistent, Datensicherung und
  Wiederherstellung auf den gemeinsamen Pfad abstimmen. Vorhandene Sicherungen
  weiter lesen können. Ablage für Caches und temporäre Laufzeitdateien abstimmen.
- [ ] **Übernahme vorhandener Daten mit Vorschau.** Bisherige NetMon-Ordner
  unter `Dokumente` und `Documents` sowie bekannte Reader- und
  Secure-Browser-Ablagen prüfen, Konflikte anzeigen und interne Pfade beim
  Umstieg berücksichtigen. Lose Ordner wie `Keys`, `Logs` und `diagnostics`
  erst bei geklärter Herkunft und nach Bestätigung übernehmen. Neuinstallation,
  Upgrade und Wiederherstellung aller vier Programme separat prüfen.

## Setup: Versionsprüfung und Neuerungen

- [ ] Einstellung ergänzen: **„Darf NetMon beim Start auf neue Versionen prüfen?“**
  Die Entscheidung des Benutzers speichern und beim Start berücksichtigen.
- [ ] Optional ein Info-Popup mit den Neuerungen einer neuen Version anzeigen.
- [ ] Mit der Website unter `site/` abstimmen: Versionsangabe und Neuerungstexte
  müssen zur jeweiligen Veröffentlichung passen. Ausgangspunkt der vorhandenen
  manuellen Prüfung ist `netmonroots.com/latest-version.json`.
- [ ] **Zwei Zeilen für NetMonRoots-Hinweise reservieren.** Oben rechts unter
  „Über dieses Programm“ steht eine kurze Meldung. In Setup lässt sich
  „Updates und Hinweise von NetMonRoots anzeigen“ ein- und ausschalten.
  Vorschlag für den Standard: aus. Bei aktivierter Option fragt NetMon beim
  Start im Hintergrund an, höchstens einmal täglich. Denkbare Quelle ist
  `netmonroots.com/latest-version.json`, ergänzt um Meldung und Ablaufdatum.
  Ein verfügbares NetMon-Update hat Vorrang vor allgemeinen Hinweisen, etwa
  zum Digital Independence Day oder zu einem neuen Reader-Tutorial. Die
  Meldung bleibt ruhig stehen. Ohne gültige Meldung bleiben die Zeilen leer.
  Die Anzeige enthält Klartext und optional einen Link zu netmonroots.com.
  Download und Installation erfolgen nach einer bewussten Nutzeraktion.

Noch zu entscheiden: Standard der Einstellung, Prüfhäufigkeit, Text/Umfang des
Popups und ob eine Meldung je Version nur einmal erscheint. Diese Einzelheiten
sind Brainstorming, keine bereits festgelegte Umsetzung.

## APT-Paketquelle auf netmonroots.com

- [ ] **Direkten Firefox-ESR-Updateweg für den internen NetMon-Browser abnehmen.**
  Der Update-Knopf verwendet Mozillas offizielles Paket und eine temporäre
  APT-Konfiguration. Im isolierten Test prüfen, ob das Paket direkt in der
  NetMon-Sandbox mit eigenem Profil, Schutzregeln, Downloads und Ton läuft.
  Den bestehenden NetMonRoots-ESR-Update-Weg bis zu einem erfolgreichen
  Installations- und Update-Test weiter verwenden.
- [ ] **Eigene signierte APT-Paketquelle für NetMon prüfen.** Unter
  `https://netmonroots.com/apt/` könnten `netmon` und `netmon-manager` nach
  einmaliger Einrichtung der Paketquelle direkt über APT aktualisiert werden.
- [ ] **Veröffentlichung planen.** Freigegebene Pakete in `stable` anbieten und
  `beta` separat zur freiwilligen Teilnahme vorsehen. APT-Signaturen mit einem
  auf diese Quelle beschränkten Schlüssel (`Signed-By`) prüfen. Den privaten
  Signierschlüssel außerhalb des Webservers aufbewahren.
- [ ] **Geführtes Update mit Sicherung prüfen.** NetMon verwalten könnte das
  Paket aus derselben Quelle beziehen und vor der Installation wie bisher eine
  geprüfte Sicherung erstellen. Der direkte Terminalweg verwendet APT ohne
  diesen geführten Sicherungsschritt.

## Setup und Website: Freiwillige Installationszählung

- [ ] **NetMon-Installationen und Deinstallationen freiwillig zählen.** Beim
  ersten Start erklären, wozu gezählt wird und welche Daten NetMon dafür an
  `netmonroots.com` sendet. Die Teilnahme ist standardmäßig aus und erfordert
  eine ausdrückliche Freigabe. Die Entscheidung lässt sich später in den
  Einstellungen ändern.
- [ ] **Zählung mit der Website unter `site/` verbinden.** Bei Zustimmung eine
  Installationsmeldung erfassen. Bei der Deinstallation und weiterhin erteilter
  Freigabe einen Eintrag als „deinstalliert“ erfassen. Auf der Website die
  Summen der freiwillig gemeldeten Installationen und Deinstallationen anzeigen.
- [ ] **Datenumfang und Ablauf vor der Umsetzung abstimmen.** Nur die für die
  Zählung und Zuordnung nötigen Daten übertragen. Klären, wie die Website
  doppelte Meldungen vermeidet und wie eine Deinstallation ohne Internet in
  der Statistik berücksichtigt wird.

## Website: NetMon-Tour und Screenshots aktualisieren

- [ ] **Veraltete Bilder und Beschreibungstexte abgleichen.** Die deutsche und
  englische Tour sowie die verlinkten Bilder durchgehen. Für jeden eigenständigen
  Haupt- und Unterbereich ein Motiv festlegen. Bei neuen oder stark geänderten
  Funktionen auch die zugehörigen Website-Texte aktualisieren.
- [ ] **Drei Beispielmotive für Stil und Ausschnitt vorbereiten.** Übersicht,
  Systemdateien und Security Systemcheck im selben Theme und bei gleicher
  Fenstergröße aufnehmen. Mit diesen drei Motiven zuerst Ausschnitt und Textlänge
  abstimmen.
- [ ] **Vollständige Bildserie erstellen.** Echte NetMon-Fenster mit Beispieldaten
  aufnehmen. Pro Bild einen kurzen Titel, einen Erklärungstext zum Nutzen und
  einen Alt-Text für die deutsche und englische Tour schreiben.
- [ ] **Website-Vorschau prüfen und zur Freigabe vorlegen.** Bilder und Texte
  auf Deutsch und Englisch prüfen, insbesondere die Lesbarkeit auf kleinen
  Bildschirmen. Anschließend die freigegebene Fassung veröffentlichen.
- [ ] **Erklärvideos für die Website vorbereiten.** Echte NetMon-Klickabläufe mit
  Beispieldaten im isolierten Testfenster aufnehmen und als stummes MP4 ausgeben.
  Pro Clip einen Sprechertext mit Zeitmarken für die KI-Stimme schreiben. Die
  erzeugte Tonspur anschließend mit dem Video synchronisieren. Der erste Clip
  **Systemdateien finden und prüfen** zeigt Dateifilter, Inhaltssuche und Chad-Vorschau.

## Radio

- [x] **Theme beim Ankoppeln korrigieren.**
  NetMon Radio übernimmt beim Ankoppeln das aktuell in NetMon gewählte Theme.
  Das Hauptprogramm darf sein Theme dabei nicht vom Radio übernehmen.
  Der abgekoppelte Player behält Darkmode. Auch die vollständige eigene
  Farbpalette wird beim Erstellen und bei der Übergabe des eingebetteten Players
  übernommen; NetMons gespeicherte Theme-Auswahl wird nicht verändert.
  Am 15.11.2026 lokal korrigiert; 1.173 isolierte Radio-/GUI-/Backup-/Paketierungs-
  Tests bestanden. Keine installierte Version verändert.
- [x] Theme-Praxistest über `app.py`: helles bzw. eigenes Theme wählen, Radio
  lösen und wieder ankoppeln; NetMon-Farben und gespeicherte Auswahl müssen
  erhalten bleiben. Ebenso mit während der Abkopplung geändertem NetMon-Theme
  und nach Neustart prüfen.
  Sven hat den Praxistest zum Lösen und Wiederankoppeln bestätigt.
- [x] **Mehrfachaufnahme: bis zu zehn Streams gleichzeitig.**
  Am 15.11.2026 im Projekt umgesetzt: Popup über `Aufnahmen → Mehrfachaufnahme …`
  sowie Rechtsklick `Zur Mehrfachaufnahme hinzufügen` in Senderliste und Favoriten.
  Insgesamt höchstens zehn Aufnahmen einschließlich normaler Einzelaufnahme.
  Zehn Sekunden gemeinsamer Empfangs-/Encoderprüfung vor Veröffentlichung der
  Dateien; bei fehlgeschlagener Vorprüfung werden keine endgültigen Dateien
  übernommen. Das Prüfaudio ist bei erfolgreichem Start enthalten.
  Netzbedarf aus vorhandenen Senderbitraten anzeigen; der Empfangstest prüft die
  momentane gemeinsame Versorgung, keine garantierte freie Leitungskapazität.
  Speicherbedarf und Reserve vor Start, verbleibenden Speicher während der
  Aufnahme prüfen. Gemeinsame maximale Dauer je Sender: 1 bis 1440 Minuten.
  Pro Sender eine MP3 (192 kbps) und separate JSON-Metadatendatei mit Start/Ende,
  Sender, Streamadresse und zeitgestempeltem Titelverlauf aus dessen eigenem Stream,
  soweit der Sender Titel liefert. Titelverlauf begrenzt auf 4096 Wechsel;
  bei Überschreitung wird die Kürzung in den Metadaten vermerkt.
  Die Aufnahmeansicht zeigt Audiodateien und normale Unterordner; JSON-Metadaten
  und andere Begleitdateien werden auch in Unterordnern ausgeblendet. Die Dateien
  bleiben neben der Aufnahme gespeichert und werden dabei nicht verändert.
  Einzelstopp und Gesamtstopp; ein Senderfehler stoppt die anderen nicht.
  Popup schließen lässt Aufnahmen weiterlaufen. An-/Abkoppeln bleibt bis zum Ende
  gesperrt; Programmende fragt nach dem Stoppen. Laufende Mehrfachaufnahmen bleiben
  im Hauptfenster sichtbar. Auswahl und Zeit werden gespeichert und mitgesichert;
  nach Neustart startet keine Aufnahme automatisch. 1.422 isolierte Tests bestanden,
  einschließlich künstlicher paralleler Streams, echter Test-Kindprozesse, GUI,
  Transportgrenzen und Backup-Umzug. Keine installierte Version verändert.
- [x] **Mehrfachaufnahme praktisch über `app.py` prüfen:** mit zwei echten Sendern
  beginnen, Titelverlauf und abspielbare Dateien nach Stopp kontrollieren; danach
  schrittweise bis zehn Streams. Zeitlimit, Einzel-/Gesamtstopp, Senderausfall,
  Popup schließen/wieder öffnen, unabhängige Wiedergabe und Kopplungssperre prüfen.
  Sven hat den Praxistest der Mehrfachaufnahme bestätigt.
- [ ] Beim späteren VM-/Installationstest Auswahl, Aufnahmezeit, Audiodateien und
  Titelverlauf per Backup/Restore unter anderem Benutzerpfad wiederherstellen.
- [ ] **Aufnahmeordner pro Sender anbieten.** Unter dem Hauptordner `Aufnahmen`
  für jeden Sender einen eigenen Unterordner anlegen. Bei der Ordnerauswahl
  pro Sender den Sendernamen übernehmen oder einen eigenen Ordnernamen eingeben.
  Die Ordner-Metadaten im jeweiligen Senderordner mitspeichern.

Abschluss der Punkte 1–3 aus der gemeinsamen Chat-Liste am 15.11.2026:
Radiofilter (Kategorie, Bitrate und Land), Zufallsmodus-Praxistest und
Favoriten-Praxistest vom Benutzer als erledigt bestätigt.

- [x] **Kategorie-/Bitratefilter in der Radio-Senderanzeige**: Gemeinsame Logik
  und Filterdialog des Zufallsmodus wiederverwendet. Beim Start sowie bei Klick
  auf `Radio` oder `Alle Sender` erscheint die vollständige Datenbank mit leerer
  Suche und ohne Anzeigefilter. Danach wirken Suche und Kategorie-/Bitratefilter
  zusammen; Trefferzahl und Seitenanzeige passen zur Auswahl. Favoriten bleiben
  separat erreichbar. Anzeigefilter gelten für die aktuelle Ansicht und sind
  unabhängig von den gespeicherten Zufallsfiltern. Isolierte Prüfungen bestanden.
- [x] **Land im Filter der Senderanzeige**: Alphabetisches Dropdown aus den
  vorhandenen Ländernamen, Buchstabensprung im geschlossenen und geöffneten
  Dropdown; wiederholter Anfangsbuchstabe blättert durch Treffer, `Ger` wählt
  `Germany`. Land wirkt zusätzlich zu Suche, Kategorie und Bitrate; Rücksetzen
  über `Alle Länder`, `Zurücksetzen`, `Alle Sender` und `Radio`. Die Zufalls-UI
  bleibt ohne Länderfeld. Isolierte GUI- und Filterprüfungen bestanden.
- [ ] **Optionaler späterer Filterausbau**: Weitere gewünschte Merkmale sind Sprache,
  Codec und Tags; gemeinsam kombinierbar.
- [x] Senderanzeige praktisch prüfen: Start mit vollständiger Datenbank,
  Suche plus Kategorie-/Bitrate-/Länderfilter, Buchstabensprung, Favoriten, Seitenwechsel und Zurücksetzen
  über `Radio` bzw. `Alle Sender`; laufende Wiedergabe. Vom Benutzer am
  15.11.2026 als abgeschlossen bestätigt.
- [x] **Zufallssender nach Kategorie und Mindestbitrate vorfiltern**: Button
  rechts neben `Übernehmen`, Popup mit mehreren Kategorie-Häkchen, Mindestbitrate
  `Alle / 64 / 128 / 192 / 256 kbps` und Option für unbekannte Bitrate.
  Vorschau der Trefferzahl, Zurücksetzen und Zusammenfassung im Zufallsfenster;
  Auswahl wird in den Radio-Einstellungen und im Radio-Backup gespeichert.
  Änderungen greifen beim nächsten Senderwechsel; ohne passende Sender wird
  keine ungefilterte Auswahl gestartet. Gemeinsame Logik für den späteren
  Einsatz in der Senderanzeige vorbereitet. Isolierte Prüfungen bestanden.
- [x] **Zufallsmodus aus der Senderdatenbank**: Ein-/Aus-Schalter unter
  `Sender verwalten`, Einstellungen und Verlauf über die drei Punkte daneben;
  einstellbarer Wechsel-Timer und dauerhaft gespeicherter Senderverlauf.
  Im Projekt umgesetzt am 15.11.2026: Vorgabe fünf Minuten, einstellbar von
  1 bis 1440 Minuten; letzte 500 Sender mit Zeit und Status. Zeit und Verlauf
  liegen in den Radio-Einstellungen und werden bei Auswahl von `Radio`
  mitgesichert. Nach einem Neustart zunächst ausgeschaltet; manuelle Wiedergabe,
  Stoppen und Aufnahmen beenden die Automatik. Isolierte Tests mit künstlichen
  Sendern einschließlich Speichern, Neustart und Backup/Restore bestanden.
- [x] **Rechtsklick-Aktionen im Zufallsverlauf**: Den angeklickten Sender zu
  Favoriten hinzufügen oder nach Bestätigung aus der gesamten lokalen Senderliste
  einschließlich Favoriten löschen. Der Verlauf bleibt erhalten. Nicht mehr
  eindeutig zuordenbare Einträge sind für diese Aktionen gesperrt. Im Projekt
  umgesetzt; isolierte GUI- und Speicherprüfungen bestanden.
- [x] Zufallsmodus mit echten Sendern praktisch prüfen: Wechselzeit, nicht
  erreichbare Sender, Stoppen, Aufnahmebeginn und Verlauf nach Neustart;
  zusätzlich Kategorie-/Bitratefilter, unbekannte Bitrate und leere Trefferliste.
  Vom Benutzer am 15.11.2026 als abgeschlossen bestätigt.
- [ ] Beim späteren Installationstest den Zufallsmodus einschließlich
  Filterauswahl und Verlauf per Backup/Restore unter anderem Benutzer prüfen.
- [x] **MilkDrop-Download und lokalen ZIP-Import verlinken.** Der Preset-Manager
  in NetMon und im Standalone-Radio öffnet
  [`mdpresets.zip`](https://sourceforge.net/projects/mdpresetpack/files/mdpresets.zip/download)
  im Browser. Das neue Radio-Paket enthält den Import und die projectM-Engine.
  Der Sammler hat von der Weitergabe seines Archivs abgeraten.
- [ ] Beim nächsten Website-Upload die bisherige Radio-DEB mit der beigepackten
  MilkDrop-Auswahl durch die neue DEB ersetzen und die Downloadtexte angleichen.
- [ ] **Vor Veröffentlichung: NetMon Radio einem Security-Scan unterziehen.**
  Die neuen Icon-/SVG-Abrufwege, den Zufallsmodus und die Schutzkapseln einbeziehen;
  außerdem die Mehrfachaufnahme einschließlich ICY-Metadatenkanal, Dateiveröffentlichung
  und Prozessbereinigung prüfen. Ergebnisse prüfen und die Entscheidungen zu Funden
  dokumentieren.
- [x] Favoritenansicht auf **Kacheln mit Sendericon** umstellen.
  Im Projekt und in der installierten Version umgesetzt: nur Favoriten,
  Sendername in kräftiger Schrift und eigenes Radiosymbol als Ersatz für
  fehlende oder nicht ladbare Logos.
- [x] Favoritenkacheln mit den persönlichen Sendern praktisch ausprobieren.
  Vom Benutzer am 15.11.2026 als abgeschlossen bestätigt. Die Arbeit an den
  Sendericons ist abgeschlossen; das eigene Logo bleibt als Ersatz erhalten.
- [x] Den gewählten **Medienordner unter „Lokale Medien“ dauerhaft speichern**
  und beim Start wieder laden. Im Projekt umgesetzt am 15.11.2026: Der zuletzt
  besuchte Medienordner wird in `Radio/radio_settings.json` gespeichert und
  dadurch bei Auswahl von `Radio` mitgesichert.
- [x] **Interne absolute Dateipfade in M3U-/M3U8-Playlisten beim Restore anpassen.**
  Im Projekt umgesetzt am 15.11.2026: Vorschau und Wiederherstellung verwenden
  denselben neuen NetMon-Zielpfad. Relative Einträge, externe Pfade, Kommentare
  und Stream-Adressen bleiben erhalten. Die echten Installationstests oben
  bleiben zusätzlich offen.

Backup-Abdeckung geprüft am 15.11.2026: Bei Vollsicherung oder Auswahl von `Radio`
werden dessen gespeicherte Einstellungen, Playlist-Einträge und Dateien im
NetMon-Radio-Ordner erfasst. Medien, Aufnahmen oder Playlisten außerhalb von
`Dokumente/NetMon` werden durch gespeicherte Pfade nicht automatisch mitkopiert.
Nachweis: isolierte Test-Rundläufe mit künstlichen Daten; ein echter
Paket-/Versionswechsel und die oben genannten Praxistests bleiben separat offen.

Eigene Ergänzungen:

-

## Linux-Tab und Befehlsdokumentation

- [x] **Linux-Lernquiz mit Statistik und optionalen automatischen Lernrunden.**
  Am 15.11.2026 lokal im Projekt umgesetzt: Button oberhalb der Eintragsliste,
  gemeinsames Fenster für Quiz, Statistik und Einstellungen; zunächst 25 gegen
  die bestehenden Markdown-Texte geprüfte Fragen (15 Befehle, zehn Glossarbegriffe).
  Vier Antworten, Erklärung, „Weiß ich nicht“, Reader-Verweis und Fehlerwiederholung.
  Automatik zunächst aus, Vorgaben 60 Minuten und fünf Fragen, zehn Minuten
  verschiebbar; keine doppelten Quizfenster und Rücksicht auf andere Dialoge.
  Lernergebnisse unabhängig vom Lesestatus unter `LinuxHelp/quiz.json`, über die
  bestehende Voll-/Ordnersicherung erfasst. Geänderte Dokumentfassungen setzen
  betroffene Fragen bis zur erneuten Prüfung aus. Einzelheiten stehen in der
  [Quiz-Dokumentation](linux-quiz/README.md).
  428 gezielte isolierte Tests bestanden, einschließlich vollständigem
  GUI-Aufbau mit simulierten Systemabfragen und Quiz-Backup unter anderem Benutzerpfad.
- [x] Lernquiz über `app.py` im virtuellen Display prüfen. Am 21.11.2026 wurden
  Kategorien- und Lesefilter, Fehlerwiederholung, Reader und die Statistik nach
  einem Prozessneustart geprüft. Die automatische Glossarrunde wartete bei
  offenem Dialog und ließ sich um zehn Minuten verschieben.
  [Bedienprüfung](linux-quiz/README.md#bedienprüfung-am-21112026)
- [x] Quiz-Datensicherung beim echten Paketwechsel in einer Wegwerf-VM prüfen.
  Am 21.11.2026 beim Wechsel von Beta3 zu Beta3 mit Systemdateien unter anderem
  Benutzer und Dokumentenpfad wiederhergestellt. Antworten und Einstellungen
  wurden vollständig übernommen. [VM-Prüfung](linux-quiz/README.md#quiz-datensicherung-beim-paketwechsel-am-21112026)
- [x] 100 weitere Befehlsfragen fachlich prüfen und ins Quiz übernehmen.
  Am 21.11.2026 für die Katalogeinträge 1 bis 100 umgesetzt. Damit sind 115
  Befehlsfragen verfügbar.
  [Fragen und Prüfstand](linux-quiz/proposals/FORTSCHRITT-100.md)
- [x] 100 weitere Glossarfragen zu `it_0011` bis `it_0110` nach Freigabe übernommen.
  Seit 21.11.2026 stehen im Standardkatalog 110 Glossarfragen zur Verfügung.
  [Aktiver Fragenbestand](linux-quiz/questions.json)
- [x] Linux-Hilfe vollständig auf **Markdown (`.md`)** ausrichten.
  Gemeinsame Liste für Befehle, Glossar und eigene Markdown-Einträge; eigene
  Dateien lassen sich importieren, gezielt aktualisieren und tatsächlich als
  Markdown bearbeiten. Persönliche Fassungen überschreiben keine gelieferten
  Quelldateien. Separate Bibliotheksliste und Vorschau sowie PDF-Routinen,
  Altbestand-Anzeige und nicht mehr verwendete CSV-/Terminalaktionen entfernt.
  Lesestatus, Lesezeichen und zentrale Datensicherung bleiben erhalten.
  319 gezielte Tests und vollständiger isolierter GUI-Start bestanden;
  Editor hell/dunkel geprüft. Eigener Praxistest und VM-Installationstest offen.
- [x] **Gemeinsames Prompt-Popup für frei eingegebene Befehle und Glossarbegriffe.**
  Zwei Einstiege: oben zwischen Lesezeichenfilter und Lesestatus-Reset sowie
  unten zwischen Markdown-Import und Neuladen. Dasselbe Fenster mit Auswahlübernahme,
  Kategorie, zusätzlichen Wünschen und Vorschau. Auftrag inhaltlich am Browser-Codex-
  Glossarprompt orientiert; wahlweise in Chad vorbereiten oder für externe Chats
  kopieren. Beim Import die Kategorie prüfen und bei Bedarf ändern.
  335 gezielte Tests und vollständiger isolierter GUI-Start bestanden;
  Popup hell/dunkel sowie schmal geprüft. Praxistest mit echter Chat-Antwort offen.
- [ ] Markdown praktisch über `app.py` prüfen: eigene `.md` importieren,
  Dokumentation öffnen, Code kopieren und Lesezeichen nach Neustart wiederfinden.
  Beim späteren VM-Installationstest Markdown-Dokumente und Lesestand ebenfalls
  sichern und unter anderem Benutzer-/Dokumentenpfad wiederherstellen.
- [ ] Eigene **AI-Glossar-Kategorie** anlegen.
- [ ] **302 vorhandene Glossarbegriffe für den Dokumentenreader ausarbeiten.**
  Browser-Codex-Auftrag in [linux-glossar/PROMPT.md](linux-glossar/PROMPT.md):
  zunächst genau `it_0001` bis `it_0010` auf einem eigenen Arbeitsbranch;
  Dokumente, eigener Index mit Quellen/Prüfsummen und Fortschrittsbericht unter
  `docs/linux-glossar/`. Danach anhalten. Die zehn Texte hier fachlich prüfen
  und die tatsächliche Reader-Anbindung samt Darstellung testen; erst nach
  ausdrücklichem Fortsetzungsauftrag die übrigen 292 ausarbeiten lassen.
  Zehnerprobe aus Entwurfs-PR #5 lokal übernommen und fachlich geprüft;
  Reader-Anbindung mit eigenen Glossarköpfen, internen Begriffsverweisen und
  getrenntem Lesestatus umgesetzt. 304 gezielte Tests bestanden; Darstellung
  hell/dunkel und bei schmalem Fenster geprüft. Sven hat die zehn Pilottexte
  unter Grundlagen gefunden und erfolgreich im Reader ausprobiert. Fortsetzung
  für 11–302 ist freigegeben; Browser-Auftrag in
  [PROMPT-FORTSETZUNG.md](linux-glossar/PROMPT-FORTSETZUNG.md). Einzelheiten in
  [PRUEFUNG-20261115.md](linux-glossar/PRUEFUNG-20261115.md).
- [ ] Aus der Befehlsdokumentation ein **eigenständiges Programm** entwickeln.
  Ideen und Ausgangsdateien stehen in [LINUX-BEFEHLSAPP-IDEEN.md](LINUX-BEFEHLSAPP-IDEEN.md).

## Chad

- [ ] Chad auch auf die **Claude-API** umschalten können.
- [ ] Ein eigenes **animiertes Maskottchen** für Chad gestalten.
- [ ] Vorstellung: **„Ich bin Chad, dein Analyseassistent.“**
  Freundlich und augenzwinkernd – „grins“.

Eigene Ergänzungen:

-

## Bedienung und Rückmeldungen

- [ ] **Klickton bei Schaltflächen:** Beim Klicken auf einen Button soll ein
  kurzer Klick zu hören sein. Als Wunsch vorgemerkt, noch keine Umsetzung.

## Theme Studio

- [ ] **Theme Studio verbessern.** Die konkreten Verbesserungen noch gemeinsam
  sammeln und festlegen.

Brainstormingfelder, noch keine beschlossenen Anforderungen:

- Bedienung:
- Vorschau:
- Lesbarkeit / Darstellung:
- Profile:
- Weitere Ideen:

## Früher separat vorgemerkte Idee: Log-Tab

- [ ] Nach Abschluss des Radio-Sandboxings einen NetMon-Tab für wichtige
  Zorin-/Linux-Mint-Logs wieder aufgreifen; ausgewählte Logs anschließend mit
  Chad analysieren. Dieser Eintrag beauftragt weder das Lesen noch das Versenden
  echter Logs.

Ergänzungen vom 19.11.2026 für den Bereich **System-Logs**:

- [ ] **Wichtige Systemdateien und System-/Sicherheitslogs anzeigen**, zum
  Beispiel zu AppArmor. Die genaue Auswahl später gemeinsam festlegen.
- [ ] **Ausgewählte Inhalte mit Chad analysieren oder als externen Prompt
  vorbereiten.** Den gewählten Log-/Dateiausschnitt mit verständlichem Kontext
  an Chad übergeben können oder einen eigenständig verständlichen Prompt für
  externe Chats zum Kopieren erstellen.

- [x] **Dateiauswahl für den Untertab Systemdateien abschließen.** Am 22.11.2026
  um `crypttab`, `nsswitch.conf` und die vorhandenen nftables-, iptables- und
  UFW-Regeldateien erweitert. Diese Dateien sind für die schreibgeschützte
  Fehlersuche mit Inhaltssuche, Kopieren und Chad-Vorschau vorgesehen.

## E-Mail-Benachrichtigungen – Machbarkeit prüfen

- [ ] **Optionale E-Mail-Benachrichtigungen in NetMon einbinden**, falls sinnvoll
  umsetzbar. Beispiel: „Du hast 5 neue E-Mails.“ Anbieter, Kontenanbindung,
  Aktualisierungsintervall und Darstellung später gemeinsam festlegen.
  Zunächst nur eine Idee; dieser Eintrag beauftragt keine Kontoverknüpfung und
  keinen Abruf von E-Mails.

## Später umsetzen – markierte Reader-Texte erklären lassen

- [ ] **Aus einer Textmarkierung im Befehls-Reader einen Erklär-Prompt erstellen.**
  Hinten anstellen; die aktuelle Radio-Planung hat Vorrang. Noch keine Umsetzung.
  Im Reader Text markieren und über das Kontextmenü wahlweise an Chad übergeben
  oder einen vollständigen Prompt für externe Chats in die Zwischenablage kopieren.
  Der Prompt enthält die Markierung, den zugehörigen Befehl samt Namen und
  notwendigem Kontext aus der Dokumentation, etwa Abschnitt, Syntax oder Beispiel.
  Er soll auch außerhalb von NetMon ohne vorherigen Chatverlauf verständlich sein.
  Gewünschter Auftrag: ausführlich, Schritt für Schritt und in einfacher Sprache
  erklären; Fachbegriffe erläutern und relevante Risiken benennen.
  Beispiel: „Es geht um den Linux-Befehl [Befehl]. In seiner Dokumentation steht
  im Abschnitt [Abschnitt]: [markierter Text]. Zugehöriges Beispiel: [Beispiel].
  Bitte erkläre mir diese Stelle noch einmal ausführlich und in einfacher Sprache.“

## Secure Browser – Ideen aus Vestibule

Vorgemerkt am 06.12.2026 für die eigenständige Secure-Browser-App.
Vestibule nutzt eine Firefox-Erweiterung für die URL-Filterung und
Sitzungsbereinigung. Die Projektbeschreibung dient als Ausgangspunkt für die
Prüfung. [Vestibule-Projekt](https://github.com/dcosnet/Vestibule)

- [ ] **Blockierte Anfragen pro Profil anzeigen.** Als Erstes die Machbarkeit
  prüfen. In einer laufenden Diagnose sollen Domain, Anfragetyp und erkennbarer
  Sperrgrund erscheinen. Bei Weiterleitungen soll möglichst das blockierte Ziel
  sichtbar sein, etwa `accounts.ard-zdf.de` beim ARD-Login. Sperren des
  Website-Filters, CSP-Meldungen und Serverantworten wie HTTP 403 unterscheiden,
  soweit Firefox belastbare Daten liefert. Unklare Gründe als solche anzeigen.
  Nur ausgewählte Hostnamen zum manuellen Einfügen in die Whitelist oder für den
  Recherche-Prompt kopieren. Die Anzeige bleibt lokal und temporär. Dafür keine
  Cookies, Header, Anfrageinhalte oder URL-Parameter speichern. Offen ist, welche
  vor einem Netzwerkabruf gesperrten Aufrufe eine Erweiterung überhaupt sieht.
  [Firefox-Dokumentation zu Anfragefehlern](https://developer.mozilla.org/en-US/docs/Mozilla/Add-ons/WebExtensions/API/webRequest/onErrorOccurred)
- [ ] **Separate Regeln für Navigation und Hintergrundressourcen prüfen.**
  Beispielsweise einem CDN das Laden von Bildern erlauben, während direkte
  Seitenaufrufe zu derselben Domain gesperrt bleiben. Regeln für Weiterleitungen,
  eingebettete Frames, Skripte und API-Anfragen mit Anmeldung, Warenkorb und
  Streaming testen. WebExtension-Regeln als Ergänzung zur Browser-Isolation prüfen.
- [ ] **Optionale Sitzungsbereinigung je Profil prüfen.** Inaktivität, Beenden
  und Aufwachen aus dem Standby betrachten. Vorher festlegen, welche Cookies und
  Website-Daten entfernt werden und welche der Nutzer gezielt behalten kann.
- [ ] **Optionale Kiosk-Funktionen später bewerten.** Dazu gehören Passwortschutz
  für die Konfiguration und automatischer Neustart für dedizierte Terminals.

## Freies Brainstorming – hier selbst ergänzen

- [ ]

### Vorlage für eine neue Idee

**Idee:**

**Was soll für den Benutzer besser werden?**

**Notizen / Beispiele:**

**Offene Fragen:**

**Status:** Idee / besprechen / geplant / in Arbeit / erledigt
