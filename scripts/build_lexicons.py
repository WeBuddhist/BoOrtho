"""Build the three seed lexicons (abbreviation, archaic, variant_spelling) from ``data/``.

Run from the repository root::

    python scripts/build_lexicons.py

Inputs (all under ``data/res/``):

* the Transcription Standards བསྐུངས་ཡིག CSV -> ``abbreviation.tsv``
* ``archaic_words.yml`` (archaic forms only, no targets) combined with the
  pair lists below -> ``archaic.tsv``
* ``monlam_alt_spellings.csv`` and ``alternatives.sqlite`` (alternative -> main
  spelling pairs) -> ``variant_spelling.tsv`` (and ``archaic.tsv`` for pairs
  whose source is a listed archaic form)
* ``modern_words.yml`` -> used only to flag ``ambiguous`` entries

The three lexicons go to ``src/boortho/lexicons/`` as package data (and nothing else is written
there). Helper files go to ``data/res/``: archaic forms that have no target in
any input are written to ``archaic_unmapped.txt`` for the maintainer to
complete, and ``variant_spelling_undecided.tsv`` lists pairs whose direction
is undecided.
"""
from __future__ import annotations

import csv
import difflib
import re
import sqlite3
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Set, Tuple

import yaml

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
RES = DATA / "res"
OUT = ROOT / "src" / "boortho" / "lexicons"

ABBREVIATION_CSV = (
    RES / "Transcription Standards - General Punctuation & Pagination Rules - བསྐུངས་ཡིག.csv"
)
ARCHAIC_YML = RES / "archaic_words.yml"
MODERN_YML = RES / "modern_words.yml"
MONLAM_CSV = RES / "monlam_alt_spellings.csv"
ALT_SQLITE = RES / "alternatives.sqlite"

HEADER = ["source", "target", "ambiguous", "reference", "note"]
TSHEG_CHARS = "\u0f0b\u0f0c"
# Monlam "main words" that are verb-tense labels, not spellings.
GRAMMAR_LABELS = {"སྐུལ་ཚིག", "འདས་པ", "མ་འོངས་པ", "ད་ལྟ་བ"}
ALT_SEPARATOR = re.compile(r"\s*/\s*|\n")


@dataclass
class Entry:
    """One lexicon row.

    Attributes:
        source: Form found in the text.
        target: Form it is replaced with.
        ambiguous: True if ``source`` is also a valid word in another sense.
        reference: Where the entry comes from.
        notes: Free-text comments, joined with ``; `` on output.
    """

    source: str
    target: str
    ambiguous: bool = False
    reference: str = ""
    notes: List[str] = field(default_factory=list)


@dataclass
class Report:
    """Counts and rejects collected while building, printed at the end."""

    lines: List[str] = field(default_factory=list)

    def add(self, message: str) -> None:
        """Record one report line."""
        self.lines.append(message)


def strip_form(text: str) -> str:
    """Trim whitespace and any trailing tsheg so entries match on whole syllables."""
    return text.strip().rstrip(TSHEG_CHARS).strip()


def trim_form(text: str) -> str:
    """Trim whitespace only, keeping any trailing tsheg as written in the source."""
    return text.strip()


def is_tibetan(text: str) -> bool:
    """Return True if ``text`` is non-empty and only uses the Tibetan Unicode block."""
    return bool(text) and all(0x0F00 <= ord(c) <= 0x0FFF for c in text)


def nfd_key(text: str) -> str:
    """Return a canonical-decomposition key used to detect duplicate sources."""
    return unicodedata.normalize("NFD", text)


def syllables(text: str) -> List[str]:
    """Split ``text`` at the tsheg into non-empty syllables."""
    return [s for s in text.replace("\u0f0c", "\u0f0b").split("\u0f0b") if s]


def similarity(a: str, b: str) -> float:
    """Return a 0-1 character similarity between two forms."""
    return difflib.SequenceMatcher(None, a, b).ratio()


def looks_like_spelling_pair(a: str, b: str, min_ratio: float, max_syll_gap: int) -> bool:
    """Heuristic filter that drops pairs whose target is a gloss or unrelated word."""
    if abs(len(syllables(a)) - len(syllables(b))) > max_syll_gap:
        return False
    return similarity(a, b) >= min_ratio


