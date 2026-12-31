"""Write `src/boortho/data/verb_forms.tsv`: the verb forms each construction takes.

Usage, on a machine with some processors::

    pip install pyewts pyarrow
    python scripts/build_verb_forms.py verbinator.xml CORPUS
    python scripts/build_verb_forms.py verbinator.xml CORPUS --check samples.json

`verbinator.xml` is Nathan Hill's lexicon of Tibetan verbs, which gives the forms
found in nine dictionaries: https://github.com/eroux/tibetan-verbs-database (CC0).
CORPUS is a parquet file with a `text` column, or a directory of .txt files, one text
in each. The published table was made with BoCorpus.

A row says that in one construction, a form is to be replaced by another. It takes:

- a form that the dictionaries do not give for a tense of this construction;
- another form of the same verb, at most two letters away, that they do give;
- a corpus where the second is in this construction at least 20 times, and 5 times
  more often than the first.

`--check` writes no table. It makes one from half of the texts, says how often the
other half departs from it, and writes some of these places to a file, to be read.
"""

from __future__ import annotations

import argparse
import json
import random
import re
from collections import Counter, defaultdict
from collections.abc import Iterator
from functools import partial
from multiprocessing import Pool
from pathlib import Path
from xml.etree import ElementTree

from boortho import grammar
from boortho.canonical import canonicalize
from boortho.grammar import FUTURE, IMPERATIVE, PAST, PRESENT, VERB_RULES
from boortho.parallels import _edits

TARGET = Path(__file__).parents[1] / "src/boortho/data/verb_forms.tsv"
DICTIONARIES = "KYT KYN TD LZ CD ND DK DS TC".split()
TENSES = {"pres": PRESENT, "past": PAST, "fut": FUTURE, "imp": IMPERATIVE}
SEEN = 20  # times the right form must be in the construction
RATIO = 5  # and how many times more than the written one
KNOWN = 4  # mentions in dictionaries that a form needs
SHARE = 0.15  # of a form's best tense: under it, another tense is not a real one

# Often nouns, or other words, where a verb would be: རྟེན་ནས, སེམས་པར་བྱེད.
NOT_ONLY_VERBS = frozenset(
    "རྟེན གསུང གོས རྟག རེས རྗེས གྲངས རྟགས རྒྱ ཐོག སེམས ལོས མཛོད འཁོར གཡོགས ཟུང རྩི ལྟས "
    "འགོ ཆད སྐུ ཆུ ཟླ རྩོལ ཁྲིད སྒྲོན འཚལ ལས ན ས ཁ ཚེ བུ མ ང ཡོ མདོ ནས ལན མན".split()
)
# Rows that proofreaders rejected.
REJECTED = {("GRA-GSOL", "སྐྱེད"), ("GRA-GSOL", "བསྐྱེད")}

OTHER_PARTICLE = {"ལ": "ལས", "ལས": "ལ", "གྱིས": "གྱི"}

Forms = dict[str, dict[str, int]]  # form -> tense -> number of dictionaries
Counts = Counter[tuple[str, str]]  # (rule, form) -> times


def verbs(path: str) -> Iterator[tuple[Forms, bool]]:
    """The forms of each verb of the lexicon, and whether the verb has an agent."""
    import pyewts

    converter = pyewts.pyewts()
    for entry in ElementTree.parse(path).getroot():
        found: dict[str, dict[str, set[str]]] = defaultdict(lambda: defaultdict(set))
        for tag, tense in TENSES.items():
            for node in entry.findall(tag):
                form = None
                for child in node:
                    text = child.text or ""
                    if child.tag == "orth":
                        wylie = re.sub(r"\s+[pb]a$", "", text.strip())
                        good = re.fullmatch(r"[a-zA-Z'.]+", wylie)
                        form = good and converter.toUnicode(wylie).strip("་")
                    elif child.tag == "ref" and form:
                        found[canonicalize(form)][tense].update(
                            d for d in DICTIONARIES if re.search(rf"\b{d}\b", text)
                        )
        forms = {
            form: {tense: len(refs) for tense, refs in tenses.items() if refs}
            for form, tenses in found.items()
        }
        agent = any(
            (label.text or "").strip(" :") == "Transitive"
            for label in entry.findall("transitivity/label")
        )
        yield {form: tenses for form, tenses in forms.items() if tenses}, agent


class Lexicon:
    """What the dictionaries say of the forms, all verbs taken together."""

    def __init__(self, path: str) -> None:
        self.tenses: dict[str, Counter[str]] = defaultdict(Counter)
        self.others: dict[str, dict[str, set[str]]] = defaultdict(dict)
        self.with_agent: set[str] = set()  # the past forms of verbs with an agent
        for forms, agent in verbs(path):
            for form, tenses in forms.items():
                self.tenses[form].update(tenses)
                if agent and tenses.get(PAST, 0) >= 2:
                    self.with_agent.add(form)
                for other in forms:
                    if other != form and _edits(form, other) <= 2:
                        sure = {t for t, n in forms[other].items() if n >= 2}
                        self.others[form].setdefault(other, set()).update(sure)

    def allows(self, form: str, tenses: tuple[str, ...]) -> bool:
        best = max(self.tenses[form].values())
        return any(self.tenses[form][t] >= max(2, SHARE * best) for t in tenses)

    def table(self, counts: Counts) -> dict[tuple[str, str], tuple[str, int, int]]:
        """(rule, form) -> the right form, and how often the corpus has each."""
        rows = {}
        for rule in VERB_RULES:
            for form, others in self.others.items():
                if (
                    form in NOT_ONLY_VERBS
                    or (rule.id, form) in REJECTED
                    or self.tenses[form].total() < KNOWN
                    or self.allows(form, rule.tenses)
                    or (rule.id == "GRA-GYUR" and form in self.with_agent)
                ):
                    continue
                right = [
                    (counts[rule.id, other], other)
                    for other, sure in others.items()
                    if any(self.tenses[other][t] >= KNOWN for t in sure & {*rule.tenses})
                ]
                times, best = max(right, default=(0, ""))
                if times >= max(SEEN, RATIO * counts[rule.id, form]):
                    rows[rule.id, form] = best, counts[rule.id, form], times
        return rows


