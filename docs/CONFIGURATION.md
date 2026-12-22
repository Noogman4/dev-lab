# Konfiguration NetMon

## Speicherorte

- Konfigurationsverzeichnis: `XDG_CONFIG_HOME/netmon` oder `~/.config/netmon` (`netmon/core/state.py`).
- Status-/State-Verzeichnis: `XDG_STATE_HOME/netmon` oder `~/.local/state/netmon` (`netmon/core/state.py`).
- Dokumentenverzeichnis: `~/Documents/NetMon` oder `~/Dokumente/NetMon` (`netmon/core/state.py`).
- Diagnoseordner: `~/Documents/NetMon/diagnostics` oder `~/Dokumente/NetMon/diagnostics` (`netmon/core/diagnostics.py`).
- Supportordner: `~/Documents/NetMon/support` oder `~/Dokumente/NetMon/support` (`netmon/core/support_bundle.py`).
- Theme-Studio-Profile: `~/Documents/NetMon/ThemeStudio` oder `~/Dokumente/NetMon/ThemeStudio` (`app.py`).
- Linux-Hilfe-PDF-Bibliothek: `~/Documents/NetMon/LinuxHelp` oder `~/Dokumente/NetMon/LinuxHelp` mit `pdfs/` und `meta/` (`netmon/services/linux_help_library_service.py`).
- ClamAV-Benutzersignaturen: `XDG_DATA_HOME/netmon/clamav-db` oder `~/.local/share/netmon/clamav-db` (`netmon/features/clamav_controller.py`).

## Konfigurationsdateien

| Datei | Standardort | Zweck |
| --- | --- | --- |
| `config.json` | Config | App-Einstellungen (`self.netmon_config_path`) |
| `ai_config.json` | Config | Chad-/AI-bezogene Einstellungen (`self.ai_config_path`) |
| `linux_help_commands.json` | Config | Linux-Hilfe-Daten |
| `netmon_hdd_slots.json` | Config | HDD-Slot-Konfiguration |
| `netmon_link_slots.json` | Config | Link-Slot-Konfiguration |
| `netmon_vpn_slots.json` | Config | VPN-Slots |
| `netmon_primary_vpn_slots.json` | Config | Primaere VPN-Slots |
| `netmon_privacy.json` | Config | Privacy-/DNS-/VPN-Einstellungen |
| `radio_stations.json` | Config | Radio-Stationen |
| `radio_favorites.json` | Config | Radio-Favoriten |
| `radio_settings.json` | Config | Radio-Einstellungen |

Die Schnellscan-Auswahl liegt in `config.json`:

- `clamav_quickscan_targets`: aktivierte Standardordner (`downloads`, `desktop`, `documents_de`, `documents_en`).
- `clamav_quickscan_custom_paths`: zusaetzliche, vom Benutzer ausgewaehlte absolute Ordnerpfade.
- Sind noch keine Werte gespeichert, verwendet NetMon die vorhandenen Standardordner. Im ClamAV-Tab koennen die Pfade ueber `Schnellscan-Pfade` geaendert und auf den Standard zurueckgesetzt werden.

## State- und Laufzeitdateien

| Datei / Ordner | Standardort | Zweck |
| --- | --- | --- |
| `radio_db.json` | State | Radio-Datenbank |
| `radio_db_meta.json` | State | Radio-DB-Metadaten |
| `radio_host_state.json` | State | Host-Status fuer eingebetteten Radio-Betrieb |
| `radio_attach_request.json` | State | Attach-Anforderung |
| `radio_standalone_attach_request.json` | State | Standalone-Attach-Anforderung |
| `radio_standalone_show_request.json` | State | Show-Anforderung fuer Standalone-Radio |
| `radio_detached_state.json` | State | Status fuer losgeloesten Player |
| `radio_handover_request.json` | State | Handover an externen Player |
| `radio_handover_ack.json` | State | Handover-Bestaetigung |
| `netmon_security_baseline.json` | State | Security-Baseline |
| `startup_guard_baseline.json` | State | Startup-Guard-Baseline |
| `startup_guard_trustlist.json` | State | Startup-Guard-Trustlist |
| `repository_guard_baseline.json` | State | Repository-Guard-Baseline |
| `repository_guard_trustlist.json` | State | Repository-Guard-Trustlist |
| `process_guard_trustlist.json` | State | Process-Guard-Trustlist |
| `roots_baseline_guard_baseline.json` | State | Roots-Baseline-Guard-Baseline |
| `roots_baseline_guard_whitelist.json` | State | Roots-Baseline-Guard-Whitelist |
| `netmon_clamav_findings.json` | State | Persistierte ClamAV-Funde |
| `captures/` | State | Packet-Capture-Dateien |
| `logs/speedtest_history.jsonl` | State | Speedtest-Historie |
| `logs/` | State | Laufzeit- und Feature-Logs, z. B. `speedtest_history.jsonl` |
| `WireGuard/` | Documents | NetMon-Importordner fuer lokale WireGuard-Profile |
| `LinuxHelp/pdfs/` | Documents | Importierte Linux-Hilfe-PDFs |
| `LinuxHelp/meta/` | Documents | JSON-Metadaten zu importierten Linux-Hilfe-PDFs |

