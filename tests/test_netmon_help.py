"""Verify local handbook selection and opt-in Chad requests without a network."""

import json
import time
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from netmon.features import chad_controller
from netmon.services import netmon_help
from netmon.services.ai_online_service import AiOnlineService


@pytest.mark.parametrize(
    "question,answer",
    [
        (
            "Wie spiele ich eine Sicherung wieder ein?",
            "Sicherung prüfen und wiederherstellen",
        ),
        ("Wie kann ich eine Sicherheitskopie zurückspielen?", "NetMon verwalten"),
        (
            "Wo speichere ich Radioaufnahmen pro Sender?",
            "Aufnahmen in Unterordnern pro Sender speichern",
        ),
        ("Wie starte ich Secure Browser?", "Secure Browser starten"),
        ("Wie verbinde ich Chad ohne API-Key?", "ChatGPT-Konto"),
    ],
)
def test_handbook_returns_relevant_current_instructions(question, answer):
    context = netmon_help.handbook_context(question)
    assert answer in context
    assert context.count("### ") <= 2
    assert len(context) < 4000


def test_missing_or_unrelated_handbook_context(monkeypatch, tmp_path):
    assert not netmon_help.handbook_context("Wie funktioniert die Kamera auf dem Mars?")
    monkeypatch.setattr(netmon_help, "_HANDBOOK", tmp_path / "missing.md")
    assert not netmon_help.handbook_context("Wie stelle ich eine Sicherung wieder her?")


@pytest.mark.parametrize("enabled", [False, True])
def test_send_only_reads_and_attaches_handbook_when_enabled(monkeypatch, enabled):
    question = "Wie stelle ich eine Sicherung wieder her?"
    input_widget = Mock()
    input_widget.get.return_value = question
    service = Mock()
    service.is_available.return_value = True
    service.chat.return_value = True, "Antwort"
    app = SimpleNamespace(
        chad_chat_input=input_widget,
        chad_chat_history=[],
        chad_pending_files=[],
        chad_netmon_help_var=SimpleNamespace(get=lambda: enabled),
        chad_chat_status_var=Mock(),
        ai_online_service=service,
        tr=lambda key, default=None: default or key,
    )
    lookup = Mock(return_value="Auszug aus dem Handbuch")
    monkeypatch.setattr(chad_controller, "handbook_context", lookup)
    monkeypatch.setattr(chad_controller, "ensure_chad_enabled", lambda _: True)
    monkeypatch.setattr(chad_controller, "append_to_chad_output", Mock())
    monkeypatch.setattr(chad_controller, "refresh_chad_runtime_status", Mock())
    monkeypatch.setattr(chad_controller, "call_in_ui_thread", Mock())
    thread = SimpleNamespace(
        Thread=lambda target, daemon: SimpleNamespace(start=target)
    )
    monkeypatch.setattr(chad_controller, "threading", thread)

    assert chad_controller.send_chad_chat_message(app) == "break"
    assert app.chad_chat_history == [{"role": "user", "content": question}]
    if enabled:
        lookup.assert_called_once_with(question)
        assert service.chat.call_args.kwargs["handbook"] == lookup.return_value
    else:
        lookup.assert_not_called()
        assert service.chat.call_args.kwargs == {"files": []}


@pytest.mark.parametrize("connection", ["api", "chatgpt"])
def test_handbook_reaches_both_chad_connections(monkeypatch, connection):
    service = AiOnlineService()
    service.api_key = "test-api-key"
    service.set_account("test-account-token", "account-model", time.time() + 300)
    service.connection = connection
    requests = []

    def transport(url, headers, payload, timeout):
        requests.append(payload)
        response = {"status": "completed", "output_text": "Antwort"}
        if connection == "chatgpt":
            event = json.dumps({"type": "response.completed", "response": response})
            return 200, f"data: {event}\n\n"
        return 200, json.dumps(response)

    monkeypatch.setattr(service, "_post_json", transport)
    messages = [{"role": "user", "content": "Wo finde ich meine Sicherung?"}]
    assert service.chat(messages, handbook="### Backup\nÖffne NetMon verwalten.") == (
        True,
        "Antwort",
    )
    assert service.chat(messages, handbook="") == (True, "Antwort")
    assert service.chat(messages) == (True, "Antwort")
    assert "Öffne NetMon verwalten." in str(requests[0]["input"])
    assert "kein passender Abschnitt" in str(requests[1]["input"])
    assert "Benutzeranleitung" not in str(requests[2]["input"])