def add_entry(
    table: Dict[str, Entry],
    source: str,
    target: str,
    reference: str,
    note: str = "",
    ambiguous: bool = False,
) -> None:
    """Insert an entry; a repeated source keeps the first target and marks it ambiguous."""
    key = nfd_key(source)
    existing = table.get(key)
    if existing is None:
        entry = Entry(source, target, ambiguous, reference)
        if note:
            entry.notes.append(note)
        table[key] = entry
        return
    if nfd_key(existing.target) == nfd_key(target):
        return
    existing.ambiguous = True
    existing.notes.append(f"also read as {target} ({reference})")


# --------------------------------------------------------------------------- abbreviation


def read_abbreviation_rows() -> Iterable[Tuple[List[str], List[str], str]]:
    """Yield ``(sources, targets, note)`` for each usable row of the བསྐུངས་ཡིག CSV."""
    with ABBREVIATION_CSV.open(encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.reader(handle))
    for row in rows[1:]:
        short, full, gloss, comment = (row + [""] * 6)[2:6]
        sources = [trim_form(s) for s in ALT_SEPARATOR.split(short) if s.strip()]
        targets = [trim_form(t) for t in ALT_SEPARATOR.split(full) if t.strip()]
        note = "; ".join(p.strip() for p in (gloss, comment) if p.strip())
        yield sources, targets, note.replace("\n", " ").replace("\t", " ")


def build_abbreviation(report: Report) -> Dict[str, Entry]:
    """Build the abbreviation lexicon from the བསྐུངས་ཡིག CSV, keeping tsheg as written."""
    table: Dict[str, Entry] = {}
    reference = "Transcription Standards, བསྐུངས་ཡིག sheet"
    for sources, targets, note in read_abbreviation_rows():
        if not sources or not targets:
            if sources or targets:
                report.add(f"abbreviation: skipped incomplete row {sources} -> {targets}")
            continue
        extra = f"alternative expansions: {' / '.join(targets[1:])}" if len(targets) > 1 else ""
        for source in sources:
            if not (is_tibetan(source) and is_tibetan(targets[0])) or source == targets[0]:
                report.add(f"abbreviation: rejected {source!r} -> {targets[0]!r}")
                continue
            add_entry(table, source, targets[0], reference, note, ambiguous=bool(extra))
            if extra:
                table[nfd_key(source)].notes.append(extra)
    return table


# --------------------------------------------------------------------------- pair sources


@dataclass
class Pair:
    """An alternative -> main spelling pair with its provenance."""

    source: str
    target: str
    reference: str
    curated: bool


def read_monlam_pairs() -> Tuple[List[Pair], Set[str]]:
    """Return curated Monlam pairs (status ``ok``) and the set of Monlam headwords."""
    pairs: List[Pair] = []
    headwords: Set[str] = set()
    with MONLAM_CSV.open(encoding="utf-8-sig", newline="") as handle:
        for row in csv.DictReader(handle):
            source, target = strip_form(row["alternative_word"]), strip_form(row["main_word"])
            if row["status"] != "ok" or target in GRAMMAR_LABELS:
                continue
            headwords.add(target)
            if looks_like_spelling_pair(source, target, 0.4, 2):
                pairs.append(Pair(source, target, "monlam_alt_spellings.csv", True))
    return pairs, headwords


def read_sqlite_pairs() -> List[Pair]:
    """Return pairs from ``alternatives.sqlite`` that pass the stricter similarity filter."""
    with sqlite3.connect(ALT_SQLITE) as conn:
        rows = conn.execute("SELECT word1, word2 FROM alt_word").fetchall()
    pairs = []
    for word1, word2 in rows:
        source, target = strip_form(word1), strip_form(word2)
        if looks_like_spelling_pair(source, target, 0.6, 1):
            pairs.append(Pair(source, target, "alternatives.sqlite", False))
    return pairs


def read_word_list(path: Path) -> List[str]:
    """Read a YAML list of Tibetan words, stripped of trailing tsheg."""
    return [strip_form(w) for w in yaml.safe_load(path.read_text(encoding="utf-8"))]


# --------------------------------------------------------------------------- archaic / variant


