# Benutzeranleitung NetMon

Dieses Handbuch gehört zu **NetMonRoots 1.1.27** für amd64.


NetMon zeigt dir, welche Verbindungen, Programme und Geräte auf deinem Linux-Rechner aktiv sind. Du kannst einen Befund im Protokoll nachlesen, ihn mit früheren Zuständen vergleichen und bei Bedarf gezielt Einstellungen ändern.

Folge den **fett gedruckten Menüpfaden** von links nach rechts. Der erste Name bezeichnet meist den Haupttab. „Links“, „rechts“ und „oben“ bezeichnen die festen Bedienbereiche am Fenster. Die Namen folgen der deutschen Oberfläche, einschließlich der Kurzformen **Netz**, **Repos** und **D-Scan**.

**Direkt zu den Haupttabs**

- [Log](#log) · [Trace](#trace) · [Netz](#netz) · [DNS](#dns)
- [Chad](#chad) · [Chad Setup](#chad-setup) · [Secure Browser](#secure-browser)
- [System](#system) · [Tools](#tools) · [Security](#security) · [D-Scan](#d-scan) · [Setup](#setup)

**Häufige Aufgaben**

- [Festplatte im Dateimanager öffnen](#festplatte-öffnen-und-aushängen) · [VPN wechseln](#vpn-und-wireguard) · [Internet prüfen](#internet-und-öffentliche-ip)
- [Log mit Chad auswerten](#netmon-log-markieren-und-analysieren) · [Chad nach der Bedienung fragen](#netmon-hilfe-im-chat) · [Radio aufnehmen](#radioaufnahmen-pro-sender)
- [Sicherung zurückspielen](#sicherung-wiederherstellen) · [Startprobleme lösen](#startprobleme-und-diagnose) · [Schlagwortregister](#schlagwortregister)

## Einstieg und Hauptfenster

### Erste Schritte und Dokumentation

**Oben → Über dieses Programm → Dokumentation öffnen** öffnet die lokal mitgelieferte Anleitung. NetMon zeigt Verbindungen, Systemzustand und Sicherheitsmeldungen. Du kannst im Programm auch Laufwerke verwalten, Radio hören und Sicherungen aufrufen. Im Browser findest du mit Strg+F einzelne Schaltflächen. Im [Schlagwortregister](#schlagwortregister) springst du vom Begriff zur passenden Aufgabe. Für einen geführten Rundgang nutze [Setup → Tour](#geführte-touren).

1. Sieh beim ersten Start unter **Log → NetMon** nach fehlenden Komponenten.
2. Prüfe in der **Ampel** den Verbindungszustand. Ein Klick auf eine Statusanzeige kann direkt zum zugehörigen Bereich führen. Der Tooltip beschreibt die jeweilige Aktion.
3. Lies vor einer Änderung die Vorschau. Lege vor umfangreichen Eingriffen eine [Sicherung](#netmon-sichern) und gegebenenfalls einen [System-Snapshot](#timeshift-und-datensicherung) an.

Im Infofenster findest du auch **Lizenz öffnen**, **Drittanbieter-Hinweise öffnen** und **NetMon Roots unterstützen**. **Jetzt auf neue Version prüfen** fragt die veröffentlichte Version online ab und kann zur Downloadseite führen. Für den Paketwechsel nutze [NetMon verwalten](#installation-und-paketwechsel).

### Ampel und Systemrechte

**Links → Ampel → Kernstatus** und **Weitere Status** zeigen unter anderem Firewall, VPN, DNS Guard, Startup Guard, DoT, Prozesse und PATH. Lies bei einem ungewohnten Symbol zuerst den Hinweis unter dem Mauszeiger. Prüfe im zugehörigen Tab, wann der Wert erhoben wurde und ob Zugriffsrechte fehlten.

Ein Rechtsklick auf die jeweilige Anzeige bietet je nach Funktion eine Prüfung, einen Wechsel des Profils oder eine echte Systemaktion. Beispielsweise öffnet ein Linksklick auf **Startup Guard** die Ansicht, über das Kontextmenü kannst du die Prüfung auslösen. **Baseline neu erstellen** verändert den Vergleichsstand.

**Systemrechte freischalten** dient zur Autorisierung privilegierter Aufgaben. Prüfe die angeforderte Aktion im Dialog oder Terminal. Sind Rechte abgelaufen, autorisiere die gewünschte Aufgabe erneut. Teile dein Passwort weder im Log noch im Chat.

### Terminal und Analysemodus

**Links → Ampel → Terminal → ▾** oder ein Rechtsklick auf **Terminal** öffnet die Auswahl zwischen **Analysemodus** und **Als eigenes Fenster öffnen**. Der Hauptknopf nutzt die gespeicherte Startart. Im Analysemodus stehen Terminal und Tabs nebeneinander. Die übrigen Bedienbereiche sind vorübergehend ausgeblendet.

Mit **Kopieren** und **Einfügen** oder Strg+Umschalt+C und Strg+Umschalt+V überträgst du Text. Prüfe eingefügte Befehle vor der Ausführung. **Strg+C** unterbricht einen laufenden Vorgang. **Leeren** räumt die Anzeige auf. Per Rechtsklick im eingebetteten Terminal kannst du die Auswahl ändern, alles kopieren, zum Ende springen und die Schriftgröße anpassen.

**Abdocken** verschiebt die Sitzung in ein eigenes Fenster. Wähle wieder **Analysemodus**, um sie anzudocken. Beende wichtige Arbeiten vor **Schließen**. Falls das Einbetten wegen Bildschirmbreite oder fehlendem GTK3/VTE und X11/XWayland scheitert, wähle das eigene Fenster.

### Internet und öffentliche IP

**Links → Ampel → IP holen** fragt die öffentliche IP-Adresse ab. **Whoami** liefert Angaben zur aktuellen Verbindung. Für solche Abfragen muss ein externer Dienst erreichbar sein. Nach einem VPN-Wechsel kann die Anzeige von Adresse und Land noch kurz den vorherigen Stand zeigen.

**AUS** und **AN** im Internetbereich steuern den Netzzugang des Rechners. Speichere laufende Übertragungen und beachte den Bestätigungsdialog. Bei Fernzugriff kann die Sitzung abbrechen.

Unter **Setup → Allgemein → Start & System → Internetprüfung des Systems erlauben** siehst du den aktuellen NetworkManager-Schalter. Das **ⓘ** daneben öffnet die Erläuterung und zeigt die konfigurierte Prüfadresse. NetMon übernimmt Änderungen erst beim Anklicken. NetworkManager speichert die Einstellung systemweit. Sie bleibt nach einem Neustart und nach dem Entfernen von NetMon bestehen.

Bei ausgeschalteter Internetprüfung entfallen die regelmäßigen Anfragen von NetworkManager. Dadurch öffnen sich Anmeldeseiten in Gäste-WLANs eventuell nicht mehr automatisch.

NetMon prüft die Verbindung dann selbst mit einem Ping an Cloudflare oder Google, bei unveränderter Verbindung höchstens einmal pro Minute. Bei einem Netz- oder VPN-Wechsel prüft NetMon erneut. Bei aktivem VPN läuft der Ping normalerweise durch den Tunnel. Ohne VPN sieht der Anbieter deine IP-Adresse. Gegen Verbindungen am VPN vorbei schützt der aktive [Killswitch](#killswitch-und-ipv6).

Wenn Webseiten nicht laden, prüfe zuerst Internetstatus, VPN und [Killswitch](#killswitch-und-ipv6), dann **Netz → Routing Tabelle (ip route)** und **DNS → DNS-Health-Check**. Wenn nur ein Ziel auffällt, vergleiche [Trace](#trace) und [MTR](#mtr-und-paketverlust). Ein fehlgeschlagener IP-Abruf allein erklärt die Ursache noch nicht.

### Systemaktionen und Schnellzugriff

**Oben → System → Ausführen** führt die zuvor gewählte Rechneraktion aus. Wähle **Reboot**, **Abmelden**, direktes Ausschalten oder eine Verzögerung von 15, 30, 45 oder 60 Minuten. Sichere offene Dokumente vorher. Um einen geplanten Stopp aufzuheben, wähle **Shutdown abbrechen → Ausführen** und prüfe die Rückmeldung.

**Rechts → Schnellzugriff** bündelt Timeshift, Paketlisten, Systemaktualisierung, Entfernen nicht benötigter Pakete, Zurücksetzen des Netzwerk-Stacks, **NetMon neu starten** und **Menü aktualisieren**. Für einen reinen Programmneustart genügt **NetMon neu starten**. Die Auswirkungen der anderen Aktionen stehen unter [Systempflege](#systempflege-und-netzwerk-reset).

### VPN und WireGuard

**Links → VPN → WireGuard-Profile (.conf) einlesen** importiert eine Konfiguration. Verwende nur ein Profil aus vertrauenswürdiger Quelle. **WireGuard-Profile neu einlesen** aktualisiert die Liste bereits vorhandener Profile.

1. Belege die beiden Hauptschalter unter [System → VPN Slots → Standard-VPN links](#vpn-slots-zuordnen).
2. Klicke links auf den Profilnamen oder rechts unter **VPN-Slots** auf den gewünschten Eintrag. Prüfe anschließend **Ampel → VPN (WireGuard)** und das Log. NetMon aktualisiert nach erfolgreichem Wechsel die öffentliche IP und das Exit-Land.
3. **VPN AUS** trennt den Tunnel. Das anschließend gewünschte DNS-Profil stellst du unter **Setup → Allgemein → Start & System → DNS nach VPN-Aus** ein.

Beim Profilwechsel können auch die zugehörigen UFW-Regeln für Schnittstelle und UDP-Endpunkt angepasst werden. Das gilt auch bei ausgeschaltetem Killswitch. Prüfe danach bei Bedarf die [Firewall](#firewall-und-ufw).

### Killswitch und IPv6

**Links → Killswitch → Killswitch AN** soll Verbindungen außerhalb des vorgesehenen VPN-Wegs begrenzen. Fällt der Tunnel aus, kann dadurch auch das Internet ausfallen. Prüfe zuerst den VPN-Status und den letzten Eintrag im Log. **Killswitch AUS** hebt den Schutz auf und kann Verkehr über den normalen Anschluss zulassen.

Der Killswitch sperrt auch Verbindungen, die beim Einschalten bereits offen sind. Downloads, Anrufe oder Freigaben im Heimnetz können dadurch abbrechen, wenn sie nicht über den VPN-Tunnel laufen.

**Fernzugriff:** Bei aktivem Killswitch ist der Rechner über den normalen Anschluss nicht mehr per SSH erreichbar. Das gilt auch, wenn eine UFW-Regel SSH erlaubt. Bestehende SSH-Sitzungen reagieren nicht mehr. Andere Dienste, die auf Verbindungen von außen warten, sind ebenfalls betroffen. Auch nach einem Neustart bleibt die Sperre aktiv. Schalte den Killswitch deshalb nur ein, wenn du den Rechner direkt bedienen kannst.

**Nach dem Update auf 1.1.27:** War der Killswitch schon vor dem Update eingeschaltet, klicke danach einmal auf **Killswitch AN**. Erst dann sind auch bereits offene Verbindungen gesperrt. Bis dahin können sie am VPN vorbei weiterlaufen. NetMon weist beim Start im Log darauf hin.

Wenn NetMon nach einem Fehler eine manuelle Prüfung der Wiederherstellung verlangt, kontrolliere die tatsächlich geltenden Netzwerk- und Firewall-Einstellungen. Bestätige **Wiederherstellung manuell geprüft …** im Kontextmenü erst nach der Kontrolle.

**Links → IPv6 → IPv6 AN** oder **IPv6 AUS** ändert die Verfügbarkeit von IPv6. Prüfe vorher, ob deine Verbindung oder dein VPN IPv6 benötigt. Für die Kombination mit VPN und DNS siehe [ISP-Stealthmodus](#isp-stealthmodus).

### Speedtest und Server-ID

**Rechts → Speedtest → Server-IDs abrufen** fragt bis zu 20 Server ab. Unter **Log → NetMon** findest du ID, Anbieter, Ort, Land und gegebenenfalls Entfernung.

Trage eine ID in **Server-ID** ein und klicke **Speichern**. Für die automatische Auswahl speichere das leere Feld. Erst **Speedtest starten** misst die Verbindung und erzeugt dabei Datenverkehr. Vergleiche das letzte Ergebnis mit dem **Speedtest-Verlauf**. NetMon merkt sich die letzten fünf Messungen. Ping beschreibt die Antwortzeit, Jitter deren Schwankung. Download und Upload zeigen die Übertragungsraten. Für Vergleichsmessungen halte Server und VPN-Profil gleich.

Die Liste hängt vom Onlinedienst und dem installierten Werkzeug ab. NetMon unterstützt `speedtest` und `speedtest-cli`. Fehlt das Werkzeug, nutze den [Preflight](#preflight-und-komponenten).

## Log

### NetMon-Log markieren und analysieren

**Log → NetMon → Analyse mit Chad** verwendet den markierten Text im NetMon-Protokoll.

1. Markiere die Meldung zusammen mit einigen Zeilen davor und danach. Strg+A markiert das gesamte Log. Prüfe es auf private Daten.
2. Klicke **Analyse mit Chad** oder rechts in die Auswahl und wähle **Auswahl an Chad Analyse senden**. Ohne Markierung fordert NetMon dich zur Auswahl auf.
3. Prüfe die vorbereitete Aufgabe unter **Chad**. Falls der Tab nicht automatisch wechselt, öffne ihn selbst. Für die Auswertung siehe [Online analysieren](#analyse-vorbereiten-und-online-auswerten).

**Log leeren** löscht die Anzeige und die zugehörige Laufzeit-Logdatei. **Auto Log clear** leert sie beim Start. Sichere benötigte Zeilen vorher. Ein Link wie **Zur Firewall springen** führt direkt zur passenden Ansicht. Linux-Meldungen findest du unter [System-Logs](#system-logs-und-protokolle).

### Preflight und Komponenten

**Log → NetMon → Preflight neu prüfen** ermittelt, welche Programme für die Funktionen verfügbar sind. Suche im Log nach dem konkreten Werkzeug, etwa `traceroute`, `mtr`, `nmap`, `clamav` oder `tcpdump`.

Öffne **Fehlende Komponenten installieren** oder **Setup-Assistent öffnen**. Die Beschriftung hängt vom Prüfergebnis ab. Unter **Installieren** markierst du die benötigten Komponenten und prüfst die Liste vor **Auswahl installieren**. Auf **Entfernen** kannst du angebotene Komponenten abwählen oder gezielt zur Entfernung markieren. Prüfe vor **Auswahl entfernen**, ob andere Programme sie benötigen.

Paketaktionen können Systemrechte und Netzwerkzugriff erfordern. Lies die Ausgabe im Terminal und wiederhole danach den Preflight. Ein fehlendes Zusatzwerkzeug betrifft häufig nur den zugehörigen Tab.

### Bild im Log

**Log → NetMon → Bild auswählen** öffnet die Bildauswahl. Wechsle mit **Ordner...** das Verzeichnis und mit den Pfeilen das Motiv. **Auswahl schließen** beendet die Auswahl. Über den Bildschalter blendest du das Motiv ein oder wieder aus. Blende es aus, wenn du Text lesen oder markieren möchtest.

### System-Logs und Protokolle

**Log → System-Logs → Protokolle** liest beim Öffnen die gewählte Quelle. Für einen Startfehler wähle **Systemfehler & Warnungen → Letzter Start**. Für Hardware nutze **Kernel & Hardware**, für Verbindungsprobleme **Netzwerk, VPN & DNS** oder **Firewall (UFW)**.

**Zeitraum** begrenzt Journalabfragen auf diesen Start, den letzten Start, die letzte Stunde oder heute. **Anmeldungen (auth.log)** und **Pakete (apt/dpkg)** lesen die letzten Dateizeilen. Beachte Hinweise auf fehlende Dateien, Rechte oder ältere Journalstände.

Wähle die Zeilenzahl, klicke **Aktualisieren** und grenze die Ausgabe mit **Filter** ein. **Leeren** leert hier die Anzeige. Für eine Auswertung markiere die relevanten Zeilen und wähle **Mit Chad analysieren…**. Lies vor der Übergabe die [Vorschau](#vorschau-für-systemdaten).

### Systemdateien lesen und prüfen

**Log → System-Logs → Systemdateien** zeigt die verfügbaren Konfigurationsdateien. Nutze **Dateien filtern**, wähle eine Datei und suche über **Im Inhalt suchen** und die Pfeile. **Aktualisieren** lädt den Stand neu. Bei geschützten Dateien kann **Mit Adminrechten lesen** angeboten werden.

- **Einhängepunkte** enthält `fstab` und gegebenenfalls `crypttab`. **fstab prüfen** verwendet `findmnt`. Lies Warnungen und die Originalausgabe, bevor du einen Datenträger einhängst.
- **Netzwerk & DNS** hebt in `nsswitch.conf` die Zeile `hosts:` hervor. **hosts prüfen** kontrolliert das Format, **resolv.conf prüfen** die Nameserver-Einträge.
- Bei AppArmor prüft **Profil prüfen** die Syntax. **Paketquellen prüfen** kontrolliert die gewählte APT-Datei lokal.
- **Firewall** zeigt gespeicherte Regeldateien. Laufende Regeln stehen unter [Security → Firewall](#firewall-und-ufw).

Je nach Datei findest du die Prüfaktion auch mit Rechtsklick auf den Eintrag. Eine fehlerfreie Syntax sagt noch nichts darüber aus, ob der Inhalt für deinen Rechner richtig ist.

### Systemdateien bearbeiten

**Log → System-Logs → Systemdateien → Datei auswählen → Bearbeiten** steht bei unterstützten Hosts-Dateien und AppArmor-Profilen zur Verfügung. Erstelle den Entwurf, klicke **Änderungen prüfen** und vergleiche die betroffenen Zeilen. Über **Zurück zum Entwurf** kannst du korrigieren. Erst nach **Speichern** und der erforderlichen Autorisierung wird geschrieben. Beachte den gemeldeten Sicherungspfad und lade den Stand erneut.

Bei `resolv.conf` führt **DNS bearbeiten** zur [Profilverwaltung](#dns-profile-und-manueller-dns). Bei unterstützten APT-Dateien im Deb822-Format prüfe vor dem Aktivieren oder Deaktivieren **aller Quellen in der Datei**, welche weiteren Einträge betroffen sind. Für den Vergleich mehrerer Quellen nutze [Repos](#repos-und-paketquellen).

Fehlt die Aktion, prüfe Dateityp und Schreibschutz. Ein angezeigtes Linkziel oder ein Prüfbericht ist keine allgemeine Schreibfreigabe.

### Vorschau für Systemdaten

**Log → System-Logs → Protokolle → Mit Chad analysieren…** öffnet eine Vorschau. In **Systemdateien** erreichst du die Aktion per Rechtsklick im Text. Markiere zuerst den Ausschnitt, sonst wird der angezeigte Text verwendet. Die Vorschau ist auf 400 Zeilen und 60.000 Bytes begrenzt. Bei Protokollen bleiben die neuesten Zeilen, bei Systemdateien der Anfang des Ausschnitts erhalten.

Lies die anonymisierte Vorschau vollständig. Prüfe besonders Namen, Pfade, IP-Adressen und Zugangsdaten. Bei sensiblen Resten brich ab und verkleinere die Auswahl. **An Chad übergeben** bereitet die Aufgabe im Chad-Tab vor. Ist Chad deaktiviert, kannst du die Vorschau weiter prüfen. **Prompt für externen Chat…** bietet eine getrennte Vorschau zum Kopieren an.

Für das normale [NetMon-Log](#netmon-log-markieren-und-analysieren) ist eine Markierung erforderlich. Für Fragen zur Bedienung genügt die [NetMon-Hilfe](#netmon-hilfe-im-chat) ohne Protokollauszug.

## Trace

### Trace starten und Hops lesen

**Trace → Trace Aktionen → Zielauswahl → Trace starten** zeigt die Zwischenstationen zum Ziel. Für einen eigenen Rechnernamen oder eine IP nutze **Freies Ziel / IP**. Denselben Start findest du links unter **Diagnose → Trace**.

Lies zuerst **Trace Bewertung**, dann **Trace Hops** und **Rohdaten / Hinweise**. Hop ist die Station auf dem Weg, **RTT (ms)** die gemessene Hin- und Rücklaufzeit in Millisekunden. Ein Stern bedeutet, dass für diese Probe keine Antwort vorliegt. Wenn spätere Stationen antworten, besteht der Weg dahinter offenbar weiter.

**Hop Lookup (Land/Provider)** ergänzt bei verfügbaren Daten die Zuordnung der Adressen. Behandle Ortsangaben als Hinweise. **Analyse mit Chad** bereitet die vorhandene Ausgabe vor. **Anzeige leeren** entfernt die Ansicht. Für wiederkehrende Aussetzer siehe [MTR](#mtr-und-paketverlust).

## Netz

### Verbindungen nach Prozess filtern

**Netz → Verbindungen Aktionen → Verbindungen (PID) aktualisieren** zeigt aktuelle Verbindungen mit verfügbaren Prozessangaben. Lies die **Verbindungen Bewertung**, markiere eine Zeile und prüfe die **Verbindungsdetails**. Vergleiche lokale Adresse, Gegenstelle, Zustand und Prozess. Je nach Rechten kann die PID fehlen.

Gib Freitext, Prozessname, PID oder Zustand ein. **Nur externe** grenzt auf externe Gegenstellen ein, **Nur ESTABLISHED** auf aufgebaute Verbindungen. Klicke **Filter anwenden**. Wenn die Liste leer bleibt, nutze **Filter leeren** und aktualisiere erneut. **Anzeige leeren** leert die Darstellung, laufende Verbindungen bleiben bestehen.

**Analyse mit Chad** bereitet Verbindungsdaten vor. Prüfe die Gegenstellen vor dem Senden. Für die Herkunft eines Prozesses siehe [Prozesse](#prozesse-und-process-guard), für die übertragene Datenmenge [iftop](#iftop-und-datenverkehr).

### ARP und Routing

**Netz → ARP Tabelle (arp -a)** zeigt bekannte Zuordnungen von Adressen im lokalen Netz. Der Cache kann unvollständig sein. Ein fehlender Eintrag belegt daher keinen Geräteausfall.

**Netz → Routing Tabelle (ip route)** zeigt die Wege zu Netzen. Suche bei Verbindungsproblemen nach der Standardroute und prüfe die Schnittstelle. Vergleiche den Stand vor und nach dem VPN-Wechsel. **Alles aktualisieren** erneuert die Ansichten für Verbindungen, ARP und Routing zusammen. Die Einzelabfragen findest du auch links unter **Verbindungen**. Für den Weg bis zum Ziel siehe [Trace](#trace-starten-und-hops-lesen).

## DNS

### DNS Guard und Resolver

**DNS → DNS-Steuerung → DNS Guard aktivieren** schaltet die Überwachung der DNS-Server ein. Prüfe die angezeigte Regel, den aktiven Resolver, Konflikte, Guard-Status und letzte Aktion. Bei aktivem VPN wird dessen DNS bevorzugt. Je nach Zustand kann der Guard eine Korrektur anstoßen.

**DNS → DNS-Experte / Wartung → DNS-Status aktualisieren** liest den aktuellen Zustand. Unter **Links → Standard / Core → DNS** zeigen **DNS Status (nmcli)** und die Resolver-Abfrage die unterschiedlichen Sichten von NetworkManager und System. Vergleiche sie mit dem gewünschten Profil, bevor du eingreifst.

Bei abweichenden Adressen nutze die [DNS-Prüfungen](#dnssec-und-dns-reparatur). Bei Problemen unmittelbar nach dem Trennen eines VPN kontrolliere **Setup → Allgemein → Start & System → DNS nach VPN-Aus**.

### DNS-Profile und manueller DNS

**DNS → Manueller DNS → DNS verwalten...** öffnet die Profilverwaltung. Wähle eine Zeile zum Bearbeiten oder **Neu** für einen neuen Eintrag. Prüfe Namen, Server und Kategorie, dann **Speichern**. Mit **Als aktiv setzen** wählst du einen Eintrag. Vergewissere dich vor **Löschen**, dass kein Start- oder VPN-Profil darauf angewiesen ist.

Für einen einzelnen Server gib im Bereich **Manueller DNS** die Adresse ein und klicke **Zur Auswahl hinzufügen**. Prüfe links unter **Standard / Core → DNS** die Auswahl und nutze **DNS anwenden**, um die Verbindung umzustellen. Kontrolliere danach über **DNS-Status aktualisieren**, welcher Server tatsächlich verwendet wird.

### DNSSEC und DNS-Reparatur

**DNS → DNS-Experte / Wartung** bietet mehrere Prüfungen an.

- **DNSSEC prüfen** prüft die Validierung signierter DNS-Antworten. Die Einstellung änderst du links unter **Standard / Core → DNS → DNSSEC-Modus anwenden**.
- **DNS-Health-Check** hilft, Probleme mit der Erreichbarkeit oder der Namensauflösung einzugrenzen.
- **DNS-Konfiguration prüfen** vergleicht den aktiven Zustand mit den erwarteten DNS-Einstellungen. Prüfe dabei VPN und [DoT](#dot-und-dns-over-tls).

Sichere die Fehlerausgabe vor **DNS-Ausgabe leeren**. **Analyse mit Chad** bereitet die Ausgabe für eine Erklärung vor. **DNS reparieren** kann die Netzwerkkonfiguration verändern. Lies die Vorschau, bestätige nur die gewünschten Schritte und wiederhole die Prüfung. **DNS Repair Rollback** dient zum Zurücknehmen der unterstützten Reparatur bei vorhandenem Rücksetzstand.

### DoT und DNS over TLS

**DNS → DNS over TLS** zeigt den Zustand der verschlüsselten DNS-Verbindung. Prüfe den gewählten Server, nutze **DoT AN**, danach **DoT-Status** und **DoT testen**. Vergleiche den letzten Test mit dem aktuellen Status. **DoT AUS** deaktiviert die NetMon-DoT-Einstellung.

Bei aktivem VPN kann die globale DoT-Konfiguration mit den DNS-Vorgaben des Tunnels kollidieren. Prüfe zuerst den Resolver und die Konfliktmeldung. Wähle **DoT Leak-Konflikt beheben** nur für den angezeigten Konflikt und kontrolliere anschließend **DNS-Konfiguration prüfen**. DNSSEC und DoT prüfen verschiedene Eigenschaften. Siehe [DNSSEC](#dnssec-und-dns-reparatur).

## Chad

**Chad → Chad-Anbindung aktiv** schaltet die Chat- und Analysefunktionen frei. Chad kann Bedienfragen beantworten und dir bei der Einordnung ausgewählter Ausgaben helfen. Für die Online-Funktionen richtest du einmal unter **Chad Setup → Chad Analyse / OpenAI → Zugang** ein [ChatGPT-Konto oder einen API-Key](#chatgpt-konto-und-api-key) ein.

- Du suchst eine Funktion? Setze unten das Häkchen bei [NetMon-Hilfe einschalten](#netmon-hilfe-im-chat), schreibe die Frage und klicke **Senden**.
- Du möchtest eine Fehlermeldung erklären lassen? Markiere sie im [Log](#netmon-log-markieren-und-analysieren) und prüfe den Auftrag vor **Online analysieren**.
- Du möchtest ohne direkte Online-Anbindung arbeiten? Bereite den Text lokal vor und nutze **Auswahl als Chad-Prompt kopieren** im Kontextmenü der Ausgabe.

### NetMon-Hilfe im Chat

**Chad → unten neben der Eingabe → NetMon-Hilfe einschalten → Senden** ergänzt deine Frage um passende Abschnitte dieser Anleitung. Aktiviere vorher **Chad-Anbindung aktiv** und richte den [Zugang](#chatgpt-konto-und-api-key) ein.

1. Setze das Häkchen. Beim Programmstart ist es ausgeschaltet.
2. Nenne die Funktion und dein Ziel, etwa „Wie öffne ich die Festplatte Media im Dateimanager?“ oder „Wo speichere ich Radioaufnahmen pro Sender?“.
3. Klicke **Senden**. NetMon sucht lokal anhand deiner aktuellen Frage im Handbuch und im Schlagwortregister. Der ausgewählte KI-Dienst erhält bis zu zwei passende Abschnitte zusätzlich zur normalen Chat-Anfrage. Chad soll Kapitel und Menüpfad nennen und fehlende Angaben offenlassen.

Das Häkchen allein verschickt nichts. Beim Senden können bisherige Chatnachrichten und vorgemerkte Anhänge mitgehen. Die Hilfe liest dafür keine Systemprotokolle aus. Sie gilt für Chatfragen. **Online analysieren** verwendet den vorbereiteten Analyseauftrag. Ohne Onlineverbindung kannst du über **Über dieses Programm → Dokumentation öffnen** selbst nachlesen.

### Chat und Dateien

**Chad → Chad-Anbindung aktiv** schaltet die Bedienung frei. Wähle das verfügbare Modell und gegebenenfalls den Reasoning-Aufwand für die Bearbeitung. Wenn kein Modell verfügbar ist, prüfe [Chad Setup](#chatgpt-konto-und-api-key).

Schreibe die Frage unten ins Eingabefeld. Umschalt+Enter fügt eine neue Zeile ein, Enter oder **Senden** startet die Online-Anfrage. Bei aktivierter [NetMon-Hilfe](#netmon-hilfe-im-chat) zählt für die Suche die aktuelle Frage. Wiederhole bei einer Rückfrage den Namen der Funktion.

Mit **Datei einfügen** wählst du beispielsweise Text, PDF, DOCX oder ein Bild. Prüfe importierten Text, Kürzungshinweise und vorgemerkte Bilder. Bei gescannten PDFs kann auslesbarer Text fehlen. Für neue Themen mit privaten Daten leere den bisherigen Verlauf vor der Eingabe. Sende keine Passwörter, privaten Schlüssel oder ungeprüften Protokolle. Der Dienst kann bis zu zwölf aktuelle Chatnachrichten erhalten.

### Analyse vorbereiten und online auswerten

**Ausgangstab → Analyse mit Chad → Chad → Online analysieren** ist der Weg für eine vorbereitete Auswertung. Starte zuerst die gewünschte lokale Prüfung. Manche Schaltflächen erwarten eine ausgewählte Zeile, das [NetMon-Log](#netmon-log-markieren-und-analysieren) einen markierten Text.

1. Klicke im Ausgangstab auf die Analyseaktion. Bei deaktivierter Anbindung oder fehlenden Daten beachte den Hinweis. Wiederhole nach der Korrektur die Vorbereitung und prüfe die Quelle.
2. Unter **Chad Setup → Chad Analyse / OpenAI** steuerst du den automatischen Wechsel zum Chad-Tab und das Vorschau-Popup. Öffne **Chad** bei Bedarf selbst und wähle den Filter **Alles**.
3. Lies den vorbereiteten Text. **Online analysieren** nutzt diesen Auftrag und gegebenenfalls vorgemerkte Bilder. Prüfe die Bestätigung vor der Übertragung.

Alternativ kopiert **Prompt kopieren & ChatGPT öffnen** den Text in die Zwischenablage. Füge ihn selbst mit Strg+V im Browser ein und hänge benötigte Bilder dort an. Für den kombinierten [Security Systemcheck](#security-systemcheck-ausführen) gilt ein eigener Ablauf mit direkter Online-Auswertung.

### Textauswahl und Kopieren

**Chad → Ausgabe / Analyse / Chatverlauf → Rechtsklick** bietet Aktionen für markierten Text. Mit **Kopieren** übernimmst du den Text in die Zwischenablage. **In Chat-Eingabe einfügen** setzt den Inhalt unten in die Eingabe. Überprüfe ihn vor dem Senden. Bei Codeblöcken kopiert das Symbol im Kopf des Blocks dessen Inhalt. Prüfe jeden Befehl, bevor du ihn im [Terminal](#terminal-und-analysemodus) ausführst.

In den Ausgaben von Log, Trace, DNS, MTR, Nmap, iftop und htop sowie in vielen Detailansichten unter Security findest du **Auswahl an Chad Analyse senden** und **Auswahl als Chad-Prompt kopieren**. Markiere gezielt den Teil, den du erklären lassen möchtest. Unter **System → HDD** kannst du dafür auch Text im Informationsbereich markieren. Prüfe Laufwerkskennungen und persönliche Pfade.

Für **Log → System-Logs** gibt es eigene Aktionen mit [anonymisierter Vorschau](#vorschau-für-systemdaten). Für die Übersetzung von Lynis-Befunden siehe [Lynis-Audit](#lynis-audit).

### Verlauf und Anzeige

**Chad → Ausgabe / Analyse / Chatverlauf** zeigt Vorbereitung, Ergebnisse und Antworten. Wechsle bei fehlenden Texten von **Nur Antworten** oder **Nur Ergebnisse** zu **Alles**. Bei eingeklappten Aufträgen kannst du den verwendeten Prompt wieder anzeigen. Mit **A−**, **A+** und **100 %** änderst du die Schriftgröße oder setzt sie zurück.

**Analyse sichern** speichert als JSON unter anderem Auftrag, Ergebnis und Chatverlauf. Wähle TXT für den lesbaren Text und in beiden Fällen einen privaten Speicherort. **Analyse einlesen** öffnet eine gespeicherte Analyse. Kontrolliere vor einer erneuten Online-Auswertung den geladenen Inhalt.

**Analyse leeren** setzt auch Chatverlauf, vorgemerkte Dateien und den aktuellen Auftrag zurück. Sichere benötigte Ergebnisse vorher. Zum Ausblenden bestimmter Einträge reicht der Anzeigefilter.

## Chad Setup

### ChatGPT-Konto und API-Key

**Chad Setup → Chad Analyse / OpenAI → Zugang** bietet zwei Verbindungen. Aktiviere im Tab **Chad** die Option **Chad-Anbindung aktiv**, wenn die Bedienelemente gesperrt sind.

- **ChatGPT-Abo → Mit ChatGPT fortfahren** verbindet dein ChatGPT-Konto ohne separaten API-Key. Schließe die Anmeldung ab, wähle das Konto und warte auf die Modellliste. Über **Konto hinzufügen** kannst du ein weiteres Konto einrichten. **Abo-Nutzung** öffnet die Nutzungsübersicht. **Abmelden** trennt den gewählten Zugang.
- **OpenAI-API** verwendet einen API-Key. Gib ihn im Schlüsselfeld ein und wähle das Modell. **Speichern** und **Laden** nutzen den System-Schlüsselbund, sofern verfügbar. **Leeren** leert das Eingabefeld. **Löschen** entfernt den gespeicherten Schlüssel. Beachte die Rückmeldung, wenn der Schlüsselbund fehlt.

Prüfe **KI Status** und die Modellauswahl. Bei fehlender Verbindung kannst du einen lokal vorbereiteten Prompt weiterhin kopieren. Für Fragen zum Programm schalte unten im [Chat](#netmon-hilfe-im-chat) die Hilfe ein.

### Analyseprofil und Antwortstil

**Chad Setup → Chad Profil** bietet Anfängerprofil, Sicherheitsfokus, Netzwerkfokus, Expertenprofil und eigene Einstellungen. Unter **Analysemodus** wählst du Anfänger, Standard oder Experte.

**Analyse Filter** grenzt Warnungen ein und steuert Empfehlungen, verständliche Erklärungen, Rohdaten und technische Details. Du kannst normale Dienste, bekannte harmlose Prozesse und Entwicklungshinweise zu VS Code, Codex oder Docker reduzieren. Prüfe bei unerwartet kurzen Ergebnissen die aktiven Filter. Rohdaten können zusätzliche persönliche Informationen enthalten.

**Analyse Schwerpunkte** gewichtet Sicherheit, DNS, Netzwerk, Prozesse, Firewall, Leistung, Optimierung und Rootkit-Hinweise. **KI Antwortverhalten** legt fest, ob du kurze oder ausführliche Antworten, Einzelschritte, Befehlserklärungen, Risikoeinstufung und priorisierte Empfehlungen möchtest. Beispiel für Einsteiger sind Anfängermodus und Schritt-für-Schritt-Erklärungen.

### Vollbild und Schriftgröße

Oben rechts öffnet **Vollbild** den Chad-Chat bildschirmfüllend. **A−**, **A+** und **100 %** ändern dort die Schriftgröße des Verlaufs. Mit **Vollbild beenden** oder **Esc** kehrst du zur normalen Ansicht zurück. Verlauf und Eingabe bleiben erhalten.

**Analysemodus** unter **Vollbild** öffnet das [Terminal neben Chad](#terminal-und-analysemodus). Ein Klick aus dem Vollbild führt zuerst zurück zur normalen Fensteransicht.

### Systembewertung und bisherige Ergebnisse

**Chad Setup → Systembewertung** fasst kritische Punkte, Warnungen und Hinweise zusammen. **Letzte Analysen** zeigt Zeitpunkt, Art, Status und Zähler. **KI Status** nennt, soweit verfügbar, Verbindung, Modell, Antwortzeit, letzte Analyse und Tokenverbrauch. Ein alter Eintrag beschreibt den damaligen Stand.

Um mehrere Prüfungen neu auszuführen, nutze den [Security Systemcheck](#security-systemcheck-ausführen).

### Security Systemcheck ausführen

**Rechts → Security Systemcheck → Systemcheck ausführen** startet lokale Prüfungen nacheinander und sendet die Zusammenfassung anschließend direkt zur Online-Analyse an Chad. Entscheide vor dem Start, ob du diese Daten senden möchtest. Dafür brauchst du eine aktive Chad-Anbindung und eine verfügbare Verbindung.

Wähle unter **Chad Setup → Systemcheck Profile** Schnellcheck, Sicherheitscheck, Netzwerkcheck, Komplettanalyse oder Benutzerdefiniert. Kontrolliere rechts die tatsächlich gesetzten Häkchen für Security-Zusammenfassung, Startup Guard, PATH Guard, Process Guard, Lynis, rkhunter und ClamAV. Für einzelne Prüfungen können Systemrechte nötig sein.

Verfolge den Fortschritt im Chad-Tab. Vergleiche nach Abschluss die Zahl der Ergebnisse mit der Auswahl. Fehlende Werkzeuge, fehlende Rechte oder bereits laufende Prüfungen können zu übersprungenen Bereichen führen. Für eine rein lokale Kontrolle nutze die Einzelprüfung im jeweiligen [Security-Tab](#security).

## Secure Browser

### Secure Browser starten

**Secure Browser → Secure Browser starten** öffnet die eigenständige Profilverwaltung. Wähle dort das gewünschte Profil und starte Firefox. Getrennte Profile halten Cookies, Verlauf und Logins auseinander. Prüfe vor dem Anmelden, welches Profil aktiv ist.

Ist der Starter während der Sitzung deaktiviert, prüfe das bereits geöffnete Fenster. Meldet NetMon eine fehlende Anwendung, benötigst du das eigenständige Modul. **Setup → Allgemein → Standalone-Apps im Startmenü → Secure Browser im Startmenü anzeigen** steuert den Menüeintrag.

Für NetMons eigenen Browser gibt es unter **Setup → Browser** einen eigenen Reiter. Siehe [Browser und Starter](#browser-und-starter).

## System

**System → System** zeigt die aktuelle Auslastung. Auf den übrigen Untertabs richtest du die Schnellzugriffe ein. Unter [HDD](#hdd-slots-einrichten) ordnest du Laufwerke zu, unter [Links](#links-im-schnellzugriff) Programme und Webseiten und unter [VPN Slots](#vpn-slots-zuordnen) deine WireGuard-Profile. Zum [Öffnen einer Festplatte](#festplatte-öffnen-und-aushängen) klicke rechts direkt auf ihren Namen.

### Systemmonitor und Temperatur

**System → System → Jetzt aktualisieren** liest die Messwerte neu ein. Vergleiche CPU-Auslastung, RAM und Swap. **Disk /** zeigt die Belegung der Systempartition. Andere Laufwerke überprüfst du unter [HDD](#hdd-slots-einrichten).

**Uptime** ist die Laufzeit seit dem Systemstart. **Sysinfo** fasst Angaben zum Betriebssystem und zur Hardware zusammen. Bei einer fehlenden CPU- oder GPU-Temperatur prüfe, ob der passende Sensor verfügbar ist. Ein Strich ist kein Messwert von null Grad. Sieh bei Bedarf unter **Log → NetMon → Preflight neu prüfen** nach der Sensorunterstützung.

Bei hoher Auslastung findest du unter [Tools → htop](#htop-und-prozessdetails) die zugehörigen Prozesse. Bei knappem Speicherplatz hilft eine Bestandsaufnahme im [Cleanup Assistant](#cleanup-assistant-und-übersicht).

### Swap verwalten

**System → System → Swap** zeigt die Nutzung des Auslagerungsspeichers. Prüfe zuerst den verfügbaren RAM und schließe speicherintensive Programme. **Swap leeren** kann Daten zurück in den Arbeitsspeicher verlagern und den Rechner vorübergehend stark belasten.

**Swapgröße bearbeiten** ändert bei unterstützter Konfiguration die Größe. Prüfe in der Bestätigung den betroffenen Pfad, den freien Plattenplatz und die neue Größe. Sichere offene Arbeiten vorher. Bei einer abgelehnten Änderung beachte den konkreten Hinweis im Log. Kontrolliere anschließend den Wert mit **Jetzt aktualisieren**. Die gespeicherten Einhängepunkte findest du unter [Systemdateien](#systemdateien-lesen-und-prüfen).

### HDD Slots einrichten

**System → HDD → HDD Verwaltung → Festplatten einlesen** aktualisiert die verfügbaren Laufwerke. Vergleiche Gerät, Dateisystem, Größe und Einhängepunkt, besonders bei gleichnamigen Datenträgern.

1. Wähle die passende Zeile und einen der fünf Slots aus.
2. Trage unter **Anzeigename** zum Beispiel Media oder Container ein und klicke **Zuordnung übernehmen**. Kontrolliere rechts die Beschriftung.
3. Für einen geeigneten zugeordneten Datenträger kannst du **Bei NetMon-Start automatisch mounten** aktivieren. Verschlüsselte Laufwerke wie LUKS sind vom Automount ausgenommen.

**Zuordnung aufheben** gibt den Platz im Schnellzugriff frei. Zum sicheren Aushängen verwende [Unmount](#festplatte-öffnen-und-aushängen).

### Festplatte öffnen und aushängen

**Rechts → HDD Slots → Name der Festplatte** öffnet das eingehängte Laufwerk im Dateimanager. Klicke beispielsweise auf **Media** oder **Container**. Über **Info** gelangst du zu **System → HDD** mit den Laufwerksangaben.

- Ist das Laufwerk ausgehängt oder gesperrt, klicke zuerst **Mount**. Prüfe Gerät und Ziel und bestätige bei Bedarf die Freigabe oder LUKS-Entsperrung im Systemdialog. Warte auf die Erfolgsmeldung und klicke danach auf den Namen.
- Bei fehlender oder veralteter Zuordnung nutze **System → HDD → Festplatten einlesen**. Kontrolliere den [Slot](#hdd-slots-einrichten) erneut. Bei einer fstab-Meldung siehe [Einhängepunkte](#systemdateien-lesen-und-prüfen).
- Vor **Unmount** speichere Änderungen und schließe geöffnete Dateien, Ordner und Terminals auf diesem Laufwerk. Vergleiche in der Bestätigung Gerät und Ziel und warte auf den Abschluss. Bei „belegt“ schließe zuerst das zugreifende Programm.

### Links im Schnellzugriff

**System → Links → Link Verwaltung** belegt die 20 Plätze unter **Rechts → Links**. Wähle einen Slot und vergib einen kurzen Anzeigenamen.

Für **Systemlink** wähle ein Programm aus der Liste. Mit **Aktualisieren** liest du die Programmauswahl neu ein. Für **Externer Link** trage einen Pfad oder eine URL als Ziel ein. **Link testen** öffnet das Ziel. Prüfe die Adresse vorher.

Speichere mit **Zuordnung übernehmen** und kontrolliere den Eintrag rechts. **Zuordnung aufheben** entfernt die Verknüpfung. Wenn eine Webseite im unerwarteten Browser öffnet, prüfe die [Browsereinstellungen](#browser-und-starter).

### VPN Slots zuordnen

**System → VPN Slots → VPN-Slot Verwaltung** ordnet vorhandene WireGuard-Profile den zehn VPN-Slots rechts zu. Wähle Slot, Profil und Anzeigenamen, dann **Zuordnung übernehmen**. **Testen** startet das gewählte Profil und kann die laufende Verbindung wechseln.

Unter **Standard-VPN links** wählst du die beiden Profile für den direkten Zugriff links und bestätigst jeweils mit **Übernehmen**. Weitere Profile kannst du [einlesen](#vpn-und-wireguard) oder [manuell einrichten](#wireguard-manuell-einrichten).

**Zuordnung aufheben** entfernt eine Slotbelegung. **Profil löschen** entfernt das betreffende Profil und bereinigt darauf verweisende Slots, Standard-VPNs und die Auswahl im Stealthmodus. Kontrolliere vor dem Löschen auch die markierte Tabellenzeile. Sie kann das zu bearbeitende Profil bestimmen, selbst wenn ein Formularfeld leer ist.

### WireGuard manuell einrichten

**System → VPN Slots → Manuelle WireGuard-Konfiguration** erstellt ein Profil aus den Daten deines VPN-Anbieters oder Administrators. Halte den privaten Schlüssel und den optionalen gemeinsamen Schlüssel vertraulich.

1. Trage Profilname, Private Key, Public Key der Gegenstelle, Address, Endpoint und Allowed IPs ein. Übernimm optional Preshared Key, DNS und Persistent Keepalive aus der Konfiguration.
2. Möchtest du einen Schnellzugriff, aktiviere **Als VPN-Slot speichern** und wähle die Nummer. Prüfe die bisherige Belegung.
3. **Profil anwenden** speichert das Profil und startet den Tunnel. Beachte Rückfragen zu bestehenden Profilen. Kontrolliere anschließend VPN-Ampel, IP und DNS.

**Felder leeren** setzt das Eingabeformular zurück. Vorhandene Profile verwaltest du in der [Slot-Verwaltung](#vpn-slots-zuordnen).

## Tools

**Tools → MTR** hilft bei Aussetzern. Wähle den Untertab nach deiner Frage.

- [MTR](#mtr-und-paketverlust) untersucht den Netzwerkweg, [Nmap](#nmap-und-lokale-ports) die Ports eines Ziels, [iftop](#iftop-und-datenverkehr) den Datenverkehr und [htop](#htop-und-prozessdetails) die Auslastung einzelner Prozesse.
- Im [Theme Studio](#theme-studio-und-pop) änderst du Farben. Unter [Radio](#radio-hören-und-sender-finden) findest du Sender, Aufnahmen und lokale Medien. [Fun](#fun-und-spiele) öffnet die Spieleliste.
- [Linux](#linux-reader-starten) startet die Befehlsdokumentation. Der [Cleanup Assistant](#cleanup-assistant-und-übersicht) hilft, Speicherplatz zu prüfen und gezielt freizugeben.

### MTR und Paketverlust

**Tools → MTR → MTR Aktionen → Ziel → MTR starten** prüft die Strecke mit wiederholten Messungen. Wähle ein Ziel oder gib es ein. Du kannst dieselbe Prüfung links unter **Diagnose → MTR** starten.

Vergleiche im Bericht Verlust und Antwortzeiten bis zum Ziel. Ein einzelner Zwischenknoten kann Messanfragen begrenzen und den übrigen Verkehr trotzdem weiterleiten. Prüfe, ob Auffälligkeiten auch an späteren Stationen und am Ziel auftreten. Wiederhole die Messung zur Zeit der Störung. **MTR Bewertung** fasst den Lauf zusammen. **Analyse mit Chad** bereitet die vorhandene Ausgabe auf. Für die einmalige Weganzeige siehe [Trace](#trace-starten-und-hops-lesen).

### Nmap und lokale Ports

**Tools → Nmap → Nmap Aktionen → Zielauswahl → Profil → Scan starten** prüft den ausgewählten Rechner. Verwende nur eigene oder ausdrücklich freigegebene Ziele. Für die Untersuchung des eigenen Rechners kannst du **localhost** wählen. Prüfe auch das Feld **Freies Ziel / IP**, bevor du startest.

Beachte Status und Fehleranzeige. Lies danach **Nmap Bewertung** und Ausgabe. Ein angezeigter Port beschreibt die Sicht von diesem Messort aus. Vergleiche ihn mit **Security → Firewall → Übersicht → Offene Ports / Dienste** und dem [Port-Abgleich](#port-abgleich-und-ssh-regeln). **Leeren** setzt die Anzeige zurück. **Analyse mit Chad** bereitet vorhandene Resultate zur Erklärung vor.

### iftop und Datenverkehr

**Tools → iftop → iftop Aktionen → Interfaces aktualisieren** listet die Netzwerkschnittstellen. Wähle das aktive Interface und eine Dauer von 10, 20 oder 30 Sekunden, dann klicke **Live Snapshot (10s)**. Maßgeblich ist die ausgewählte Dauer. Auch links unter **iftop** kannst du die Messung starten.

Erzeuge während der Messung den Verkehr, den du nachvollziehen möchtest. Bei VPN können sich die Werte der physischen Schnittstelle und des Tunnels unterscheiden. Prüfe bei leerer Ausgabe Interface, Rechte und Log. **iftop Bewertung** fasst die Ausgabe zusammen. **Analyse mit Chad** bereitet sie vor. **Anzeige leeren** entfernt die Ansicht. Zum Zuordnen einer Verbindung zu einem Programm nutze [Netz](#verbindungen-nach-prozess-filtern).

### htop und Prozessdetails

**Tools → htop → htop Aktionen → htop Snapshot** erfasst den Prozessstand. Vergleiche die angegebene Quelle, **htop Bewertung**, **Prozessübersicht** und **Rohdaten**. Mit **Ansicht aktualisieren** erneuerst du die Darstellung. Für einen neuen Messzeitpunkt erstelle einen weiteren Snapshot.

Filtere nach Name, User oder PID und bei Bedarf **Nur aktive**. Nutze **Filter anwenden** beziehungsweise **Filter leeren**. Markiere einen Prozess, um CPU, Speicher, Status und **Prozessdetails** zu prüfen.

**Auswahl kopieren** und **Auswahl an Chad** betreffen die Markierung. **Snapshot exportieren** sichert den Stand, **Analyse mit Chad** bereitet die Gesamtausgabe vor. **Anzeige leeren** entfernt die Ansicht. Prüfe private Befehlsargumente vor einer Weitergabe. Für wiederholte Überwachung siehe [Process Guard](#prozesse-und-process-guard).

### Theme Studio und Pop

**Tools → Theme Studio → Pop-Profil laden** lädt den Ausgangsstand. Gib dem Entwurf einen Profilnamen. Ändere unter **Farbanpassung** Haupt- und Panelfarbe mit **Farbe wählen** oder den Button- und Panel-Presets. Wähle als Stilrichtung Dezent, Kräftig, Warm oder Kühl und prüfe Text, Kontrast und Test-Button in der **Live-Vorschau**.

**Übernehmen** wendet das Pop-Profil an. Über **Design speichern** sicherst du es für später. **Design laden** liest ein gespeichertes Design ein. Der vorgeschlagene Ordner ist `Dokumente/NetMon/ThemeStudio`. **Pop-Standard wiederherstellen** setzt die Anpassung zurück. Speichere eigene Farben vorher.

Das Studio bearbeitet Pop. Über das Designmenü in der **Ampel** wechselst du zwischen Light, Dark, Beige und Pop (User). Die Startauswahl steht unter **Setup → Allgemein → Start & System → Design**.

### Radio hören und Sender finden

**Tools → Radio → Radio** zeigt die Senderliste. Wähle **Alle Sender** oder **★ Favoriten**, gib einen Namen in die Suche ein und blättere mit den Pfeilen durch die Treffer. **Filter …** grenzt nach Kategorien, Land und Mindestbitrate ein. Entscheide, ob unbekannte Bitraten erlaubt sind. Klicke **Filter übernehmen**. Bei fehlenden Sendern prüfe Suche, Favoriten und **Zurücksetzen** im Filter.

Unter **Aufnahme- und Radioeinstellungen → Senderliste** bestimmst du die sichtbaren Spalten. Mindestens ein Feld bleibt aktiv. Per Rechtsklick auf einen Sender kannst du ihn abspielen, zu Favoriten hinzufügen oder aus den Favoriten entfernen. **Sender verwalten → Erreichbarkeit prüfen** testet sichtbare Sender und erzeugt Netzwerkverkehr. Eine alte Statusanzeige kann sich inzwischen geändert haben.

Steuere Start, Stop, vorigen oder nächsten Sender und Lautstärke am Player oder in der Kopfzeile. Mit dem Equalizer am Player regelst du Bass, Mitten und Höhen. **Details anzeigen** nennt unter anderem Quelle, Stream-URL und Bitrate. Bei fehlendem Ton siehe [Radioausgabe](#radioausgabe-und-miniplayer). Eine leere Datenbank befüllst du über [Datenbanken](#senderdatenbanken-aktualisieren).

### Eigene Sender und Senderimport

**Tools → Radio → Sender verwalten → Sender hinzufügen** öffnet den Editor. Gib Name und Stream-URL ein, ergänze bei Bedarf Kategorie und Webseite und speichere. Über **Aktionen für ausgewählten Sender…** oder Rechtsklick findest du **Senderdaten bearbeiten**, **Stream-URL kopieren** und die verfügbaren Löschaktionen.

**Homepage-Adresse anzeigen** zeigt die geprüfte Adresse der Webseite und bietet das Kopieren an. Dafür wird kein Browser gestartet. Eine gültige Schreibweise garantiert weder den Inhalt der Seite noch das Ziel einer Weiterleitung. Die Stream-URL dient zum Abspielen.

**Senderdatei importieren** liest unterstützte XSPF-, M3U- oder PLS-Senderlisten ein. **Senderimport-Ordner** öffnet den zugehörigen Ordner. Kontrolliere nach dem Import die Treffer. Unterscheide beim Entfernen zwischen Favoriten, einem eigenen Sender und dem Löschen aus der gesamten Senderliste. Prüfe die Rückfrage genau.

### Senderdatenbanken aktualisieren

**Tools → Radio → Sender verwalten → Datenbanken** öffnet die Quellenauswahl. Du erreichst sie auch über **Aufnahme- und Radioeinstellungen → Senderdatenbank**.

Wähle die gewünschten Quellen oder eine feste Länderliste. Prüfe im **Exklusivmodus**, welche Auswahl aktiv bleibt. **Alle auswählen** bezieht sich auf Importquellen. **Datenbank aktualisieren** ruft die Sender online ab. Die **Importzusammenfassung** zeigt geladene, übersprungene und doppelte Datensätze sowie die gespeicherte Anzahl. Bei einem fehlgeschlagenen Abruf prüfe die betroffene Quelle. Der bisherige Katalog bleibt bei einem abgebrochenen Import erhalten.

Radio Browser ist die Standardquelle. **Externe Webseiten (Browser)** öffnet SHOUTcast Directory oder fmstream erst auf Klick. Die Webseiten werden bei der Aktualisierung nicht importiert. Die Dateien `radio_db.json` und `radio_db_meta.json` liegen unter `Dokumente/NetMon/Radio`. Zu den weiteren Quellen siehe [Kataloggrenzen](#radiokataloge-und-grenzen).

### Radiokataloge und Grenzen

**Tools → Radio → Sender verwalten → Datenbanken → Andere Datenbanken** bietet zusätzliche Senderkataloge an.

- **72FM Top 500 weltweit** importiert eine M3U-Senderliste mit Namen, Streamadressen, Ländergruppen und Logos. Verschachtelte Playlists und HLS-Einträge werden ausgelassen. Grenzen sind 1 MiB, 5.000 Einträge und 8.192 Zeichen pro Zeile.
- **IPRD weltweit** nutzt die kompakte M3U-Liste. Gruppen werden als Genres übernommen. Ein fehlendes Land bleibt offen.
- **Verified Radio Streams weltweit** übernimmt direkte HTTPS-Streams aus dem JSON-Katalog. Die dort hinterlegten Prüfdaten können älter sein. Nutze für eine aktuelle Kontrolle **Erreichbarkeit prüfen**.

Regulär gelten je Quelle bis zu 16 MiB und 50.000 Einträge, bei M3U außerdem das Zeilenlimit. Für alle Quellen zusammen gelten vor der Entfernung doppelter Streamadressen 128 MiB normalisierte Daten und 250.000 Einträge. Für 72FM bleiben die kleineren Grenzen bestehen. Bei einer Überschreitung bleibt der alte Bestand erhalten.

### Zufallssender und Verlauf

**Tools → Radio → Sender verwalten → Zufallssender** schaltet die zufällige Wiedergabe ein oder aus. Öffne mit **⋯** die zugehörigen Einstellungen und lege unter **Wechsel nach (Minuten)** ein Intervall zwischen 1 und 1.440 Minuten fest. Klicke **Übernehmen** und kontrolliere **Filter …**. Starte oder stoppe den Zufall dort.

Im **Verlauf** siehst du die ausgewählten Sender und ihren Status. Per Rechtsklick kannst du einen noch vorhandenen Sender zu den Favoriten hinzufügen oder aus dem Katalog löschen. Prüfe die Rückfrage besonders beim Löschen aus der gesamten Senderliste. **Liste leeren** entfernt die Verlaufseinträge. Während einer Aufnahme bleibt der Sender fest. Prüfe bei einem ausbleibenden Wechsel zuerst den Aufnahmestatus.

### Radioausgabe und Miniplayer

**Tools → Radio → Aufnahme- und Radioeinstellungen → Ton einrichten…** zeigt die Einrichtung der geschützten Radioausgabe. Prüfe bei fehlendem Ton zuerst Lautstärke, Streamstatus und Ausgabestatus. Lies die Auswirkungen der angebotenen Einrichtung oder Entfernung vor der Bestätigung. Dabei können Audiodienste neu gestartet werden. Bei fehlendem Player prüfe `mpv` im [Preflight](#preflight-und-komponenten).

**Miniplayer** öffnet die kompakte Steuerung. **Radio lösen** übergibt die Wiedergabe an das separate Fenster im dunklen Design. Warte den Wechsel ab. Über **Radio anheften** im Radiofenster oder unter **Tools → Radio** kehrst du zurück. Beende vorher laufende Mehrfachaufnahmen.

Den eigenen Starter aktivierst du unter **Setup → Allgemein → Start & System → Radio-Desktopstarter aktivieren**. Für eine festhängende Wiedergabe gibt es unter **Setup → Allgemein → System** den **Radio-Notstopp**. Warte möglichst zuerst den Abschluss von Mitschnitten ab.

### Radioaufnahmen pro Sender

**Tools → Radio → Aufnahme- und Radioeinstellungen → Speicherort für Aufnahme** legt den Aufnahmeordner fest. Aktiviere **Aufnahmen in Unterordnern pro Sender speichern**, wenn jeder Sender einen eigenen Unterordner erhalten soll. Ohne Häkchen landen die Aufnahmen direkt im gewählten Ordner.

1. Prüfe freien Speicherplatz und wähle den gewünschten Sender aus.
2. Öffne das Kontextmenü des Senders mit der rechten Maustaste und wähle **Aufnahme starten**. Kontrolliere die Statusmeldung.
3. Klicke **Aufnahme stoppen** und warte, bis die Aufnahme abgeschlossen ist. Öffne **Tools → Radio → Aufnahmen** und prüfe die Datei im gewählten Ordner oder Senderunterordner.

Bei einem externen Aufnahmeziel warte vor **Unmount** auf den Abschluss. Für mehrere parallele Streams siehe [Mehrfachaufnahme](#mehrfachaufnahme).

### Mehrfachaufnahme

**Tools → Radio → Senderliste oder Favoriten → Rechtsklick → Zur Mehrfachaufnahme hinzufügen** übernimmt einen Sender in die Auswahl. Wiederhole das für bis zu zehn Sender. Öffne **Aufnahmen → Mehrfachaufnahme …** und kontrolliere die Liste. Entferne unerwünschte Einträge vor dem Start.

Setze die maximale Aufnahmezeit zwischen 1 und 1.440 Minuten für alle Sender. **Prüfen & starten** prüft unter anderem Verbindung, Bandbreite und Encoder und kann die Aufnahmen direkt starten. Lies den Status jeder Zeile. Achte auf Laufzeit, letzten Titel, Größe und freien Platz.

**Sender stoppen** beendet einen Mitschnitt, **Alle stoppen** die gesamte Aufnahme. Warte auf die Abschlussmeldungen, bevor du das Radio löst oder anheftest. Bei knappem Speicher können alle Aufnahmen beendet werden. Kontrolliere dann die Dateien und den Status jeder Aufnahme.

### Lokale Medien und Playlist

**Tools → Radio → Lokale Medien → Medienordner wählen** öffnet die Dateiauswahl für deine Sammlung. Über die Pfeile navigierst du zurück, vor oder eine Ebene höher. **Pfad öffnen** öffnet den angezeigten Speicherort. Unter **Aufnahmen** findest du die Mitschnitte.

Wähle eine Audiodatei. Im Kontextmenü stehen **Zur Playlist hinzufügen** und **Playlist starten** zur Verfügung. Wechsle zu **Playlist**, prüfe die Reihenfolge und nutze **Entfernen** für einzelne Einträge oder **Playlist leeren** für die Liste. **Playlist speichern** sichert die Zusammenstellung, **Playlist laden** öffnet sie wieder. Halte die referenzierten Audiodateien am ursprünglichen Speicherort verfügbar.

### Visualisierung mit projectM

**Tools → Radio → Visualisierung → projectM starten** öffnet die Visualisierung. **projectM stoppen** beendet sie. Bleibt das Fenster aus, prüfe Status und **Details anzeigen** auf Meldungen zum geschützten Start. Bei fehlender Komponente beachte den Hinweis zu **projectM installieren**.

Über **Preset-Manager** verwaltest du die visuellen Vorlagen. Prüfe die Quelle, bevor du einen eigenen Ordner oder ein lokales ZIP-Paket importierst oder ein ZIP-Paket herunterlädst. **MilkDrop.org öffnen** ruft eine externe Webseite auf. Über **projectM-Preset-Ordner öffnen** gelangst du zur Sammlung unter `Dokumente/NetMon/projectM Visualizer`. Beachte nach dem Import die Zahl übernommener Dateien und starte projectM neu.

### projectM im Vollbild

**Tools → Radio → Visualisierung → projectM starten → Rechtsklick ins Bild** öffnet das Menü der Visualisierung. Mit Doppelklick oder **Vollbild** wechselst du die Ansicht. Esc verlässt das Vollbild. Unter **Darstellung** änderst du das Bildformat. **Auflösung**, **CPU-Leistung** und **Rendern** beeinflussen die Darstellung und die Last. Welche Optionen zur Verfügung stehen, hängt vom System ab. Bei ruckelnder Darstellung probiere zuerst eine kleinere Auflösung.

**Klang für Visualisierung…** ändert die Reaktion des Bildes auf die Musik. Die Lautstärke bleibt gleich. **Zurücksetzen** verwirft die Anpassung. Unter **Presets** wählst du ein einzelnes Motiv oder **Automatischer Preset-Wechsel**. Mit **Visualisierung schließen** beendest du das Bildfenster. Weitere Vorlagen findest du im [Preset-Manager](#visualisierung-mit-projectm).

### Fun und Spiele

**Tools → Fun → Fun Aktionen → Spieleordner öffnen** zeigt das Verzeichnis für Spiele. **Liste aktualisieren** sucht dort nach verfügbaren Python-Spielen. Wähle einen Eintrag und nutze **Spiel starten**. Starte nur Programme, deren Herkunft du kennst. **Spiel stoppen** beendet das laufende Spiel. Beachte bei einer leeren Liste den angezeigten Ordner und die Hinweise im Log.

Für vorübergehende System- und Firewall-Einstellungen beim Spielen siehe [Spielmodus](#spielmodus-und-ausnahmen).

### Linux Reader starten

**Tools → Linux → Linux Reader starten** öffnet den eigenständigen Linux Reader mit Befehlsdokumentation und Lernmaterial. Fehlt die Anwendung, benötigst du das separate Reader-Modul. Unter **Setup → Allgemein → Standalone-Apps im Startmenü** kannst du **Linux Reader im Startmenü anzeigen** aktivieren.

Im Reader findest du unter **Einstellungen → Chad-Anweisungen** die bearbeitbaren Anweisungen. Speichere bei Bedarf zuerst eine eigene Sicherung von `CHAD.md`. Die [NetMon-Hilfe](#netmon-hilfe-im-chat) im NetMon-Chat verwendet die vorliegende Benutzeranleitung.

### Cleanup Assistant und Übersicht

**Tools → Cleanup Assistant → Uebersicht → System analysieren** ermittelt mögliche Speicherfresser. Lies die geprüften Bereiche, den gefundenen Platz und die Warnungen. Die angezeigte Größe ist eine Schätzung des untersuchten Bestands. Ein Teil der Daten wird noch benötigt oder lässt sich nur prüfen.

Öffne **Module** und prüfe einen Bereich einzeln. Lies die **Sicherheitsregeln** und beachte die Risikostufen **Sicher**, **Vorsicht** und **Nur prüfen**. Auch bei einer niedrigen Stufe lohnt ein Blick in die Kandidatenliste. **Letzter Cleanup-Lauf** und das [Protokoll](#cleanup-module-und-protokoll) helfen beim Vergleich. Für zurückgebliebene Paketkonfigurationen gibt es je nach System [Paketreste](#paketreste-entfernen).

### Cleanup Module und Protokoll

**Tools → Cleanup Assistant → Module** bietet Benutzer-Cache, Thumbnail-Cache, APT-Cache, temporäre Dateien, Log-Dateien und Papierkorb an.

1. Klicke beim gewünschten Modul **Analysieren**, dann **Details**. Prüfe Größen, nicht lesbare Einträge und die größten Funde. **Öffnen** zeigt die verfügbaren Pfade.
2. Wähle **Bereinigen**, soweit angeboten. Prüfe die Kandidaten einzeln und lies die Zusammenfassung. Bei Logs kann eine getrennte Journal-Pflege angeboten werden. Für APT können Systemrechte nötig sein.
3. Lies die genaue Aktion vor **Vorbereitung bestätigen** oder **Bereinigung bestätigen**. Abbrechen ist sinnvoll, wenn noch wichtige Dateien oder Diagnoseprotokolle enthalten sind.

Unter **Tools → Cleanup Assistant → Protokoll** findest du bis zu acht Einträge im Cleanup-Verlauf. Prüfe den tatsächlichen Abschluss und wiederhole bei Bedarf die Analyse.

### Paketreste entfernen

**Tools → Cleanup Assistant → Paketreste** erscheint auf Systemen mit dpkg-Statusdatei und apt-get. **Erneut prüfen** sucht nach verbliebenen Konfigurationen entfernter Pakete. Markiere eine Zeile und lies die Einschätzung und Details. Setze bei den gewünschten Paketen ein Häkchen, damit **Mit Chad analysieren** die Auswahl zur Erklärung vorbereiten kann.

Prüfe **Empfohlene auswählen** anschließend Eintrag für Eintrag. **Vorschau der Bereinigung** lässt APT die Auswahl prüfen. **Paketreste endgültig entfernen** löscht die ausgewählten Systemkonfigurationen dauerhaft und kann Aufräumskripte ausführen. Brich ab, wenn du diese Einstellungen noch für eine Neuinstallation brauchst. Prüfe anschließend Ergebnis und Protokoll.

## Security

**Security → Firewall** zeigt dir den Netzwerkschutz. Für andere Prüfungen wähle den Untertab passend zur Aufgabe. Eine Baseline ist ein Vergleichsstand. Vor dem Erneuern solltest du die Unterschiede zum bisherigen Stand prüfen.

- [Devices](#devices-und-eingabegeräte) überwacht Geräte. [Firewall](#firewall-und-ufw) zeigt Regeln, Dienste und Guard-Ereignisse. [Path](#path-und-path-guard) prüft Suchpfade. [Prozesse](#prozesse-und-process-guard) bewertet laufende Programme.
- [ClamAV](#clamav-und-schnellscan) prüft Dateien. [Lynis](#lynis-und-security-baseline) vergleicht den Rechner mit einem Sollprofil und bietet ein Audit an. [Rootkithunter](#rootkithunter-prüfen) untersucht Warnungen und Dateieigenschaften.
- [Repos](#repos-und-paketquellen) überwacht Paketquellen. [Roots](#roots-und-systemintegrität) vergleicht den Rechner mit deinem eigenen Ausgangsstand. [Startup](#startup-guard-und-autostart) prüft Startvorgänge. [Capture](#capture-und-wireshark) zeichnet Verkehr auf.

### Devices und Eingabegeräte

**Security → Devices → Verbundene Geräte anzeigen** erfasst im **Gerätewächter** die angeschlossenen Geräte. Filtere nach **Alle**, **Neu**, **Bekannt**, **Tastatur/Maus** oder **Verdächtig**. Schalte mit **Detailschalter** zwischen den Ansichten um und vergleiche die Geräteangaben mit der tatsächlich angeschlossenen Hardware.

**Input-Zugriffe prüfen** füllt die Tabelle **Aktuelle Input-Zugriffe**. Prüfe den zugehörigen Prozess und den Zeitpunkt. Markiere für eine Erklärung die relevante Zeile und nutze, sofern angeboten, das Kontextmenü für Chad.

**Baseline neu erstellen** erneuert den Vergleichsstand für Dateien, Geräte und Eingabezugriffe. Prüfe unbekannte Einträge vorher, damit du sie nicht unbesehen in den Vergleichsstand übernimmst. **Ansichten leeren** räumt die Anzeige auf. Für laufende Prüfungen siehe [Guard-Ereignisse](#guard-ereignisse-und-monitoring).

Eindeutig wiedererkannte Geräte aus der gespeicherten Baseline erscheinen als **Bekannt**. Beim erneuten Anschließen protokolliert NetMon sie mit **INFO**. Neue Eingabegeräte bleiben bis zur bestätigten Übernahme als **Neu** sichtbar. Für ältere Baselines, die nur Gerätepfade enthalten, speichere die Baseline nach Sichtprüfung einmal neu.

### Firewall und UFW

**Security → Firewall → Übersicht → Firewall-Status** zeigt UFW-Status, Vorgaben, aktive Firewall-Regeln und offene Ports. Wähle eine Regel und lies **Regel-Details**. Vergleiche Richtung, Protokoll und betroffenen Dienst. **Tabelle aktualisieren** erneuert die Ansicht.

- **Firewall EIN** und **Firewall AUS** ändern den Schutz des Rechners. Dieselben Schalter befinden sich links unter **Firewall**. Prüfe vor dem Umschalten, ob du eine Fernverbindung benötigst.
- **Regel hinzufügen** und **Regel entfernen** ändern die Regeln. Prüfe vor dem Bestätigen, ob die ausgewählte Regel für VPN, SSH oder einen benötigten Dienst gilt. Kontrolliere danach den Status erneut.
- Über das Logging-Menü wählst du **Logging AUS**, **Logging LOW** oder **Logging HIGH**. Ein höherer Umfang erzeugt mehr Protokolldaten. **UFW Log öffnen** zeigt das Protokoll. **UFW Log leeren** entfernt Protokolldaten. Für die reine Ansicht gibt es **Ausgabe leeren**.

**Firewall-Bewertung → An Chad senden** bereitet die aktuellen Angaben für Chad vor. Bei widersprüchlichen Ports siehe [Port-Abgleich](#port-abgleich-und-ssh-regeln).

### Port-Abgleich und SSH-Regeln

**Security → Firewall → Übersicht → Port-Abgleich** vergleicht Hinweise auf offene Ports mit tatsächlich erkennbaren Diensten. Unter **Letzter Scan** siehst du das letzte Ergebnis. Vergleiche den Zeitpunkt mit der aktuellen Liste **Offene Ports / Dienste**. Eine offene lokale Schnittstelle kann durch eine Firewall oder die Bindung an eine lokale Adresse von außen unerreichbar sein.

Links unter **SSH-Regeln** findest du dieselbe Prüfung als **Port Reality Check starten** und **Letzten Scan anzeigen**. **SSH Regel setzen (UFW)** erlaubt eingehenden SSH-Verkehr auf TCP-Port 22. **SSH Regel entfernen (UFW)** kann den Fernzugriff unterbrechen. Prüfe vor Änderungen die tatsächlich benötigte Verbindung und halte einen lokalen Zugang bereit.

### Guard-Ereignisse und Monitoring

**Security → Firewall → Guard-Ereignisse** zeigt die erfassten Ereignisse. Wähle eine Zeile und lies die Details zu Zeitpunkt, Quelle, Ziel, Protokoll und Aktion. Ein protokollierter Block dokumentiert einen abgewehrten Verbindungsversuch. Prüfe Häufigkeit und Zusammenhang, bevor du Regeln änderst. **Portscan-Hinweise** in der Übersicht helfen bei der Einordnung.

Über **Links → Standard / Core → Security → Monitoring Start** beginnst du die Überwachung. **Monitoring Stop** beendet sie. **UFW Logging HIGH** erhöht den Umfang der UFW-Protokollierung. **Firewall öffnen** führt zur Firewall-Ansicht. Prüfe bei fehlenden Ereignissen Monitoringstatus, Logging und Leserechte.

Das Kontextmenü der Security-Statusanzeige bietet unter anderem UFW-Log-Import, Portscan-Erkennung und Prüfungen auf Änderungen an Dateien, Geräten und Eingabezugriffen. Für den automatischen Start siehe [Setup](#startoptionen-und-sprache).

### Path und PATH Guard

**Security → Path → PATH-Guard → PATH prüfen** untersucht die Suchpfade, über die Programme gefunden werden. Wähle unter **Befunde bearbeiten** eine Zeile und öffne **Befund prüfen / Anleitung**. Prüfe Herkunft, Position in der Suchreihenfolge, Eigentümer und Schreibrechte des Ordners.

- **Gruppenschreibrecht entfernen …** ist nur für geeignete eigene Ordner verfügbar. Der Eingriff betrifft diesen Ordner. Prüfe zuerst, welche Gruppe dort schreiben muss.
- **Als geprüft bestätigen …** akzeptiert den geprüften Hinweis im aktuellen Zustand. Das ursprüngliche Risiko bleibt im Bericht. Geänderte Rechte oder eine geänderte Reihenfolge können den Hinweis erneut auslösen.
- **Bestätigung zurücknehmen** hebt die Ausnahme auf. Wiederhole die Prüfung nach jeder Änderung.

Bei falschen Verzeichnissen prüfe die Shell- oder IDE-Konfiguration. **Mit Chad analysieren** bereitet die Auswertung vor, **Als Prompt kopieren** kopiert sie zur manuellen Verwendung.

### Prozesse und Process Guard

**Security → Prozesse → Prozesswächter → Prozesse prüfen** bewertet die laufenden Prozesse. Mit **Monitoring starten** beobachtest du weitere Änderungen. **Monitoring stoppen** beendet diese Überwachung. Die automatische Prüfung beim Programmstart findest du unter **Setup → Allgemein → Security**.

Wechsle zwischen **Alle**, **Hoch + Mittel** und **Nur hoch**. Markiere einen Eintrag und vergleiche PID, Namen, Benutzer und Pfad mit den **Details**. Prüfe besonders die Herkunft gleichnamiger Programme. **Mit Chad analysieren** bereitet die Auswertung vor, **Auswahl mit Chad analysieren** den ausgewählten Eintrag.

**Als bekannt markieren** übernimmt einen geprüften Eintrag in die Vertrauensliste. Mit **Als bekannt entfernen** nimmst du diese Einstufung zurück. Prüfe über **Vertrauensliste anzeigen** die bisherigen Ausnahmen, bevor du die gesamte Liste zurücksetzt. Für CPU und Speicher einzelner Prozesse siehe [htop](#htop-und-prozessdetails).

### ClamAV und Schnellscan

**Security → ClamAV → ClamAV Update** aktualisiert die Virensignaturen. Prüfe Status und Ergebnis. Ohne Root-Rechte liegt die eigene Datenbank unter `XDG_DATA_HOME/netmon/clamav-db` oder `~/.local/share/netmon/clamav-db`. NetMon erwartet dort ein privates Verzeichnis mit vorhandenen `.cvd`- oder `.cld`-Dateien.

**Schnellscan-Pfade** zeigt die vorhandenen Standardordner Downloads, Desktop, Dokumente und Documents. Wähle passende Ordner, füge eigene hinzu oder entferne sie aus der Auswahl. **Standard** aktiviert die vorhandenen Standardpfade wieder und entfernt eigene Einträge aus der Auswahl. Die Auswahl wird gespeichert.

**ClamAV Schnellscan** prüft diese Pfade mit einem Zeitlimit von 15 Minuten. Cache, Papierkorb, Steam-Ordner und Snap-Daten im Benutzerverzeichnis werden beim Schnellscan ausgenommen. Für einen bestimmten Ordner nutze **ClamAV Ordner scannen**, für die breite Prüfung **Systemscan**. Bei großen Beständen siehe [Fortschritt](#clamav-fortschritt-und-abbruch). Einzelne Downloads prüfst du unter [D-Scan](#download-scan-und-zielordner).

### ClamAV-Fortschritt und Abbruch

**Security → ClamAV → Status** zeigt die Laufzeit ab dem eigentlichen Scanstart. Bleibt die Dateizahl zunächst bei 0, lies nach Abschluss die Zusammenfassung unter **Ergebnis / Fundliste / Historie**. `clamscan --infected` liefert während der Prüfung keine verlässliche laufende Dateizahl. Große Archive, viele kleine Dateien und langsame Datenträger können Zeit kosten.

Im Terminal zeigt `ps -o pid,etime,%cpu,cmd -C clamscan` Prozessnummer, Laufzeit und CPU-Last. Mit `ps -efww | grep '[c]lamscan'` siehst du auch die vollständigen Scanpfade. Prüfe sie vor einer Weitergabe auf private Angaben.

**Scan abbrechen** beendet die laufende Prüfung kontrolliert. Ein abgebrochener oder wegen Zeitüberschreitung beendeter Scan lässt Dateien ungeprüft. Verkleinere für einen neuen Versuch die Auswahl unter **Schnellscan-Pfade** oder prüfe einen einzelnen Ordner.

### Funde und Quarantäne

**Security → ClamAV → Funde & Quarantäne → Funde anzeigen** listet gemeldete Dateien. Lies Pfad, Fundname und Zeitpunkt. **Funde exportieren** erstellt einen Bericht. Ein Fund wird zunächst erfasst. Zum Verschieben ist eine eigene Entscheidung nötig.

Wähle die betroffenen Einträge und prüfe vor **In Quarantäne verschieben** oder **Auswahl quarantänisieren**, welche Dateien betroffen sind. Vergewissere dich anschließend unter **Quarantäne anzeigen**, dass die Aktion erfolgreich war.

Bei einem geklärten Fehlalarm prüfe Ziel und Herkunft. **Aus Quarantäne wiederherstellen** oder **Auswahl wiederherstellen** holt die betreffenden Dateien zurück. Öffne ungeklärte Dateien nicht. Die [Vor-Quarantäne](#vor-quarantäne-für-downloads) dient als temporärer Eingang für ungeprüfte Downloads.

### Lynis und Security Baseline

**Security → Lynis → Baseline → Profil → Baseline pruefen** vergleicht die Einstellungen mit den Vorgaben des ausgewählten Profils. Prüfe Stand und Status. **Root-Check** hilft zu klären, welche Leserechte für die Prüfung verfügbar sind.

Filtere die **Baseline Checks** mit **Alle anzeigen**, **Nur Abweichungen**, **Nur manuelle Pruefungen** oder **Nur Kernel**. Öffne einen Eintrag und vergleiche Sollwert, Ist-Wert, Begründung, mögliche Nebenwirkungen und Ausnahmen. **Technische Details** zeigt die zugrunde liegende Prüfung. Ein fehlender Lesewert lässt die Frage offen.

Je nach Befund kannst du zur Repository-Prüfung springen, GRUB mit Systemrechten prüfen oder einen Installationshinweis für Fail2ban erhalten. Prüfe jede Systemaktion gesondert. Nutze anschließend **Erneut prüfen** und **Zurück zu den Einträgen**. Gezielte Änderungen stehen unter [Haertung](#härtung-und-rollback).

### Härtung und Rollback

**Security → Lynis → Haertung** zeigt unter **Baseline-Haertung** das verwendete Profil. Unter **Hardening-Aktionen** findest du die verfügbaren Änderungen. Prüfe zuerst die [Baseline](#lynis-und-security-baseline), die benötigten Dienste und deinen Wiederherstellungsweg. **Timeshift starten** öffnet die Snapshot-Anwendung. Kontrolliere dort, ob ein aktueller Snapshot vorliegt.

Wähle **Profil-Haertung anwenden**, **Kernel-Haertung anwenden** oder **Firewall-Haertung anwenden** passend zum geprüften Umfang. Lies die Vorschau und die Rollback-Hinweise vor der Freigabe. Die automatisierten Änderungen sind auf unterstützte Sysctl-Einstellungen und UFW-Profilregeln begrenzt. Dienst-, Port- und VPN-Freigaben erfordern gesonderte Prüfung.

Bei abweichendem `log_martians` beachte einen möglichen Konflikt mit `/etc/ufw/sysctl.conf`. Prüfe den angebotenen dauerhaften Sollwert vor der Übernahme. Kontrolliere anschließend Baseline, Firewall und benötigte Verbindungen erneut.

### Baseline-Transferpaket

**Security → Lynis → Haertung → Transferpaket exportieren** speichert die vorgesehenen Profilangaben für den Vergleich auf einem anderen System. **Transferpaket importieren** lädt ein vorhandenes Paket.

Kontrolliere über **Transferpaket anzeigen** die Quelle und das Profil. Mit **Transferpaket vergleichen** stellst du lokale und importierte Sysctl- und UFW-Vorgaben gegenüber. Prüfe, ob sie zur Plattform und den benötigten Diensten passen. **Transferpaket entladen** entfernt das geladene Paket aus der Ansicht. Für die Anwendung von Änderungen gibt es eigene [Härtungsaktionen](#härtung-und-rollback). Die Sicherung persönlicher NetMon-Dateien findest du unter [Backup](#netmon-sichern).

### Spielmodus und Ausnahmen

**Security → Lynis → Haertung → Spielprofil** bietet Profile für Einzelspieler, Online-Spiele, Steam, Heroic, Lutris und lokale oder entfernte Spielsitzungen an. Wähle das passende Profil und lies die vorgesehenen Änderungen vor **Spielmodus aktivieren**.

Prüfe vorgeschlagene UFW-Ausnahmen einzeln. Für eine Sitzung ohne eingehende Freigaben wähle, falls angeboten, **Ohne Ausnahmen**. Ein zusätzlicher Host-Port kann einen Dienst für andere Rechner erreichbar machen. Übernimm nur benötigte Ausnahmen und kontrolliere anschließend den Status.

Nach dem Spielen klicke **Spielmodus deaktivieren**. Prüfe die Rückmeldung zur Wiederherstellung sowie Firewall und DNS. Die Spieleliste selbst findest du unter [Tools → Fun](#fun-und-spiele).

### Lynis-Audit

**Security → Lynis → Lynis → Lynis Aktionen → Schnellaudit** prüft mit normalen Benutzerrechten. **Vollständiger Sicherheitsscan (sudo)** benötigt Systemrechte und kann mehr Bereiche lesen. Beachte den Abschlussstatus, bevor du Ergebnisse vergleichst.

Wechsle zwischen **Nur Probleme & Empfehlungen** und **Vollständige Ausgabe**. Lies Zusammenfassung und Härtungsindex im Zusammenhang mit den geprüften Bereichen. **Probleme mit Chad analysieren** bereitet die Probleme und Empfehlungen auf. Um eine englische Meldung zu übersetzen, markiere sie und wähle per Rechtsklick **Auswahl ins Deutsche übersetzen**. Prüfe anschließend den vorbereiteten Auftrag unter **Chad**. Sichere benötigte Angaben vor **Lynis-Ausgabe leeren**. Bei fehlendem Werkzeug prüfe **Log → NetMon → Preflight neu prüfen**.

### Rootkithunter prüfen

**Security → Rootkithunter → rkhunter Aktionen → rkhunter Update** aktualisiert die Prüfdaten. Bei einem Fehler lies die Meldung. **rkhunter-Update reparieren** ist für die angebotene Korrektur der Update-Konfiguration gedacht. Kontrolliere die vorgeschlagenen Änderungen und wiederhole danach das Update.

Mit **rkhunter Scan starten** beginnst du die Prüfung. **Scan anzeigen** und **Log anzeigen** helfen beim Nachlesen. Vergleiche die Kurzbewertung mit den tatsächlichen Warnzeilen und der Paketprüfung `dpkg -V`. Achte auf erwartete Systemänderungen, prüfenswerte Hinweise und kritische Meldungen. Bei Entwicklungswerkzeugen wie Docker, VS Code oder Codex zählt der konkrete Befund.

**Ausgabe leeren** entfernt die Darstellung. Prüfe verbleibende Abweichungen, bevor du eine [Referenz übernimmst](#rkhunter-referenz-übernehmen).

### rkhunter-Referenz übernehmen

**Security → Rootkithunter → Vertrauenswürdige Referenz übernehmen** aktualisiert den Vergleichsstand der Dateieigenschaften. Die Freigabe setzt einen abgeschlossenen Scan mit niedrigem Risiko, erfolgreicher Paketprüfung und ohne offene prüfenswerte oder kritische Befunde voraus.

Bleibt der Button grau, prüfe Abschlussstatus, Warnungen und die Ergebnisse von `dpkg -V`. Kläre unerwartete Änderungen zuerst. Wer einen ungeklärten Zustand übernimmt, kann spätere Vergleiche entwerten.

NetMon führt `sudo rkhunter --propupd` erst nach ausdrücklicher Bestätigung aus. Nach erfolgreicher Übernahme brauchst du für eine weitere Freigabe wieder einen vollständigen Scan. **Referenz widerrufen** dient zum Wiederherstellen der gesicherten Referenz, sofern sie verfügbar ist. Kontrolliere danach erneut das Scanergebnis.

### Repos und Paketquellen

**Security → Repos → Repository-Scan** erfasst APT- und Flatpak-Quellen. Sieh im **Statusbereich** nach, ob der Lauf abgeschlossen ist, und vergleiche die Quellen im **Informationsbereich** mit den Befunden unter **Geplante Analysebereiche**. Filtere Quellen etwa nach APT, Flatpak, Aktiv, Drittquellen, Vertraut oder Prüfbedarf. Den Befundfilter kannst du getrennt auf relevante Hinweise, Baseline, Schlüssel oder Prüfbedarf begrenzen.

Markiere eine Quelle und vergleiche Host, URI, Dateipfad und **Details**. Rechtsklick bietet je nach Liste Kopieren, die Primäraktion für einen Befund oder eine Übergabe der Auswahl an Chad. Prüfe vor der Ausführung einer vorgeschlagenen Aktion die betroffene Quelle. **Ergebnis kopieren** und **Ergebnis exportieren** sichern die Auswertung, der Export als JSON oder Text. **Anzeige leeren** räumt die Ansicht auf.

Über **Rechtsklick auf eine APT-Quelle → APT-Quelle löschen …** entfernst du den ausgewählten Eintrag aus einer lokal verwalteten Quelldatei. NetMon prüft den neuen Stand vor der Bestätigung, sichert das Original und scannt danach erneut. Andere Einträge in derselben Datei bleiben erhalten. Fasst ein `.sources`-Abschnitt mehrere Quellen zusammen, kannst du ihn hier nicht einzeln aufteilen.

Für die lokale Prüfung einer konkreten APT-Datei siehe [Systemdateien](#systemdateien-lesen-und-prüfen). Für gewollte Änderungen siehe [Repository-Baseline](#repository-baseline-und-vertrauen).

### Repository-Baseline und Vertrauen

**Security → Repos → Repository-Scan → Baseline jetzt aktualisieren** übernimmt den geprüften Stand der Paketquellen als Vergleichsbasis. Verwende diese Reihenfolge nach einer beabsichtigten Änderung. Lies vorher die neu hinzugekommenen, geänderten und entfernten Einträge. **Baseline zurücksetzen** verwirft den bisherigen Vergleichsstand.

**Host vertrauen** übernimmt den ausgewählten Host in die Vertrauensliste. Prüfe vorher die genaue Schreibweise, Herkunft und Zuständigkeit für den Host. Diese Entscheidung ersetzt keine Prüfung einzelner Pakete oder Schlüssel. Mit **Vertrauen entfernen** nimmst du die Ausnahme zurück. **Vertrauensliste anzeigen** zeigt die Ausnahmen. **Vertrauensliste zurücksetzen** betrifft die ganze Liste.

### Roots und Systemintegrität

**Security → Roots → Überwachte Bereiche** bestimmt, welche Teile des eigenen Systems verglichen werden. Die Gruppen **Systemkern und Konfiguration** sowie **Dienste und Laufzeitumgebung** umfassen je nach Auswahl Benutzer und Rechte, SSH, DNS und Hosts, Paketquellen, Firewall, kritische Dateien, Autostart, Shell-Profile, Netzwerkkonfiguration und Dienste.

1. Wähle die Bereiche und klicke unter **Baseline Verwaltung** auf **Aktuellen Zustand einlesen**. Prüfe den **System-Integritätsstatus**. Beachte Hinweise auf fehlende Rechte. **Mit Root lesen / prüfen** fordert Rechte für die jeweilige Prüfung an.
2. Erstelle auf einem geprüften Ausgangsstand mit **Baseline erstellen** deine Referenz.
3. Verwende später **Baseline prüfen** mit vergleichbarem Umfang. **Letzten Vergleich anzeigen** lädt das bisherige Ergebnis. Prüfe Zeitpunkt, Umfang, Risiko und die betroffenen Dateien.
4. Übernimm mit **Baseline aktualisieren** erst einen geklärten Stand. Die ältere Vergleichsbasis geht dabei verloren.

**Demo-Fälle laden** zeigt Beispiele. Prüfe, ob der Demo-Modus aktiv ist, bevor du Rückschlüsse auf dein System ziehst. **Ansicht leeren** leert die Darstellung.

### Roots-Änderungen erklären

**Security → Roots → Baseline Änderungen** zeigt Unterschiede zur eigenen Referenz. Wähle eine Änderung und lies **Details / Kontext**. Über das Kontextmenü kannst du den Pfad kopieren oder den übergeordneten Ordner öffnen.

Unter **Chad Analyse** wählst du bei Bedarf kritische Änderungen, verständliche Erklärungen, Handlungsempfehlungen, technische Details oder Reparaturvorschläge. **Chad Analyse starten** bereitet die Auswertung vor. **Änderung erklären** bezieht sich auf den gewählten Unterschied. Prüfe unter **Verlauf / History** die Angaben zum letzten Vergleich.

Unter **Vertrauenswürdige Änderungen** kannst du bekannte Änderungen, Paketupdates, eigene Ausnahmen und wiederkehrende Meldungen berücksichtigen. Verwende **Zur Whitelist hinzufügen** nur für nachvollzogene Änderungen. Mit **Whitelist anzeigen** und **Aus Whitelist entfernen** kontrollierst und korrigierst du die Ausnahmen. Prüfe anschließend erneut.

### Startup Guard und Autostart

**Security → Startup → Basis → Startup prüfen** untersucht Start- und Autostart-Einträge. Lege mit **Baseline erstellen** einen geprüften Ausgangsstand an. Vergleiche bei späteren Prüfungen Status, Quelle, Namen und Pfad. Markiere einen Eintrag, um die Details zu sehen.

Unter **Analyse** kannst du **Eintrag mit Chad analysieren** oder **Alle Änderungen mit Chad analysieren** wählen. Über **Vertrauen** markierst du geprüfte Einträge als bekannt, widerrufst die Einstufung mit **Aus Vertrauensliste entfernen** oder zeigst die Liste an. **Vertrauensliste zurücksetzen** verwirft die bisherigen Ausnahmen. **Ergebnis leeren** entfernt die Anzeige.

Die Prüfung bei jedem NetMon-Start aktivierst du unter **Setup → Allgemein → Security → Startup Guard beim Programmstart prüfen**. Den automatischen Start von NetMon selbst stellst du unter [Start & System](#startoptionen-und-sprache) ein.

### Capture und Wireshark

**Security → Capture → Konfiguration → Interfaces aktualisieren** zeigt die verfügbaren Schnittstellen. Wähle das benötigte Interface, begrenze bei Bedarf den Capture-Filter und bestimme über **Datei wählen** einen privaten Speicherort. Zeichne nur Verkehr auf, den du erfassen darfst. Ein Mitschnitt kann vertrauliche Daten enthalten.

**Capture starten** beginnt die Aufzeichnung. Kontrolliere den **Capture-Status** und beende sie mit **Capture stoppen**. **Datei-Info** zeigt Größe und Metadaten. **Capture-Datei öffnen** öffnet die Datei oder ihren Ablageort. **In Wireshark öffnen** übergibt den Mitschnitt zur Analyse.

Bei gesperrtem Start kontrolliere **Setup → Allgemein → Security → Wireshark-Start in NetMon sperren**. Prüfe fehlende Programme über **Log → NetMon → Preflight neu prüfen**. Nutze **Capture-Rechte reparieren** nur bei einem gemeldeten Rechteproblem und prüfe die angezeigten Änderungen vor der Freigabe.

## D-Scan

### Vor-Quarantäne für Downloads

**D-Scan → Vor-Quarantäneordner → Temp-Ordner aktivieren** richtet unter **Download Scan / Temp-Download** einen temporären Eingang für ungeprüfte Downloads ein. Prüfe Pfad, Schutzstatus und Erfolgsmeldung. Achte auf die Hinweise zu `noexec` und darauf, ob der Pfad flüchtig oder dauerhaft ist. **Pfad ändern** wählt einen anderen Speicherort. **Temp-Ordner öffnen** zeigt den Inhalt. Über **Pfad kopieren** kannst du den Speicherort in deinem Browser als Downloadziel auswählen.

Speichere neue Dateien bewusst dort. Die Aktivierung allein verschiebt keine früheren Downloads. **Vor-Quarantäne bei NetMon-Start automatisch aktivieren** findest du auch unter **Setup → Allgemein → Security**.

Die Dateien können einen NetMon-Neustart überstehen und bei einem System- oder Mount-Neustart verloren gehen. Sichere benötigte, geprüfte Dateien vorher. **Temp-Ordner deaktivieren** beendet die Nutzung. **Temp-Ordner leeren** entfernt Inhalte. Kontrolliere das Ziel und alle Dateien vor der Bestätigung. Siehe [Scan und Übernahme](#download-scan-und-zielordner).

### Download Scan und Zielordner

**D-Scan → Zielordner → Zielordner auswählen** legt fest, wo erfolgreich geprüfte Dateien landen sollen. Prüfe über **Zielordner öffnen** den Speicherort.

1. Prüfe unter **Nach erfolgreichem Scan** die Option **Nach sauberem ClamAV-Scan automatisch nach Downloads verschieben**. Aktiviere bei Bedarf **Vor dem Verschieben nachfragen**, **Original im Temp-Ordner behalten** und **Scanbericht speichern**.
2. Nutze unter **Scan-Aktionen** entweder **Datei auswählen und prüfen** für eine Datei oder **Temp-Ordner mit ClamAV prüfen** für den gesamten Eingang.
3. Lies **Download Scan Status** und **Scan Ergebnis**. Prüfe nach erfolgreicher Übernahme den Zielordner. Bei einem Fund, Fehler oder Abbruch lass die Datei geschlossen und kläre die Meldung.

Ein unauffälliger Scan liefert keine Garantie für unbekannte Dateien. Prüfe auch die Herkunft. Mehr zu Signaturen und Funden steht unter [ClamAV](#clamav-und-schnellscan).

## Setup

**Setup → Allgemein** enthält die [Starteinstellungen](#startoptionen-und-sprache), Schutzoptionen und Systempflege. [Backup](#netmon-sichern) führt zu den Sicherungen. [Tour](#geführte-touren) erklärt die Oberfläche Schritt für Schritt. [Support](#supportpaket-und-fehlerbericht) stellt Informationen für die Fehlersuche zusammen. Die [Chad-Verbindung](#chatgpt-konto-und-api-key) richtest du im eigenen Haupttab **Chad Setup** ein.

### Startoptionen und Sprache

**Setup → Allgemein → Start & System** bündelt das Startverhalten. Aktiviere **NetMon beim Start automatisch starten** für die automatische Ausführung bei der Anmeldung. **Sicherheitsmonitoring** steuert die Überwachung beim Start. Mit **Klickton für Bedienelemente** schaltest du das Bediengeräusch um.

Wähle unter **Sprache** Deutsch oder English und unter **Design** das gewünschte Erscheinungsbild. **DNS nach VPN-Aus** bestimmt das gewünschte DNS-Profil nach der Trennung. Klicke anschließend **Einstellungen speichern**. Einige Schalter, etwa der Autostart, wirken bereits beim Umschalten.

Für einen Sprachwechsel ist ein Neustart sinnvoll. **NetMon neu starten** startet die Anwendung neu. **Zurücksetzen** setzt Einstellungen auf Standardwerte zurück. Sichere individuelle Einstellungen bei Bedarf vorher. Für die automatischen Einzelprüfungen siehe [Security und Logging](#security-und-logging-beim-start).

### Browser und Starter

**Setup → Browser** bündelt die Einstellungen für den NetMonRoots Browser. Dort kannst du ihn für Links aus NetMon aktivieren, den Menüeintrag anzeigen und den Browser-Downloadordner öffnen oder im Dateimanager als Lesezeichen anzeigen.

**Auf Firefox-Update prüfen** vergleicht die beim Browserstart gewählte Firefox-ESR-Version mit der aktuellen Mozilla-Version. Liegt eine neuere Version vor, zeigt NetMon an, ob seine lokale APT-Paketliste ein passendes Laufzeitpaket kennt. Die Prüfung installiert nichts.

NetMon hält bis zu vier eigene Firefox-ESR-Laufzeitkopien vor. Sind alle Plätze belegt, starte Linux vor dem nächsten Update oder der nächsten Reparatur neu. So bleiben Kopien verfügbar, die eine laufende Browsersitzung noch verwenden kann. Schließe den NetMonRoots Browser vor der Paketentfernung. Das Entfernen der Suite räumt ihre Firefox-Kopien auf. Browserprofile und das installierte Mozilla-Paket bleiben erhalten.

**Passwörter im Browser speichern erlauben** ist standardmäßig aus. Änderungen wirken beim nächsten Browserstart. Gespeicherte Einträge bleiben beim Ausschalten erhalten.

Der eigene Browser erzwingt HTTPS-Only und installiert uBlock Origin automatisch aus dem Mozilla-Add-on-Katalog. Über das Lesezeichen **NoScript (optional)** kannst du NoScript zusätzlich für diesen Browser installieren und Skripte pro Website freigeben. Neue Anfragen für Kamera, Mikrofon und Standort sind gesperrt.

Unter **Setup → Allgemein → Start & System** kannst du weiterhin den **Radio-Desktopstarter aktivieren**. Unter **Standalone-Apps im Startmenü** kannst du **Linux Reader im Startmenü anzeigen** und **Secure Browser im Startmenü anzeigen** einzeln umschalten. Diese Optionen setzen die entsprechende Anwendung voraus. Bei einem fehlenden Eintrag prüfe zuerst, ob der Start über [Tools → Linux](#linux-reader-starten) oder [Secure Browser](#secure-browser-starten) funktioniert. Aktualisiere bei Bedarf unter **System & Updates** das Menü.

### Tooltips und Spendenhinweis

**Setup → Allgemein → Status / Tooltips → Tooltips im Hauptfenster aktivieren** blendet beim Verweilen des Mauszeigers die Bedienhinweise ein. Lies dort auch die Zuordnung für Links- und Rechtsklick auf die Statusanzeigen.

Unter **Setup → Allgemein → NetMon unterstützen** findest du **Spendenhinweis beim Start anzeigen** und **NetMon Roots unterstützen**. Der Starthinweis lässt sich nach sieben Nutzungstagen abschalten. Beachte den eingeblendeten Hinweis zur verbleibenden Zeit. Für technische Fehler nutze [Support](#supportpaket-und-fehlerbericht).

### ISP-Stealthmodus

**Setup → Allgemein → ISP-Stealthmodus** kombiniert das gewählte VPN-Profil mit den eingestellten Schutzoptionen. Prüfe zuerst unter **System → VPN Slots**, ob das gewünschte Profil vorhanden ist. Die DNS-Vorgaben stammen aus dem ausgewählten VPN-Profil.

Kontrolliere **Stealthmodus aktiv**, **Autostart beim Programmstart**, **Killswitch aktivieren** und **Strenger Schutz**. Strenger Schutz verlangt bei kritischen Aktionen ein Bestätigungswort. Beachte bei **IPv6 deaktivieren** die Verfügbarkeit für dein Profil.

Starte mit **Stealthmodus AN** und prüfe VPN, [öffentliche IP](#internet-und-öffentliche-ip), DNS und Killswitch. Der Modus allein garantiert keine Anonymität. Mit **Stealthmodus AUS** beendest du ihn. Prüfe nach dem Wechsel den tatsächlichen Verbindungszustand. Für unerwartet blockierten Verkehr siehe [Killswitch](#killswitch-und-ipv6).

### Security und Logging beim Start

**Setup → Allgemein → Security** steuert die Prüfungen von Startup Guard, Process Guard und PATH Guard beim Programmstart. Hier kannst du auch die Vor-Quarantäne automatisch aktivieren und **Wireshark-Start in NetMon sperren**. Die separate Option **Sicherheitsmonitoring** steht unter **Start & System**.

**Setup → Allgemein → Logging → Auto Log clear** leert beim Start das NetMon-Laufzeitprotokoll. Deaktiviere die Option vor einer Fehlersuche über mehrere Starts. **Erweitertes Netzwerk-Debug-Logging aktivieren** erzeugt zusätzliche Diagnoseangaben. Reproduziere den Fehler, prüfe **Netzwerk-Debug-Log öffnen** und schalte die erweiterte Protokollierung anschließend wieder aus. **Log-Datei leeren** löscht den Inhalt dieser Debug-Datei.

**UFW Logging Standard** legt die gewünschte Stufe fest. Den aktuellen Firewall-Status kontrollierst du über [Security → Firewall](#firewall-und-ufw).

### Systempflege und Netzwerk-Reset

**Setup → Allgemein → System** bietet **NetMon neu starten**, **NetMon neu starten + Netzwerk zurücksetzen**, **Netzwerk-Stack zurücksetzen** und **Radio-Notstopp**. Ein Netzwerk-Reset kann Internet, VPN und Fernzugriff unterbrechen. Sichere laufende Arbeiten. Prüfe nach Abschluss IP, VPN und DNS. Beende Radioaufnahmen möglichst regulär, bevor du den Notstopp nutzt.

**Setup → Allgemein → System → System & Updates** öffnet die jeweilige Wartung im Terminal. **Paketlisten aktualisieren** erneuert die verfügbaren Versionsinformationen. **System aktualisieren** kann installierte Pakete verändern. Prüfe die Paketliste vor der Bestätigung. **Nicht benötigte Pakete entfernen** entfernt vorgeschlagene Pakete. **APT-Cache bereinigen** räumt lokale Paketarchive auf.

Bei einem fehlenden Starter nutze **Menü aktualisieren** oder **Menü + Icon-Cache aktualisieren**. Für ein neues NetMon-Paket siehe [Installation und Paketwechsel](#installation-und-paketwechsel).

### Timeshift und Datensicherung

**Setup → Backup → System-Snapshot → Timeshift prüfen** kontrolliert die Verfügbarkeit. Lies zuerst die Hinweise unter **Backup-Strategie**. Öffne mit **Timeshift starten** die Anwendung und richte dort Ziel und Snapshot ein. Prüfe vor größeren Systemänderungen den Abschluss und den gesicherten Umfang. Persönliche Dateien können abhängig von der Konfiguration ausgeschlossen sein.

**Setup → Backup → Datensicherung** öffnet mit **Datensicherung öffnen** oder **Wiederherstellung öffnen** das unterstützte Desktop-Werkzeug für deine Dateien. Prüfe dort Quellordner, Sicherungsziel und Zeitpunkt. Fehlt ein Werkzeug, beachte den Installationshinweis oder prüfe den [Setup-Assistenten](#preflight-und-komponenten).

Für die NetMon-Benutzerdaten gibt es unter **NetMon-Sicherung** einen gesonderten Weg zum [Sichern](#netmon-sichern) und [Zurückspielen](#sicherung-wiederherstellen).

### NetMon sichern

**Setup → Backup → NetMon-Sicherung → NetMon verwalten öffnen → Sicherung erstellen** sichert den NetMon-Benutzerordner. Du kannst **NetMon verwalten** auch über das Startmenü öffnen. Schließe vor der Sicherung NetMon, Radio und Secure Browser.

1. Wähle den gesamten Ordner `Dokumente/NetMon` oder gezielt einzelne Unterordner.
2. Lege ein Ziel außerhalb des zu sichernden Ordners fest. Prüfe freien Platz und schütze die Kopie vor fremdem Zugriff. Sie kann private Konfigurationen enthalten.
3. Warte, bis der Manager die Dateien kopiert und anhand der Prüfsummen kontrolliert hat. Bewahre den vollständigen Ordner `netmon_documents_backup_…` auf.

Ab **NetMon verwalten 1.0.0 Beta 3** übernimmt der Manager diese Aufgaben. Ohne geeigneten Manager findest du **NetMon-Sicherung exportieren** direkt unter **Setup → Backup**. Beachte dort Status und Backup-Protokoll. Für den Rückweg siehe [Sicherung wiederherstellen](#sicherung-wiederherstellen).

### Sicherung wiederherstellen

**Setup → Backup → NetMon verwalten öffnen → Sicherung prüfen und wiederherstellen …** spielt eine NetMon-Sicherung zurück. Alternativ öffne **NetMon verwalten** im Startmenü. Schließe NetMon, Radio und Secure Browser vor der Ausführung.

1. Wähle den konkreten Ordner `netmon_documents_backup_…` mit der Sicherung. Warte die Prüfung ab.
2. Lies im Terminal die Vorschau zu neuen, identischen und abweichenden Dateien. Bei unerwarteten Pfaden oder einer fehlgeschlagenen Prüfung brich ab.
3. Mit **1** behältst du bei Konflikten deine aktuellen Dateien. Mit **2** ersetzt du abweichende Dateien durch den Sicherungsstand. Die Originale werden vorher gesichert. Die **Eingabetaste** ohne Auswahl bricht ab.
4. Warte den Abschluss ab, lies den Bericht und starte NetMon wieder. Kontrolliere die wiederhergestellten Einstellungen.

Bei älterem oder fehlendem Manager verwende **Setup → Backup → NetMon-Sicherung prüfen / wiederherstellen** und folge der dortigen Vorschau. Für einen System-Snapshot siehe [Timeshift](#timeshift-und-datensicherung).

### Installation und Paketwechsel

**Startmenü → NetMon verwalten → Installieren oder aktualisieren** ist der Weg für ein neues NetMon-DEB-Paket. Die Verwaltung lässt sich mit installiertem `netmon-manager` auch ohne laufende NetMon-App öffnen. Schließe NetMon, Radio und Secure Browser. Prüfe Paket, Herkunft, Version und Vorschau. Der Assistent sichert vorhandene NetMon-Benutzerdaten vor dem Paketwechsel. Warte bis zum Abschluss und prüfe anschließend die Version unter **Über dieses Programm**.

Bei der Umstellung von den kombinierten Beta-1/2-Paketen gehören die App ab `1.1.22~beta3` und das Verwaltungspaket in denselben APT-Vorgang. Erzwinge keinen Paketwechsel bei Konflikten oder ungeklärten Firewall-Vorgängen.

War der Killswitch beim Update auf 1.1.27 eingeschaltet, schalte ihn danach einmal erneut ein. Den Grund erklärt der Abschnitt [Killswitch und IPv6](#killswitch-und-ipv6).

**Entfernen – Daten behalten** lässt Verwaltung und Benutzerdaten bestehen. Prüfe vor **Entfernen – Daten löschen** eine unabhängige [Sicherung](#netmon-sichern) und die angezeigte Auswahl. **Verwaltung entfernen …** entfernt nur den Manager. Eine optionale Bereinigung systemweiter VPN- oder Firewall-Einstellungen ist gesondert zu bestätigen.

### Geführte Touren

**Setup → Tour → Geführte Touren** öffnet die Auswahl. Klicke neben dem gewünschten Thema auf **Start**. Der **Schnellstart** zeigt alle Haupttabs. Die **Volle Tour** führt auch durch die Untertabs. Für eine einzelne Aufgabe kannst du direkt eine Tab-Tour starten.

- **Log** zeigt die [Analyse einer Markierung](#netmon-log-markieren-und-analysieren), die Protokolle und die Systemdateien. Beim Rundgang lädt NetMon keine Systemprotokolle oder Dateiinhalte automatisch.
- **Chad** zeigt die [NetMon-Hilfe](#netmon-hilfe-im-chat). **Chad Setup** erklärt die beiden Zugänge, das Modell und die Profile.
- **HDD** erklärt die [Laufwerksnamen rechts](#festplatte-öffnen-und-aushängen). **Setup** führt über Backup zu den Sicherungen und zeigt Tour und Support.
- **Path** erklärt den [PATH Guard](#path-und-path-guard). **Firewall** zeigt auch die Guard-Ereignisse. **Lynis** wechselt zwischen Baseline, Haertung und Audit. Im Cleanup Assistant erscheint der Schritt **Paketreste** nur, wenn der Tab verfügbar ist.

Mit **Weiter** und **Zurück** wechselst du die Schritte. NetMon öffnet den passenden Untertab und scrollt zur Markierung. Eine angebotene Aktion führst du separat über die beschriftete Schaltfläche oder die Taste **A** aus. Lies vorher, was sie bewirkt. **Beenden** oder **Esc** bricht die Tour ab. Mit **Abschließen** im letzten Schritt markierst du die gewählte Tour als erledigt.

Hier steuerst du auch, ob NetMon die Schnellstart-Tour beim Start anbietet und ob die volle Tour vorausgewählt wird. Im Startdialog kannst du **Später** wählen. Bereits abgeschlossene Touren lassen sich wiederholen. **Tour-Fortschritt zurücksetzen** setzt die Fortschrittsmarkierungen zurück.

### Supportpaket und Fehlerbericht

**Setup → Support → Support / Diagnose → Supportpaket erzeugen** erstellt lokal ein ZIP mit Diagnoseinformationen unter `Dokumente/NetMon/support`. Für eine Beschreibung des Fehlers nutze **Supportformular**. Gib den letzten Schritt, die Reproduzierbarkeit und die Fehlermeldung an. Ergänze bei Bedarf Name oder Kürzel und E-Mail. Klicke **Supportpaket mit Formular erzeugen**.

Mit **Supportpaket öffnen**, **Supportordner öffnen** oder **Pfad kopieren** findest du das Ergebnis. Kontrolliere die enthaltenen Protokolle und den Bericht vor der Weitergabe. Sie können Hostnamen, Benutzernamen, Dateipfade oder IP-Adressen enthalten. Hänge das geprüfte ZIP selbst an deine Nachricht an. Die lokale Erstellung verschickt es nicht.

Wenn das Programm gar nicht öffnet, siehe [Startprobleme und Diagnose](#startprobleme-und-diagnose).

## Dateien und Fehlerhilfe

### Speicherorte und Konfiguration

**Setup → Backup → NetMon-Ordner öffnen** zeigt den Benutzerordner. NetMon berücksichtigt den eingestellten XDG-Dokumentenordner. In dieser Anleitung steht `Dokumente/NetMon` auch für `Documents/NetMon` oder den entsprechend konfigurierten Pfad.

- `Config/config.json` enthält die Programmeinstellungen. `WireGuard` kann vertrauliche VPN-Daten enthalten.
- `Radio` enthält Radioeinstellungen, Favoriten und die Senderdatenbank. Prüfe den separat gewählten [Aufnahmeordner](#radioaufnahmen-pro-sender), falls du Mitschnitte sichern möchtest.
- `ThemeStudio`, `projectM Visualizer` und `Fun/code_the_classics` gehören zu den jeweiligen Werkzeugen.
- `diagnostics` enthält Diagnoseberichte, `support` die erzeugten Supportpakete.

Laufzeit- und Statusdateien liegen normalerweise unter `~/.local/state/netmon` oder `XDG_STATE_HOME/netmon`. Prüfe vor einer Sicherung, ob selbst gewählte externe Speicherorte zusätzlich gesichert werden müssen.

### Startprobleme und Diagnose

**Startmenü → NetMon** startet die Oberfläche. Für die erste Orientierung öffne **Setup → Tour**. Wenn eine weitere Instanz abgewiesen wird, prüfe zuerst das bereits geöffnete Fenster und laufende Prozesse. Bei fehlender Oberfläche prüfe die grafische Sitzung, die Display-Umgebung und die Tk-Unterstützung. Startprotokolle und Berichte wie `netmon-….json` findest du unter `Dokumente/NetMon/diagnostics`.

Für den Start aus dem Projektordner benötigst du Python ab 3.11, Tk und die Abhängigkeiten aus `requirements.txt`. Bei bereits eingerichteter Projektumgebung startet `.venv/bin/python -m netmon` die Anwendung. Mit `--theme` wählst du `dark`, `light`, `beige` oder `pop`.

Der Startparameter `--browser` öffnet den eigenen NetMonRoots Browser. **Ohne Fenster** erzeugt `.venv/bin/python -m netmon --headless` eine Momentaufnahme. `--headless-smoke` baut die Oberfläche einmal auf und beendet sie wieder. Dafür brauchst du eine grafische Umgebung. Beim GUI-Start können konfigurierte Startaktionen ausgeführt werden. Für Probleme nach dem Öffnen nutze [Preflight](#preflight-und-komponenten) und [Support](#supportpaket-und-fehlerbericht).

## Schlagwortregister

Wähle einen Begriff, um direkt zur Anleitung zu springen. Mit der Zurück-Funktion des Browsers kommst du zum Register zurück.

- **0–9** · [72FM Top 500](#radiokataloge-und-grenzen)
- **A** · [Abdocken](#terminal-und-analysemodus) · [Abhängigkeiten](#preflight-und-komponenten) · [Abmelden](#systemaktionen-und-schnellzugriff) · [Abo-Nutzung](#chatgpt-konto-und-api-key) · [Administrator](#ampel-und-systemrechte) · [Aktualisieren per deb](#installation-und-paketwechsel) · [Alle stoppen](#mehrfachaufnahme) · [Allowed IPs](#wireguard-manuell-einrichten) · [Als geprüft bestätigen](#path-und-path-guard) · [Ampelfarben](#ampel-und-systemrechte) · [An Chad übergeben](#vorschau-für-systemdaten) · [Analyse einlesen](#verlauf-und-anzeige) · [Analyse Filter](#analyseprofil-und-antwortstil) · [Analyse leeren](#verlauf-und-anzeige) · [Analyse mit Chad](#analyse-vorbereiten-und-online-auswerten) · [Analyse mit Chad im Log](#netmon-log-markieren-und-analysieren) · [Analyse sichern](#verlauf-und-anzeige) · [Analysemodus im Terminal](#terminal-und-analysemodus) · [Änderung erklären](#roots-änderungen-erklären) · [Änderungen prüfen](#systemdateien-bearbeiten) · [Anfängerprofil](#analyseprofil-und-antwortstil) · [Anleitung](#erste-schritte-und-dokumentation) · [Anmeldung](#chatgpt-konto-und-api-key) · [Anonymisierung](#vorschau-für-systemdaten) · [App-Protokoll](#netmon-log-markieren-und-analysieren) · [AppArmor](#systemdateien-lesen-und-prüfen) · [AppArmor-Profil bearbeiten](#systemdateien-bearbeiten) · [APT-Cache bereinigen](#systempflege-und-netzwerk-reset) · [APT-Quellen](#repos-und-paketquellen) · [ARP Tabelle](#arp-und-routing) · [Aufnahme starten](#radioaufnahmen-pro-sender) · [Aufnahme stoppen](#radioaufnahmen-pro-sender) · [Aufnahmen abspielen](#lokale-medien-und-playlist) · [Aufnahmezeit](#mehrfachaufnahme) · [Aufräumen](#cleanup-assistant-und-übersicht) · [Auslagerungsspeicher](#swap-verwalten) · [Ausschalten](#systemaktionen-und-schnellzugriff) · [Auswahl als Chad-Prompt kopieren](#textauswahl-und-kopieren) · [Auswahl an Chad Analyse senden](#netmon-log-markieren-und-analysieren) · [Auswahl ins Deutsche übersetzen](#lynis-audit) · [Auswahl quarantänisieren](#funde-und-quarantäne) · [auth.log](#system-logs-und-protokolle) · [Auto Log clear](#security-und-logging-beim-start) · [Automatisch mounten](#hdd-slots-einrichten) · [Automatischer Preset-Wechsel](#projectm-im-vollbild) · [Automatischer Tabwechsel](#analyse-vorbereiten-und-online-auswerten) · [Automount](#hdd-slots-einrichten) · [Autostart von NetMon](#startoptionen-und-sprache) · [Autostart-Einträge](#startup-guard-und-autostart)
- **B** · [Backup anlegen](#netmon-sichern) · [Backup erstellen](#netmon-sichern) · [Backup wiederherstellen](#sicherung-wiederherstellen) · [Backup zurückspielen](#sicherung-wiederherstellen) · [Bandbreite](#speedtest-und-server-id) · [Baseline erstellen](#roots-und-systemintegrität) · [Baseline jetzt aktualisieren](#repository-baseline-und-vertrauen) · [Baseline pruefen](#lynis-und-security-baseline) · [Baseline prüfen](#roots-und-systemintegrität) · [Baseline zurücksetzen](#repository-baseline-und-vertrauen) · [Bash](#terminal-und-analysemodus) · [Bass](#radio-hören-und-sender-finden) · [Bedienhilfe](#netmon-hilfe-im-chat) · [Befund prüfen](#path-und-path-guard) · [Benutzer-Cache](#cleanup-module-und-protokoll) · [Benutzerhandbuch](#erste-schritte-und-dokumentation) · [Bild anhängen](#chat-und-dateien) · [Bild auswählen](#bild-im-log) · [Bild hochladen](#chat-und-dateien) · [Bitrate](#radio-hören-und-sender-finden) · [Browserprofile](#secure-browser-starten)
- **C** · [Capture-Filter](#capture-und-wireshark) · [Capture-Rechte reparieren](#capture-und-wireshark) · [Chad](#chad) · [Chad aktivieren](#chad) · [Chad einrichten](#chad) · [Chad Profil](#analyseprofil-und-antwortstil) · [Chad Setup](#chatgpt-konto-und-api-key) · [Chad verbinden ohne API-Key](#chatgpt-konto-und-api-key) · [CHAD.md](#linux-reader-starten) · [Chat senden](#chat-und-dateien) · [ChatGPT öffnen](#analyse-vorbereiten-und-online-auswerten) · [ChatGPT-Abo](#chatgpt-konto-und-api-key) · [Chatverlauf](#verlauf-und-anzeige) · [Checkbox](#netmon-hilfe-im-chat) · [ClamAV hängt](#clamav-fortschritt-und-abbruch) · [ClamAV Ordner scannen](#clamav-und-schnellscan) · [ClamAV Update](#clamav-und-schnellscan) · [clamscan](#clamav-fortschritt-und-abbruch) · [Cleanup Assistant](#cleanup-assistant-und-übersicht) · [Cleanup-Verlauf](#cleanup-module-und-protokoll) · [Code kopieren](#textauswahl-und-kopieren) · [conf importieren](#vpn-und-wireguard) · [config.json](#speicherorte-und-konfiguration) · [Container](#festplatte-öffnen-und-aushängen) · [Cookies](#secure-browser-starten) · [CPU-Auslastung](#systemmonitor-und-temperatur) · [CPU-Verbrauch](#htop-und-prozessdetails) · [crypttab](#systemdateien-lesen-und-prüfen)
- **D** · [D-Scan](#vor-quarantäne-für-downloads) · [D-Scan einrichten](#vor-quarantäne-für-downloads) · [Datei auswählen und prüfen](#download-scan-und-zielordner) · [Datei einfügen](#chat-und-dateien) · [Datei wiederherstellen](#funde-und-quarantäne) · [Dateianhang](#chat-und-dateien) · [Dateimanager](#festplatte-öffnen-und-aushängen) · [Daten behalten](#installation-und-paketwechsel) · [Datenbanken](#senderdatenbanken-aktualisieren) · [Datendurchsatz](#iftop-und-datenverkehr) · [Datensicherung öffnen](#timeshift-und-datensicherung) · [Datenträger zuordnen](#hdd-slots-einrichten) · [Debug-Logging](#security-und-logging-beim-start) · [Deinstallation](#installation-und-paketwechsel) · [Demo-Fälle](#roots-und-systemintegrität) · [Design laden](#theme-studio-und-pop) · [Design speichern](#theme-studio-und-pop) · [Desktopstarter](#browser-und-starter) · [Deutsch](#startoptionen-und-sprache) · [Devices](#devices-und-eingabegeräte) · [Diagnosebericht](#supportpaket-und-fehlerbericht) · [DISPLAY](#startprobleme-und-diagnose) · [DNS anwenden](#dns-profile-und-manueller-dns) · [DNS bearbeiten](#systemdateien-bearbeiten) · [DNS Guard aktivieren](#dns-guard-und-resolver) · [DNS Repair Rollback](#dnssec-und-dns-reparatur) · [DNS reparieren](#dnssec-und-dns-reparatur) · [DNS verwalten](#dns-profile-und-manueller-dns) · [DNS-Health-Check](#dnssec-und-dns-reparatur) · [DNS-Konfiguration prüfen](#dnssec-und-dns-reparatur) · [DNS-Leak](#dnssec-und-dns-reparatur) · [DNS-Profil löschen](#dns-profile-und-manueller-dns) · [DNS-Server hinzufügen](#dns-profile-und-manueller-dns) · [DNSSEC-Modus](#dnssec-und-dns-reparatur) · [DOCX](#chat-und-dateien) · [Dokumentation öffnen](#erste-schritte-und-dokumentation) · [Dokumente](#speicherorte-und-konfiguration) · [DoT AN](#dot-und-dns-over-tls) · [DoT AUS](#dot-und-dns-over-tls) · [DoT Leak-Konflikt beheben](#dot-und-dns-over-tls) · [DoT testen](#dot-und-dns-over-tls) · [DoT-Status](#dot-und-dns-over-tls) · [Downloadordner ändern](#vor-quarantäne-für-downloads) · [Downloads verschieben](#download-scan-und-zielordner) · [dpkg](#paketreste-entfernen) · [dpkg -V](#rootkithunter-prüfen) · [Drittquellen](#repos-und-paketquellen) · [Dubletten](#radiokataloge-und-grenzen) · [Dunkelmodus](#theme-studio-und-pop)
- **E** · [Eigenen Browser aktivieren](#browser-und-starter) · [Eigener Browser](#browser-und-starter) · [Einführung](#geführte-touren) · [Einhängepunkte](#systemdateien-lesen-und-prüfen) · [Einstellungen](#startoptionen-und-sprache) · [Einstellungen speichern](#startoptionen-und-sprache) · [Eintrag mit Chad analysieren](#startup-guard-und-autostart) · [Empfohlene auswählen](#paketreste-entfernen) · [Endpoint](#wireguard-manuell-einrichten) · [English](#startoptionen-und-sprache) · [Equalizer](#radio-hören-und-sender-finden) · [Erklärvideo](#erste-schritte-und-dokumentation) · [Erreichbarkeit prüfen](#radio-hören-und-sender-finden) · [Erste Schritte](#erste-schritte-und-dokumentation) · [ESTABLISHED](#verbindungen-nach-prozess-filtern) · [Exit-Land](#internet-und-öffentliche-ip) · [Exklusivmodus](#senderdatenbanken-aktualisieren) · [Expertenprofil](#analyseprofil-und-antwortstil) · [Externer Link](#links-im-schnellzugriff)
- **F** · [Fail2ban](#lynis-und-security-baseline) · [Farben ändern](#theme-studio-und-pop) · [Favoriten](#radio-hören-und-sender-finden) · [Fehlalarm](#funde-und-quarantäne) · [Fehlende Komponenten installieren](#preflight-und-komponenten) · [Fehler melden](#supportpaket-und-fehlerbericht) · [Festplatte einhängen](#festplatte-öffnen-und-aushängen) · [Festplatte voll](#cleanup-assistant-und-übersicht) · [Festplatten einlesen](#hdd-slots-einrichten) · [Festplatten öffnen](#festplatte-öffnen-und-aushängen) · [Festplattenspeicher](#systemmonitor-und-temperatur) · [Firefox](#secure-browser-starten) · [Firewall AUS](#firewall-und-ufw) · [Firewall ausschalten](#firewall-und-ufw) · [Firewall EIN](#firewall-und-ufw) · [Firewall einschalten](#firewall-und-ufw) · [Firewall-Haertung](#härtung-und-rollback) · [Firewall-Status](#firewall-und-ufw) · [Flatpak](#repos-und-paketquellen) · [fmstream](#senderdatenbanken-aktualisieren) · [fstab prüfen](#systemdateien-lesen-und-prüfen) · [Fun](#fun-und-spiele) · [Funde anzeigen](#funde-und-quarantäne) · [Funde exportieren](#funde-und-quarantäne)
- **G** · [Gateway](#arp-und-routing) · [Gerätewächter](#devices-und-eingabegeräte) · [Gesamtanalyse](#security-systemcheck-ausführen) · [Geschützte Radioausgabe](#radioausgabe-und-miniplayer) · [Geschwindigkeit messen](#speedtest-und-server-id) · [GPU](#projectm-im-vollbild) · [GPU-Temperatur](#systemmonitor-und-temperatur) · [GRUB](#lynis-und-security-baseline) · [Gruppenschreibrecht entfernen](#path-und-path-guard) · [Guard-Ereignisse](#guard-ereignisse-und-monitoring)
- **H** · [Haertung](#härtung-und-rollback) · [Häkchen](#netmon-hilfe-im-chat) · [Handbuchsuche](#netmon-hilfe-im-chat) · [Hardening](#härtung-und-rollback) · [Härtungsindex](#lynis-audit) · [HDD öffnen](#festplatte-öffnen-und-aushängen) · [HDD Verwaltung](#hdd-slots-einrichten) · [HDD-Slots rechts](#festplatte-öffnen-und-aushängen) · [Headless](#startprobleme-und-diagnose) · [Hintergrundbild](#bild-im-log) · [Höhen](#radio-hören-und-sender-finden) · [Homepage-Adresse anzeigen](#eigene-sender-und-senderimport) · [Hop Lookup](#trace-starten-und-hops-lesen) · [Host vertrauen](#repos-und-paketquellen) · [hosts prüfen](#systemdateien-lesen-und-prüfen) · [Hosts-Datei bearbeiten](#systemdateien-bearbeiten) · [htop Snapshot](#htop-und-prozessdetails)
- **I** · [Icon-Cache](#systempflege-und-netzwerk-reset) · [iftop](#iftop-und-datenverkehr) · [In Chat-Eingabe einfügen](#textauswahl-und-kopieren) · [Infofenster](#erste-schritte-und-dokumentation) · [Input-Zugriffe](#devices-und-eingabegeräte) · [Instanz läuft](#startprobleme-und-diagnose) · [Interface](#iftop-und-datenverkehr) · [Internet AN](#internet-und-öffentliche-ip) · [Internet AUS](#internet-und-öffentliche-ip) · [Internet geht nicht](#internet-und-öffentliche-ip) · [Internetradio](#radio-hören-und-sender-finden) · [Internetverbindung](#internet-und-öffentliche-ip) · [IP holen](#internet-und-öffentliche-ip) · [ip route](#arp-und-routing) · [IPRD](#radiokataloge-und-grenzen) · [IPv6 AN](#killswitch-und-ipv6) · [IPv6 AUS](#killswitch-und-ipv6) · [ISP-Stealthmodus](#isp-stealthmodus)
- **J** · [Journal](#system-logs-und-protokolle) · [Journal-Pflege](#cleanup-module-und-protokoll)
- **K** · [Kataloggrenzen](#radiokataloge-und-grenzen) · [Keepalive](#wireguard-manuell-einrichten) · [Kein Ton](#radioausgabe-und-miniplayer) · [Kernel](#system-logs-und-protokolle) · [Kernel-Haertung](#härtung-und-rollback) · [Kernstatus](#ampel-und-systemrechte) · [Keyring](#chatgpt-konto-und-api-key) · [KI Antwortverhalten](#analyseprofil-und-antwortstil) · [KI Status](#systembewertung-und-bisherige-ergebnisse) · [Killswitch AN](#killswitch-und-ipv6) · [Killswitch AUS](#killswitch-und-ipv6) · [Klang für Visualisierung](#projectm-im-vollbild) · [Klickton](#startoptionen-und-sprache) · [Kommandozeile](#startprobleme-und-diagnose) · [Komplettanalyse](#security-systemcheck-ausführen) · [Konfigurationsdatei](#speicherorte-und-konfiguration) · [Konflikte bei der Wiederherstellung](#sicherung-wiederherstellen) · [Kontextmenü](#textauswahl-und-kopieren) · [Konto hinzufügen](#chatgpt-konto-und-api-key) · [Konto verbinden](#chatgpt-konto-und-api-key) · [Kritische Änderungen](#roots-änderungen-erklären)
- **L** · [LAN-Host](#spielmodus-und-ausnahmen) · [Latenz](#mtr-und-paketverlust) · [Laufwerk gesperrt](#festplatte-öffnen-und-aushängen) · [Laufzeit RTT](#trace-starten-und-hops-lesen) · [Laufzeitdateien](#speicherorte-und-konfiguration) · [Lernmaterial](#linux-reader-starten) · [Letzte Analysen](#systembewertung-und-bisherige-ergebnisse) · [Letzter Scan](#port-abgleich-und-ssh-regeln) · [Letzter Start](#system-logs-und-protokolle) · [Link testen](#links-im-schnellzugriff) · [Link-Slots](#links-im-schnellzugriff) · [Linux Reader im Startmenü](#linux-reader-starten) · [Linux-Befehle](#linux-reader-starten) · [Linux-Hilfe](#linux-reader-starten) · [Linux-Logs](#system-logs-und-protokolle) · [Live Snapshot](#iftop-und-datenverkehr) · [Lizenz](#erste-schritte-und-dokumentation) · [localhost](#nmap-und-lokale-ports) · [Log leeren](#netmon-log-markieren-und-analysieren) · [log_martians](#härtung-und-rollback) · [Lokale Wiedergabe](#lokale-medien-und-playlist) · [LUKS](#festplatte-öffnen-und-aushängen) · [Lynis Schnellaudit](#lynis-audit) · [Lynis übersetzen](#lynis-audit)
- **M** · [M3U](#eigene-sender-und-senderimport) · [Manuelle WireGuard-Konfiguration](#wireguard-manuell-einrichten) · [Manueller DNS](#dns-profile-und-manueller-dns) · [Maus](#devices-und-eingabegeräte) · [Media](#festplatte-öffnen-und-aushängen) · [Medienordner wählen](#lokale-medien-und-playlist) · [Mehrere Sender aufnehmen](#mehrfachaufnahme) · [Mehrfachaufnahme](#mehrfachaufnahme) · [Menü aktualisieren](#systempflege-und-netzwerk-reset) · [Menüpfade](#netmon-hilfe-im-chat) · [MilkDrop](#visualisierung-mit-projectm) · [Miniplayer](#radioausgabe-und-miniplayer) · [Mit Root lesen](#roots-und-systemintegrität) · [Mitschnitt](#radioaufnahmen-pro-sender) · [Mitschnitt Netzwerk](#capture-und-wireshark) · [Mitten](#radio-hören-und-sender-finden) · [Monitoring Start](#guard-ereignisse-und-monitoring) · [Monitoring starten](#prozesse-und-process-guard) · [Monitoring Stop](#guard-ereignisse-und-monitoring) · [Mount](#festplatte-öffnen-und-aushängen) · [MTR starten](#mtr-und-paketverlust)
- **N** · [Namensauflösung](#dns-guard-und-resolver) · [Nameserver](#dns-guard-und-resolver) · [NetMon aktualisieren](#installation-und-paketwechsel) · [NetMon installieren](#installation-und-paketwechsel) · [NetMon neu starten](#systempflege-und-netzwerk-reset) · [NetMon Roots unterstützen](#tooltips-und-spendenhinweis) · [NetMon sichern](#netmon-sichern) · [NetMon starten](#startprobleme-und-diagnose) · [NetMon updaten](#installation-und-paketwechsel) · [NetMon verwalten](#installation-und-paketwechsel) · [NetMon-Hilfe einschalten](#netmon-hilfe-im-chat) · [NetMon-Ordner öffnen](#speicherorte-und-konfiguration) · [NetMon-Sicherung exportieren](#netmon-sichern) · [NetMonhilfe](#netmon-hilfe-im-chat) · [Netzwerk-Debug-Log](#security-und-logging-beim-start) · [Netzwerk-Stack zurücksetzen](#systempflege-und-netzwerk-reset) · [Netzwerkcheck](#security-systemcheck-ausführen) · [Netzwerkprotokoll](#system-logs-und-protokolle) · [Netzwerkverbindungen](#verbindungen-nach-prozess-filtern) · [Neustart des Rechners](#systemaktionen-und-schnellzugriff) · [Nmap](#nmap-und-lokale-ports) · [noexec](#vor-quarantäne-für-downloads) · [nsswitch.conf](#systemdateien-lesen-und-prüfen) · [Null Dateien](#clamav-fortschritt-und-abbruch) · [Nur Abweichungen](#lynis-und-security-baseline) · [Nur Antworten](#verlauf-und-anzeige) · [Nur Ergebnisse](#verlauf-und-anzeige) · [Nur externe](#verbindungen-nach-prozess-filtern)
- **O** · [Offene Dienste](#port-abgleich-und-ssh-regeln) · [Offene Ports prüfen](#nmap-und-lokale-ports) · [Offline](#internet-und-öffentliche-ip) · [Online analysieren](#analyse-vorbereiten-und-online-auswerten) · [Ookla](#speedtest-und-server-id) · [OpenAI-API](#chatgpt-konto-und-api-key) · [Overlay](#bild-im-log)
- **P** · [Packet Capture](#capture-und-wireshark) · [Pakete entfernen](#preflight-und-komponenten) · [Paketlisten aktualisieren](#systempflege-und-netzwerk-reset) · [Paketquelle deaktivieren](#systemdateien-bearbeiten) · [Paketquellen prüfen](#systemdateien-lesen-und-prüfen) · [Paketreste](#paketreste-entfernen) · [Paketverlust](#mtr-und-paketverlust) · [Papierkorb](#cleanup-module-und-protokoll) · [PATH prüfen](#path-und-path-guard) · [PCAP](#capture-und-wireshark) · [PDF](#chat-und-dateien) · [Playlist laden](#lokale-medien-und-playlist) · [Playlist speichern](#lokale-medien-und-playlist) · [PLS](#eigene-sender-und-senderimport) · [Pop-Profil](#theme-studio-und-pop) · [Port 22](#port-abgleich-und-ssh-regeln) · [Port Reality Check](#port-abgleich-und-ssh-regeln) · [Portscan-Hinweise](#guard-ereignisse-und-monitoring) · [Preflight neu prüfen](#preflight-und-komponenten) · [Preset-Manager](#visualisierung-mit-projectm) · [Preset-Ordner](#visualisierung-mit-projectm) · [Private Key](#wireguard-manuell-einrichten) · [Probleme mit Chad analysieren](#lynis-audit) · [Process Guard](#prozesse-und-process-guard) · [Profil-Haertung](#härtung-und-rollback) · [Profilverwaltung](#secure-browser-starten) · [Profilwechsel](#vpn-slots-zuordnen) · [Programm verknüpfen](#links-im-schnellzugriff) · [projectM starten](#visualisierung-mit-projectm) · [Prompt für externen Chat](#vorschau-für-systemdaten) · [Prompt kopieren](#analyse-vorbereiten-und-online-auswerten) · [propupd](#rkhunter-referenz-übernehmen) · [Provider](#trace-starten-und-hops-lesen) · [Prozess als bekannt markieren](#prozesse-und-process-guard) · [Prozess exportieren](#htop-und-prozessdetails) · [Prozesse prüfen](#prozesse-und-process-guard) · [Prozessname](#verbindungen-nach-prozess-filtern) · [Prozessübersicht](#htop-und-prozessdetails) · [Prozesswächter](#prozesse-und-process-guard) · [Prüfsummen](#netmon-sichern) · [Public Key](#wireguard-manuell-einrichten) · [Purge](#paketreste-entfernen)
- **Q** · [Quarantäne anzeigen](#funde-und-quarantäne)
- **R** · [Radio anheften](#radioausgabe-und-miniplayer) · [Radio aufnehmen](#radioaufnahmen-pro-sender) · [Radio Browser](#senderdatenbanken-aktualisieren) · [Radio lösen](#radioausgabe-und-miniplayer) · [Radio-Desktopstarter](#radioausgabe-und-miniplayer) · [Radio-Notstopp](#systempflege-und-netzwerk-reset) · [Radiosender fehlen](#senderdatenbanken-aktualisieren) · [Radioverlauf](#zufallssender-und-verlauf) · [RAM](#systemmonitor-und-temperatur) · [Reasoning](#chat-und-dateien) · [Reboot](#systemaktionen-und-schnellzugriff) · [Referenz widerrufen](#rkhunter-referenz-übernehmen) · [Referenzupdate ausgegraut](#rkhunter-referenz-übernehmen) · [Regel entfernen](#firewall-und-ufw) · [Regel hinzufügen](#firewall-und-ufw) · [Rendern](#projectm-im-vollbild) · [Repository Guard](#repos-und-paketquellen) · [Repository-Scan](#repos-und-paketquellen) · [Repository-Vertrauensliste](#repository-baseline-und-vertrauen) · [resolv.conf](#systemdateien-lesen-und-prüfen) · [Resolver-Status](#dns-guard-und-resolver) · [Restkonfigurationen](#paketreste-entfernen) · [Restore](#sicherung-wiederherstellen) · [rkhunter Scan starten](#rootkithunter-prüfen) · [rkhunter Update](#rootkithunter-prüfen) · [rkhunter-Update reparieren](#rootkithunter-prüfen) · [Rohdaten](#analyseprofil-und-antwortstil) · [Root-Check](#lynis-und-security-baseline) · [Rootkit](#rootkithunter-prüfen) · [Roots Baseline Guard](#roots-und-systemintegrität) · [Route verfolgen](#trace-starten-und-hops-lesen) · [Routing Tabelle](#arp-und-routing)
- **S** · [Scan abbrechen](#clamav-fortschritt-und-abbruch) · [Scan dauert lange](#clamav-fortschritt-und-abbruch) · [Scan starten](#nmap-und-lokale-ports) · [Scanbericht speichern](#download-scan-und-zielordner) · [Schlagwortregister](#erste-schritte-und-dokumentation) · [Schlüssel](#repos-und-paketquellen) · [Schnellcheck](#security-systemcheck-ausführen) · [Schnellscan-Pfade](#clamav-und-schnellscan) · [Schnellstart](#geführte-touren) · [Schnellzugriff](#systemaktionen-und-schnellzugriff) · [Schwerpunkte](#analyseprofil-und-antwortstil) · [Screenshot](#chat-und-dateien) · [Secure Browser im Startmenü](#secure-browser-starten) · [Security](#security) · [Sender hinzufügen](#eigene-sender-und-senderimport) · [Sender suchen](#radio-hören-und-sender-finden) · [Senderdatei importieren](#eigene-sender-und-senderimport) · [Senderdatenbank](#senderdatenbanken-aktualisieren) · [Senderfilter](#radio-hören-und-sender-finden) · [Senderimport-Ordner](#eigene-sender-und-senderimport) · [Senderliste](#radio-hören-und-sender-finden) · [Senderwechsel](#zufallssender-und-verlauf) · [Server-IDs abrufen](#speedtest-und-server-id) · [Setup](#setup) · [Setup-Assistent öffnen](#preflight-und-komponenten) · [Shell-Profile](#path-und-path-guard) · [SHOUTcast](#senderdatenbanken-aktualisieren) · [Shutdown abbrechen](#systemaktionen-und-schnellzugriff) · [Sicherheitscheck](#security-systemcheck-ausführen) · [Sicherheitskopie anlegen](#netmon-sichern) · [Sicherheitskopie zurückspielen](#sicherung-wiederherstellen) · [Sicherheitsmonitoring](#guard-ereignisse-und-monitoring) · [Sicherung erstellen](#netmon-sichern) · [Sicherung wieder einspielen](#sicherung-wiederherstellen) · [Signaturen](#clamav-und-schnellscan) · [Snapshot exportieren](#htop-und-prozessdetails) · [Sollwert](#lynis-und-security-baseline) · [Spalten im Radio](#radio-hören-und-sender-finden) · [Speedtest-Verlauf](#speedtest-und-server-id) · [Speicherort für Aufnahme](#radioaufnahmen-pro-sender) · [Speicherplatz freigeben](#cleanup-assistant-und-übersicht) · [Spendenhinweis abschalten](#tooltips-und-spendenhinweis) · [Spiel starten](#fun-und-spiele) · [Spiel stoppen](#fun-und-spiele) · [Spieleordner](#fun-und-spiele) · [Spielmodus aktivieren](#spielmodus-und-ausnahmen) · [Spielmodus deaktivieren](#spielmodus-und-ausnahmen) · [Spielprofil](#spielmodus-und-ausnahmen) · [Sprache ändern](#startoptionen-und-sprache) · [SSH bei aktivem Killswitch](#killswitch-und-ipv6) · [SSH Regel entfernen](#port-abgleich-und-ssh-regeln) · [SSH Regel setzen](#port-abgleich-und-ssh-regeln) · [Standalone-Apps](#browser-und-starter) · [Standard-VPN links](#vpn-slots-zuordnen) · [Standardroute](#arp-und-routing) · [Startet nicht](#startprobleme-und-diagnose) · [Startmenü](#browser-und-starter) · [Startprotokoll](#startprobleme-und-diagnose) · [Startprüfungen](#security-und-logging-beim-start) · [Startup Guard](#startup-guard-und-autostart) · [Startup prüfen](#startup-guard-und-autostart) · [Status-Hilfe](#tooltips-und-spendenhinweis) · [Stealthmodus AN](#isp-stealthmodus) · [Stealthmodus AUS](#isp-stealthmodus) · [Steam Remote Play](#spielmodus-und-ausnahmen) · [Strenger Schutz](#isp-stealthmodus) · [Strg+A](#netmon-log-markieren-und-analysieren) · [Strg+C](#terminal-und-analysemodus) · [sudo](#ampel-und-systemrechte) · [Supportformular](#supportpaket-und-fehlerbericht) · [Supportordner](#supportpaket-und-fehlerbericht) · [Supportpaket erzeugen](#supportpaket-und-fehlerbericht) · [Swap leeren](#swap-verwalten) · [Swapdatei](#swap-verwalten) · [Swapgröße bearbeiten](#swap-verwalten) · [sysctl](#härtung-und-rollback) · [Sysinfo](#systemmonitor-und-temperatur) · [System](#system) · [System aktualisieren](#systempflege-und-netzwerk-reset) · [System analysieren](#cleanup-assistant-und-übersicht) · [System-Logs mit Chad analysieren](#vorschau-für-systemdaten) · [System-Snapshot](#timeshift-und-datensicherung) · [Systembewertung](#systembewertung-und-bisherige-ergebnisse) · [Systemcheck einrichten](#security-systemcheck-ausführen) · [Systemcheck Profile](#security-systemcheck-ausführen) · [Systemcheck starten](#security-systemcheck-ausführen) · [systemd](#startup-guard-und-autostart) · [Systemdateien vergleichen](#roots-und-systemintegrität) · [Systemfehler](#system-logs-und-protokolle) · [Systemlink](#links-im-schnellzugriff) · [Systemrechte freischalten](#ampel-und-systemrechte) · [Systemscan](#clamav-und-schnellscan)
- **T** · [Tastatur](#devices-und-eingabegeräte) · [Temp-Download](#vor-quarantäne-für-downloads) · [Temp-Ordner aktivieren](#vor-quarantäne-für-downloads) · [Temp-Ordner mit ClamAV prüfen](#download-scan-und-zielordner) · [Temporäre Dateien](#cleanup-module-und-protokoll) · [Terminal](#terminal-und-analysemodus) · [Theme Studio](#theme-studio-und-pop) · [Thumbnail-Cache](#cleanup-module-und-protokoll) · [Timeshift prüfen](#timeshift-und-datensicherung) · [Timeshift starten](#timeshift-und-datensicherung) · [tkinter](#startprobleme-und-diagnose) · [Tokenverbrauch](#systembewertung-und-bisherige-ergebnisse) · [Ton einrichten](#radioausgabe-und-miniplayer) · [Tools](#tools) · [Tooltips](#tooltips-und-spendenhinweis) · [Tour starten](#geführte-touren) · [Tour-Fortschritt zurücksetzen](#geführte-touren) · [Traceroute](#trace-starten-und-hops-lesen) · [Traffic](#iftop-und-datenverkehr) · [Transferpaket entladen](#baseline-transferpaket) · [Transferpaket exportieren](#baseline-transferpaket) · [Transferpaket importieren](#baseline-transferpaket) · [Transferpaket vergleichen](#baseline-transferpaket)
- **U** · [UFW Log leeren](#firewall-und-ufw) · [UFW Logging](#firewall-und-ufw) · [UFW Logging Standard](#security-und-logging-beim-start) · [UFW-Ausnahmen](#spielmodus-und-ausnahmen) · [UFW-Blocks](#guard-ereignisse-und-monitoring) · [Unmount](#festplatte-öffnen-und-aushängen) · [Unterordner pro Sender](#radioaufnahmen-pro-sender) · [Update von NetMon](#erste-schritte-und-dokumentation) · [Uptime](#systemmonitor-und-temperatur) · [URL](#links-im-schnellzugriff) · [USB-Geräte](#devices-und-eingabegeräte)
- **V** · [Verbindung unterbrochen](#internet-und-öffentliche-ip) · [Verbindungen PID](#verbindungen-nach-prozess-filtern) · [Verbindungsabbrüche](#mtr-und-paketverlust) · [Verified Radio Streams](#radiokataloge-und-grenzen) · [Verlauf / History](#roots-änderungen-erklären) · [Verschlüsselte DNS-Abfragen](#dot-und-dns-over-tls) · [Versionsprüfung](#erste-schritte-und-dokumentation) · [Vertrauen entfernen](#repository-baseline-und-vertrauen) · [Vertrauensliste](#prozesse-und-process-guard) · [Vertrauenswürdige Änderungen](#roots-änderungen-erklären) · [Vertrauenswürdige Referenz übernehmen](#rkhunter-referenz-übernehmen) · [Verwaltung entfernen](#installation-und-paketwechsel) · [Virenscan](#clamav-und-schnellscan) · [Visualizer](#visualisierung-mit-projectm) · [Vollbild](#projectm-im-vollbild) · [Volle Tour](#geführte-touren) · [Vollständiger Sicherheitsscan](#lynis-audit) · [Vor-Quarantäneordner](#vor-quarantäne-für-downloads) · [Vorschau-Popup](#analyse-vorbereiten-und-online-auswerten) · [VPN CH](#vpn-und-wireguard) · [VPN DE](#vpn-und-wireguard) · [VPN testen](#vpn-slots-zuordnen) · [VPN trennen](#vpn-und-wireguard) · [VPN verbinden](#vpn-und-wireguard) · [VPN-Autostart](#isp-stealthmodus) · [VPN-DNS](#dns-guard-und-resolver) · [VPN-Profil löschen](#vpn-slots-zuordnen) · [VPN-Slots rechts](#vpn-slots-zuordnen)
- **W** · [Was ist NetMon?](#erste-schritte-und-dokumentation) · [Was kann NetMon?](#erste-schritte-und-dokumentation) · [Weitere Status](#ampel-und-systemrechte) · [Whitelist](#roots-änderungen-erklären) · [Whoami](#internet-und-öffentliche-ip) · [Wie starte ich NetMon?](#startprobleme-und-diagnose) · [Wie starte ich NetMon neu?](#systempflege-und-netzwerk-reset) · [Wieder einspielen](#sicherung-wiederherstellen) · [Wiederherstellung manuell geprüft](#killswitch-und-ipv6) · [Wiederherstellung öffnen](#timeshift-und-datensicherung) · [WireGuard-Profile einlesen](#vpn-und-wireguard) · [Wireshark öffnen](#capture-und-wireshark) · [Wireshark-Start sperren](#security-und-logging-beim-start)
- **X** · [XDG](#speicherorte-und-konfiguration) · [XSPF](#eigene-sender-und-senderimport)
- **Z** · [Zehn Sender](#mehrfachaufnahme) · [Zeilenumbruch](#chat-und-dateien) · [Zielordner auswählen](#download-scan-und-zielordner) · [ZIP-Datei](#supportpaket-und-fehlerbericht) · [ZIP-Paket importieren](#visualisierung-mit-projectm) · [Zoom](#verlauf-und-anzeige) · [Zufallsmodus](#zufallssender-und-verlauf) · [Zufallssender](#zufallssender-und-verlauf) · [Zurücksetzen](#startoptionen-und-sprache)