def texts(path: Path) -> Iterator[tuple[int, str]]:
    if path.is_dir():
        for i, file in enumerate(sorted(path.rglob("*.txt"))):
            yield i, file.read_text(encoding="utf-8")
        return
    import pyarrow.parquet as pq

    i = 0
    for batch in pq.ParquetFile(path).iter_batches(batch_size=4, columns=["text"]):
        for text in batch.column(0).to_pylist():
            yield i, text or ""
            i += 1


def count(forms: frozenset[str], item: tuple[int, str]) -> tuple[int, Counts, int]:
    i, text = item
    words = [w for w, _, _ in grammar.syllables_and_shads(canonicalize(text))]
    found: Counts = Counter()
    for j, word in enumerate(words):
        if word in forms:
            for rule in grammar.verb_rules(*grammar.around(words, j)):
                found[rule, word] += 1
        if word in OTHER_PARTICLE:  # would the other one be wrong here?
            around = grammar.around(words, j)
            asked = grammar.particle_rule(OTHER_PARTICLE[word], *around)
            if asked and asked[1] == word:
                found[asked] += 1
    return i, found, len(words)


def depart(
    rows: dict[tuple[str, str], str], item: tuple[int, str]
) -> list[tuple[str, str]]:
    """The places of a text that a rule objects to: its id, and some context."""
    if item[0] % 2 == 0:
        return []
    words = [w for w, _, _ in grammar.syllables_and_shads(canonicalize(item[1]))]
    written = {form for _, form in rows}
    found = []
    for j, word in enumerate(words):
        before, after = grammar.around(words, j)
        hits = [
            (rule, rows[rule, word])
            for rule in (grammar.verb_rules(before, after) if word in written else ())
            if (rule, word) in rows
        ]
        asked = grammar.particle_rule(word, before, after)
        for rule, right in [*hits, *([asked] if asked else [])]:
            left, rest = "་".join(words[max(0, j - 9) : j]), "་".join(words[j + 1 : j + 8])
            found.append((rule, f"{left}【{word} > {right}】{rest}"))
    return found


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("verbinator")
    parser.add_argument("corpus", type=Path)
    parser.add_argument("--check", type=Path, metavar="SAMPLES")
    parser.add_argument("-j", "--processes", type=int, default=8)
    args = parser.parse_args()
    lexicon = Lexicon(args.verbinator)
    halves: tuple[Counts, Counts] = Counter(), Counter()
    sizes = [0, 0]
    with Pool(args.processes) as pool:
        job = partial(count, frozenset(lexicon.tenses))
        for i, found, size in pool.imap_unordered(job, texts(args.corpus)):
            halves[i % 2].update(found)
            sizes[i % 2] += size
        if args.check is None:
            write(lexicon.table(halves[0] + halves[1]))
            return
        rows = {k: right for k, (right, *_) in lexicon.table(halves[0]).items()}
        samples = defaultdict(list)
        for found in pool.imap_unordered(partial(depart, rows), texts(args.corpus)):
            for rule, context in found:
                samples[rule].append(context)
    print("rule\tdeparts\tfollows\tshare\tper million syllables")
    for rule in grammar.GRAMMAR_RULES:
        right = {r for (name, _), r in rows.items() if name == rule.id}
        if not rule.tenses:
            right = {form for name, form in halves[1] if name == rule.id}
        follows = sum(halves[1][rule.id, form] for form in right)
        departs = len(samples[rule.id])
        share = f"{departs / (departs + follows):.1%}" if follows else "-"
        rate = departs * 1e6 / sizes[1]
        print(f"{rule.id}\t{departs}\t{follows or '-'}\t{share}\t{rate:.1f}")
    random.seed(1)
    some = {rule: random.sample(x, min(40, len(x))) for rule, x in samples.items()}
    args.check.write_text(json.dumps(some, ensure_ascii=False, indent=1), "utf-8")


def write(rows: dict[tuple[str, str], tuple[str, int, int]]) -> None:
    lines = [
        "# The form of a verb that a construction takes, for the forms it does not take.",
        "# Made by scripts/build_verb_forms.py from Nathan Hill's verbinator (CC0).",
        "# rule\twritten\tright\ttimes the corpus has the first there, and the second",
    ]
    for (rule, form), (right, wrong_times, times) in sorted(rows.items()):
        lines.append(f"{rule}\t{form}\t{right}\t{wrong_times}\t{times}")
    TARGET.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"{len(rows)} rows in {TARGET}")


if __name__ == "__main__":
    main()