def best_pairs(pairs: Iterable[Pair]) -> Dict[str, List[Pair]]:
    """Group valid pairs by source, curated first then most similar first."""
    grouped: Dict[str, List[Pair]] = {}
    for pair in pairs:
        if pair.source == pair.target or not (is_tibetan(pair.source) and is_tibetan(pair.target)):
            continue
        grouped.setdefault(nfd_key(pair.source), []).append(pair)
    for options in grouped.values():
        options.sort(key=lambda p: (not p.curated, -similarity(p.source, p.target)))
    return grouped


def to_table(grouped: Dict[str, List[Pair]]) -> Dict[str, Entry]:
    """Turn grouped pairs into entries; extra targets are kept in the note."""
    table: Dict[str, Entry] = {}
    for options in grouped.values():
        for pair in options:
            add_entry(table, pair.source, pair.target, pair.reference)
    return table


def collapse_chains(table: Dict[str, Entry], report: Report, name: str) -> None:
    """Rewrite A->B, B->C as A->C and drop loops so no target is also a source."""
    for key in list(table):
        entry = table.get(key)
        if entry is None:
            continue
        seen = {key}
        target = entry.target
        while nfd_key(target) in table:
            if nfd_key(target) in seen:
                report.add(f"{name}: dropped loop at {entry.source!r}")
                del table[key]
                break
            seen.add(nfd_key(target))
            nxt = table[nfd_key(target)].target
            entry.notes.append(f"via {target}")
            target = nxt
        else:
            entry.target = target
            if nfd_key(target) == key:
                del table[key]


def flag_ambiguous(table: Dict[str, Entry], valid_words: Set[str]) -> None:
    """Mark entries whose source is also a known valid word."""
    valid = {nfd_key(w) for w in valid_words}
    for entry in table.values():
        if nfd_key(strip_form(entry.source)) in valid:
            entry.ambiguous = True
            entry.notes.append("source is also a modern word or Monlam headword")


def direction_rank(pair: Pair, archaic_keys: Set[str], valid_keys: Set[str]) -> Tuple[bool, bool, bool]:
    """Rank how plausible ``source -> target`` is as the direction of a rewrite."""
    source, target = nfd_key(pair.source), nfd_key(pair.target)
    return (
        source in archaic_keys and target not in archaic_keys,
        target in valid_keys and source not in valid_keys,
        pair.curated,
    )


def resolve_reversals(
    pairs: List[Pair], archaic_keys: Set[str], valid_keys: Set[str]
) -> Tuple[List[Pair], List[Tuple[Pair, Pair]]]:
    """Drop the weaker direction of A->B / B->A; return pairs whose direction is undecided."""
    index = {(nfd_key(p.source), nfd_key(p.target)): p for p in pairs}
    kept: List[Pair] = []
    undecided: List[Tuple[Pair, Pair]] = []
    for pair in pairs:
        reverse = index.get((nfd_key(pair.target), nfd_key(pair.source)))
        if reverse is None:
            kept.append(pair)
            continue
        mine = direction_rank(pair, archaic_keys, valid_keys)
        theirs = direction_rank(reverse, archaic_keys, valid_keys)
        if mine > theirs:
            kept.append(pair)
        elif mine == theirs and nfd_key(pair.source) < nfd_key(reverse.source):
            undecided.append((pair, reverse))
    return kept, undecided


def build_archaic_and_variant(
    report: Report, archaic: Set[str], valid_words: Set[str], pairs: List[Pair]
) -> Tuple[Dict[str, Entry], Dict[str, Entry], List[Tuple[Pair, Pair]]]:
    """Split pairs by whether the source is a listed archaic form and build both tables."""
    archaic_keys = {nfd_key(w) for w in archaic}
    valid_keys = {nfd_key(w) for w in valid_words}
    pairs, undecided = resolve_reversals(pairs, archaic_keys, valid_keys)
    grouped = best_pairs(pairs)
    archaic_group = {k: v for k, v in grouped.items() if k in archaic_keys}
    variant_group = {k: v for k, v in grouped.items() if k not in archaic_keys}
    archaic_table, variant_table = to_table(archaic_group), to_table(variant_group)
    for name, table in (("archaic", archaic_table), ("variant_spelling", variant_table)):
        collapse_chains(table, report, name)
        flag_ambiguous(table, valid_words)
    for entry in archaic_table.values():
        if nfd_key(entry.target) in archaic_keys:
            entry.notes.append("target is itself listed in archaic_words.yml")
    return archaic_table, variant_table, undecided