@pytest.mark.parametrize(
    "question,expected",
    [
        ("Was ist NetMon?", "Über dieses Programm → Dokumentation öffnen"),
        ("Wie starte ich NetMon?", "Startmenü → NetMon"),
        ("Wie starte ich NetMon neu?", "NetMon neu starten"),
        ("Wie schalte ich die Netmonhilfe ein?", "NetMon-Hilfe einschalten"),
        ("Wie richte ich Chad ein?", "Chad-Anbindung aktiv"),
        ("Welche Sender liefert Radio Browser?", "Sender verwalten → Datenbanken"),
        ("Wie öffne ich das Terminal neben Chad?", "Terminal → ▾"),
        ("Wie analysiere ich das Log mit Chad?", "Log → NetMon → Analyse mit Chad"),
        ("Wo finde ich Kernel Meldungen?", "Log → System-Logs → Protokolle"),
        ("Wie prüfe ich die fstab?", "Log → System-Logs → Systemdateien"),
        ("Wie verfolge ich Hops mit Traceroute?", "Trace starten"),
        ("Wo finde ich ESTABLISHED?", "Netz → Verbindungen Aktionen"),
        ("Wo ändere ich die DNS-Server?", "DNS verwalten..."),
        ("Wie aktiviere ich DNS over TLS?", "DoT AN"),
        ("Wie nutze ich die NetMon-Hilfe?", "NetMon-Hilfe einschalten"),
        ("Wie sende ich einen Screenshot?", "Datei einfügen"),
        ("Wo starte ich den Security Systemcheck?", "Rechts → Security Systemcheck"),
        ("Wie stelle ich die Swapgroesse ein?", "Swapgröße bearbeiten"),
        ("Wie öffne ich Media oder Container?", "HDD Slots → Name der Festplatte"),
        ("Wie richte ich Automount ein?", "Bei NetMon-Start automatisch mounten"),
        ("Wie speichere ich einen Systemlink?", "System → Links"),
        ("Wo finde ich die VPN-Slots?", "System → VPN Slots"),
        ("Wo messe ich Paketverlust?", "Tools → MTR"),
        ("Wo finde ich Nmap?", "Tools → Nmap"),
        ("Wie messe ich Traffic mit iftop?", "Tools → iftop"),
        ("Wo sehe ich CPU-Verbrauch in htop?", "Tools → htop"),
        ("Wie ändere ich die Farben im Theme Studio?", "Pop-Profil laden"),
        ("Wie importiere ich 72FM?", "Sender verwalten → Datenbanken"),
        (
            "Wie kann ich mehrere Radiosender aufnehmen?",
            "Zur Mehrfachaufnahme hinzufügen",
        ),
        ("Wo ist der Preset-Manager?", "Visualisierung → projectM starten"),
        ("Wo ist der Spieleordner?", "Tools → Fun"),
        ("Wo finde ich den Linux Reader?", "Tools → Linux"),
        ("Wo entferne ich Paketreste?", "Cleanup Assistant → Paketreste"),
        ("Wie prüfe ich USB-Geräte?", "Security → Devices"),
        ("Wie schalte ich die Firewall ein?", "Security → Firewall → Übersicht"),
        ("Wo sind die Guard-Ereignisse?", "Firewall → Guard-Ereignisse"),
        ("Was bedeutet Gruppenschreibrecht entfernen?", "Security → Path"),
        ("Wie prüfe ich verdächtige Prozesse?", "Security → Prozesse"),
        ("Warum dauert der ClamAV Scan lange?", "Scan abbrechen"),
        ("Wie geht das Lynis Schnellaudit?", "Security → Lynis → Lynis"),
        ("Wie kann ich die Haertung anpassen?", "Security → Lynis → Haertung"),
        ("Was bedeutet propupd?", "Security → Rootkithunter"),
        ("Wo finde ich den Repository Guard?", "Security → Repos"),
        ("Wo ist die Roots Baseline?", "Security → Roots"),
        ("Wie pruefe ich die Autostart-Eintraege?", "Security → Startup"),
        ("Wo starte ich Wireshark?", "Security → Capture"),
        ("Wo ist D-Scan?", "Temp-Ordner aktivieren"),
        ("Wie ändere ich die Sprache?", "Setup → Allgemein"),
        ("Wo finde ich die Tour?", "Setup → Tour"),
        ("Wie erstelle ich ein Supportpaket?", "Setup → Support"),
    ],
)
def test_help_finds_navigation_for_real_tasks(question, expected):
    result = netmon_help.handbook_context(question)
    assert expected in result
    assert "](#" not in result
    assert "## Schlagwortregister" not in result
    assert len(result) < 4000


def test_printed_index_is_used_for_lookup_without_being_sent(monkeypatch, tmp_path):
    guide = tmp_path / "guide.md"
    guide.write_text(
        "## System\n\n### Laufwerk öffnen\n\n**System → HDD**\n\n"
        "## Schlagwortregister\n\n- [Wechseldatenträger](#laufwerk-öffnen)\n",
        encoding="utf-8",
    )
    monkeypatch.setattr(netmon_help, "_HANDBOOK", guide)
    assert netmon_help.handbook_context("Wo finde ich Wechseldatentraeger?") == (
        "### Laufwerk öffnen\n**System → HDD**"
    )
    guide.write_bytes(b"x" * (128 * 1024 + 1))
    assert netmon_help.handbook_context("Laufwerk") == ""


def test_guide_fits_limits_and_each_chapter_has_a_path_and_index_entry():
    guide = netmon_help._HANDBOOK.read_text(encoding="utf-8")
    assert len(guide.encode()) <= 128 * 1024
    sections = list(netmon_help._sections(guide))
    assert sections
    for title, aliases, body in sections:
        assert aliases, title
        assert body.startswith("**") and "→" in body.split("**")[1], title
        assert len(body) <= netmon_help._MAX_EXCERPT, title
