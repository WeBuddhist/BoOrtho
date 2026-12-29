"""Write docs/rules.md from the rules themselves, so the two cannot disagree.

Run from the repository root, with the package installed::

    python scripts/build_rule_docs.py
"""

from __future__ import annotations

from pathlib import Path

from boortho import PASSES, RETIRED, SUGGESTION, rules
from boortho.lexicon import bundled_lexicon_file

PATH = Path(__file__).resolve().parent.parent / "docs" / "rules.md"
LEXICONS = "../src/boortho/lexicons"

INTRO = """\
# Rules

<!-- Written by scripts/build_rule_docs.py. Do not edit. -->

Every change BoOrtho makes or suggests comes from one rule, and every rule has
a persistent id. `record.rule_id` in the change log gives the id;
`boortho explain ID` or this page says what it means.

- An id always means the same rule. It stays when the rule's target is
  corrected, and it is never given to another rule.
- A removed rule is listed as retired, with the reason.
- `ABB-0001` is an entry of a lexicon. `PAR-GEN-KYI` is any other rule.
- A rule is either **active** (applied) or a **suggestion** (reported in the
  change log, the text left as it is).
- Any rule can be switched off: `normalize(text, disable=["PAR-GEN-KYI"])`.

## The passes, in the order they run
"""


def _cell(text: str) -> str:
    return text.replace("|", "\\|")


def _table(header: tuple[str, ...], rows: list[tuple[str, ...]]) -> str:
    lines = [header, tuple("---" for _ in header), *rows]
    return "\n".join("| " + " | ".join(map(_cell, line)) + " |" for line in lines)


def render() -> str:
    """The page's text."""
    parts = [
        INTRO,
        _table(
            ("", "Pass", "What it does", "Why it runs there", "By default"),
            [
                (
                    str(i),
                    f"`{spec.name}`",
                    spec.summary,
                    spec.why_here,
                    "yes" if spec.default else "no",
                )
                for i, spec in enumerate(PASSES, start=1)
            ],
        ),
    ]
    for spec in PASSES:
        found = rules(spec.name, retired=True)
        entries = [r for r in found if r.id[4:].isdigit()]
        coded = [r for r in found if r not in entries]
        parts.append(f"\n## `{spec.name}`\n\n{spec.summary}")
        if coded:
            parts.append(
                "\n"
                + _table(
                    ("Id", "Rule", "Example", "Status", "Source", "Note"),
                    [
                        (
                            f"`{r.id}`",
                            r.description,
                            f"{r.source} → {r.target}",
                            r.status,
                            r.reference,
                            r.note,
                        )
                        for r in coded
                    ],
                )
            )
        if spec.has_lexicon:
            current = [r for r in entries if r.status != RETIRED]
            suggested = sum(r.status == SUGGESTION for r in current)
            name = bundled_lexicon_file(spec.name).name
            parts.append(
                f"\nLexicon: [`{name}`]({LEXICONS}/{name}), {len(current)} entries, "
                f"{suggested} of them only suggestions. The file gives each entry's "
                "id, forms, source and notes, and how often BoCorpus writes the two "
                "forms (see [the corpus page](corpus.md))."
            )
        retired = [r for r in entries if r.status == RETIRED]
        if retired:
            parts.append(
                "\nRetired:\n\n"
                + _table(
                    ("Id", "Rule", "Why"),
                    [(f"`{r.id}`", r.description, r.note) for r in retired],
                )
            )
    return "\n".join(parts) + "\n"


if __name__ == "__main__":
    PATH.write_text(render(), encoding="utf-8")
    print(f"wrote {PATH}")