# --------------------------------------------------------------------------- output


def write_lexicon(path: Path, table: Dict[str, Entry]) -> None:
    """Write a lexicon as a UTF-8 TSV with a header row, sorted by source."""
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle, delimiter="\t", lineterminator="\n", quoting=csv.QUOTE_NONE, escapechar="\\")
        writer.writerow(HEADER)
        for entry in sorted(table.values(), key=lambda e: e.source):
            note = "; ".join(entry.notes).replace("\t", " ").replace("\n", " ")
            writer.writerow(
                [entry.source, entry.target, str(entry.ambiguous).lower(), entry.reference, note]
            )


def add_unused_undecided(
    table: Dict[str, Entry], undecided: List[Tuple[Pair, Pair]]
) -> int:
    """Add undecided pairs whose two forms are both absent from ``table``.

    The direction is form_a -> form_b, which is arbitrary, so each added entry
    is marked ambiguous (suggested, not applied) and carries a note asking a
    reviewer to confirm it.

    Args:
        table: The variant-spelling table, updated in place.
        undecided: Pairs listed in both directions with no decided direction.

    Returns:
        The number of entries added.
    """
    used = {nfd_key(e.source) for e in table.values()} | {nfd_key(e.target) for e in table.values()}
    added = 0
    for first, second in sorted(undecided, key=lambda t: t[0].source):
        keys = {nfd_key(first.source), nfd_key(second.source)}
        if keys & used:
            continue
        entry = Entry(first.source, second.source, True, first.reference)
        entry.notes.append("direction undecided: form_a -> form_b chosen arbitrarily, needs review")
        table[nfd_key(first.source)] = entry
        used |= keys
        added += 1
    return added


def write_undecided(path: Path, undecided: List[Tuple[Pair, Pair]]) -> None:
    """Write pairs listed in both directions where nothing says which spelling is familiar."""
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle, delimiter="\t", lineterminator="\n", quoting=csv.QUOTE_NONE, escapechar="\\")
        writer.writerow(["form_a", "form_b", "reference"])
        for first, second in sorted(undecided, key=lambda t: t[0].source):
            writer.writerow([first.source, second.source, first.reference])


def write_unmapped(path: Path, archaic: Set[str], mapped: Dict[str, Entry]) -> int:
    """Write archaic forms that have no target yet; return how many there are."""
    missing = sorted(w for w in archaic if nfd_key(w) not in mapped)
    path.write_text("\n".join(missing) + "\n", encoding="utf-8")
    return len(missing)


def main() -> None:
    """Build all three lexicons and print a short summary."""
    OUT.mkdir(exist_ok=True)
    RES.mkdir(exist_ok=True)
    report = Report()
    archaic = set(read_word_list(ARCHAIC_YML))
    modern = set(read_word_list(MODERN_YML))
    monlam_pairs, headwords = read_monlam_pairs()
    pairs = monlam_pairs + read_sqlite_pairs()

    abbreviation = build_abbreviation(report)
    archaic_table, variant_table, undecided = build_archaic_and_variant(
        report, archaic, modern | headwords, pairs
    )
    flag_ambiguous(abbreviation, modern | headwords)
    added_undecided = add_unused_undecided(variant_table, undecided)

    write_lexicon(OUT / "abbreviation.tsv", abbreviation)
    write_lexicon(OUT / "archaic.tsv", archaic_table)
    write_lexicon(OUT / "variant_spelling.tsv", variant_table)
    write_undecided(RES / "variant_spelling_undecided.tsv", undecided)
    unmapped = write_unmapped(RES / "archaic_unmapped.txt", archaic, archaic_table)

    for name, table in (
        ("abbreviation", abbreviation),
        ("archaic", archaic_table),
        ("variant_spelling", variant_table),
    ):
        flagged = sum(e.ambiguous for e in table.values())
        print(f"{name}.tsv: {len(table)} entries ({flagged} ambiguous)")
    print(f"variant_spelling.tsv: {added_undecided} entries added from undecided pairs")
    print(f"variant_spelling_undecided.tsv: {len(undecided)} pairs with no familiar spelling decided")
    print(f"archaic_unmapped.txt: {unmapped} archaic forms without a target")
    print("\n".join(report.lines))


if __name__ == "__main__":
    main()
