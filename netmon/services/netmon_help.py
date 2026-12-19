"""Find small, relevant excerpts in the NetMon handbook shipped with the app."""

from collections import defaultdict
from pathlib import Path
import re
import unicodedata

try:
    from netmon.core.import_limits import ImportLimitError, read_bounded_text
except ModuleNotFoundError:
    from core.import_limits import ImportLimitError, read_bounded_text


_HANDBOOK = Path(__file__).resolve().parents[2] / "docs" / "USER_GUIDE.md"
_HEADINGS = re.compile(r"^#{2,4} +([^\n]+)\n", re.MULTILINE)
_LINK = re.compile(r"\[([^\]\n]+)\]\(#([\w-]+)\)")
_STOP_WORDS = set(
    "aber alle andere auch auf aus bei bitte brauche das dein dem den der die dies ein eine "
    "einen einer etwas dass does dort durch finde finden for from funktioniert "
    "gibt habe hat hier ich ist kann kein keine konnen lasst mache make man mein "
    "meine meinen mir mit mochte muss nach netmon neu nicht noch oder offne offnen ohne "
    "please sind soll starte starten tab tabs the und unter von warum was welche "
    "welchen wenn wer wie wird wo with wurde you zum zur".split()
)
_MAX_EXCERPT = 1800


def _normalize(text):
    normalized = unicodedata.normalize("NFKD", text.casefold())
    normalized = re.sub(r"\bd[- ]scan\b", "dscan", normalized)
    normalized = "".join(c for c in normalized if not unicodedata.combining(c))
    for pair in ("ae", "oe", "ue"):
        normalized = normalized.replace(pair, pair[0])
    return " ".join(re.findall(r"[^\W_]+", normalized))


def _terms(normalized):
    return {
        word
        for word in normalized.split()
        if (len(word) >= 3 or word in {"ip", "ki", "id", "22"})
        and word not in _STOP_WORDS
    }


def _sections(handbook):
    """Use the printed index as aliases, never as an excerpt or a file path."""
    guide, _, index = handbook.partition("\n## Schlagwortregister\n")
    aliases = defaultdict(set)
    for label, anchor in _LINK.findall(index):
        aliases[anchor].add(_normalize(label))

    chapters = list(_HEADINGS.finditer(guide))
    for chapter, following in zip(chapters, chapters[1:] + [None]):
        end = following.start() if following else len(guide)
        body = guide[chapter.end() : end].strip()
        if body:
            title = chapter[1].strip()
            anchor = title.lower().replace(" ", "-")
            yield title, aliases[anchor], _LINK.sub(r"\1", body)


def handbook_context(question):
    """Return up to two matching chapters without reading other user files."""
    query = _normalize(question[:2048])
    if not query:
        return ""
    terms = _terms(query)
    try:
        handbook = read_bounded_text(_HANDBOOK, 128 * 1024, label="NetMon-Hilfe")
    except (ImportLimitError, OSError):
        return ""

    matches = []
    for title, aliases, body in _sections(handbook):
        # The first bold phrase is the navigation path for this task.
        path = re.match(r"\*\*(.+?)\*\*", body)
        title_hits = len(terms & _terms(_normalize(title)))
        alias_hits = len(terms & _terms(" ".join(aliases)))
        path_hits = len(terms & _terms(_normalize(path[1]))) if path else 0
        body_hits = len(terms & _terms(_normalize(body)))
        # A specific register phrase like "Radio Browser" beats two unrelated
        # hits for "Radio" and "Browser" in separate navigation paths.
        phrase = any(" " in label and f" {label} " in f" {query} " for label in aliases)
        score = title_hits * 5 + alias_hits * 4 + path_hits * 2 + 12 * phrase
        if query in aliases:
            score += 30
        if score or (terms and body_hits >= min(2, len(terms))):
            snippet = body[:_MAX_EXCERPT]
            if len(body) > _MAX_EXCERPT:
                snippet = snippet.rpartition("\n")[0] or snippet
                snippet += "\n[…]"
            matches.append((score + body_hits, f"### {title}\n{snippet}"))
    matches.sort(key=lambda hit: hit[0], reverse=True)
    if not matches:
        return ""
    return "\n\n".join(
        snippet for score, snippet in matches[:2] if score >= matches[0][0] / 2
    )