## Diagnose- und Supportdateien

| Datei / Ordner | Standardort | Zweck |
| --- | --- | --- |
| `startup_error.log` | Documents/diagnostics | Startfehlerprotokoll mit Bootstrap- und GUI-Startfehlern |
| `crash.log` | Documents/diagnostics | Sammellog fuer Laufzeitabstuerze |
| `netmon-*.json` | Documents/diagnostics | Strukturierte Diagnoseberichte fuer Start- und Laufzeitfehler |
| `netmon-support-*.zip` | Documents/support | Supportpaket mit Manifest, Diagnosebericht und Fehlerprotokollen |

## Standardwerte

- App-Version laut `netmon/config/constants.py`: `1.1.26` (lokaler Audit-Kandidat)
- Theme-Startwert: `light` als bevorzugtes Theme in `App.__init__`.
- Das losgeloeste Standalone-Radio erzwingt aktuell `dark` als Start- und Laufzeittheme; der eingebettete Radio-Tab folgt weiter dem NetMon-/Radio-Theme.
- Chad-Startmodell: `gpt-4.1-mini`.
- DNS Guard startet mit `False` / inaktiv, mehrere Statusvariablen initialisieren auf Platzhaltertexte.
- Fehler- und Supportdiagnose ist standardmaessig aktiv; Supportpakete werden bei Bedarf manuell aus der UI erzeugt.
- Der About-Dialog kann online `https://netmonroots.com/latest-version.json` pruefen und bei einer neueren Website-Version auf die Downloadseite verweisen.

## Backup / Restore

- Das Repository enthaelt Shell-Skripte fuer Backups und Restore unter `scripts/`, z. B. `backup_dev_lab.sh`, `restore_dev_lab_backup.sh` und `restore_selected_dev_lab_backup.sh`.
- Zusaetzlich existiert bereits [BACKUP_RESTORE.md](./BACKUP_RESTORE.md).
- Diese CLI-Restores verlangen ein signiertes Manifest und einen unabhaengig
  vertrauten Backup-Public-Key. Standardziel ist ein neues privates Verzeichnis;
  Originalpfade benoetigen `--restore-original-paths` und privilegierten Aufruf.
- Fuer Feature-spezifische JSON-Dateien erfolgt die Persistenz ueber `safe_write_json()` oder lokale JSON-Schreiber.
- Der Backup-Tab exportiert ausgewaehlte NetMon-Dokumentenordner. Der Ordner
  `Security` enthaelt auch `Security/Transferpakete`; die Bearbeitung dieser
  Transferpakete erfolgt im Lynis-/Haertungs-Tab.
- Im Backup-Tab sind die Transferpaket-Aktionsbuttons bewusst nicht gedoppelt.
  Dort bleiben nur Sicherungs- und Oeffnen-Aktionen fuer NetMon-Ordner.

## Security Baseline / UFW-sysctl

- NetMon schreibt die freigegebene Kernel-Baseline in
  `/etc/sysctl.d/99-zz-netmon-hardening.conf`.
- UFW kann ueber `/etc/ufw/sysctl.conf` eigene Netzwerk-sysctl-Werte spaeter
  erneut laden. NetMon erkennt abweichende UFW-Werte in der Baseline-Begruendung.
- Der UFW-Haertungsschritt kann die beiden `log_martians`-Werte in
  `/etc/ufw/sysctl.conf` dauerhaft auf `1` setzen. Vorher wird ein Backup mit
  dem Muster `/etc/ufw/sysctl.conf.netmon-backup-YYYYMMDD-HHMMSS` erstellt.
- `rp_filter`-Konflikte aus `/etc/ufw/sysctl.conf` werden als Diagnosehinweis
  angezeigt; die profilbezogene Statusbewertung bleibt unveraendert.

## Unklar / Nicht dokumentiert

- Es gibt keine zentrale schema-basierte Dokumentation aller JSON-Dateien.
- Defaultwerte vieler einzelner Settings liegen verteilt in `App.__init__`, `_default_settings_payload()` und Feature-Modulen; nicht jedes Setting ist separat kommentiert.

## Hinweise zu VPN-/WireGuard-Profilen

- NetMon liest WireGuard-Profile nicht nur aus Slot-JSON-Dateien, sondern auch aus:
  - `/etc/wireguard/*.conf`
  - `Documents/NetMon/WireGuard` bzw. `Dokumente/NetMon/WireGuard`
  - echten NetworkManager-`wireguard`-Connections
- Seit dem aktuellen Stand werden dabei keine allgemeinen NetworkManager-`vpn`-Connections mehr als WireGuard-Profile in den NetMon-Profilpool aufgenommen.
