"""The coded rules of the old-tibetan pass.

Each rule undoes one habit of Old Tibetan spelling and works on one syllable at
a time. The rules run one after another in the order of `OLD_TIBETAN_RULES`, so
a syllable with several habits (མྱྀང) takes several changes, each logged with its
own id. The words no rule can derive are in `lexicons/old_tibetan.tsv`, which
runs after them.

Apart from the two that rewrite a sign classical Tibetan does not have, a rule
only acts on a syllable that classical Tibetan cannot write, and only when the
result is one it can. That is what keeps བསྟེན, གནད and དགའ safe. Sanskrit has
syllables of its own that classical Tibetan cannot write, so most rules also keep
out of a passage in Sanskrit (`OldTibetanRule.in_sanskrit`).

The habits come from `normalize_old_tib` in botok
(utils/lenient_normalization.py, Apache License 2.0), itself based on the
tibetan-nlp project. It replaced letters wherever it found them; the guards are
new.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Collection
from dataclasses import dataclass
from functools import lru_cache

from boortho.changelog import APPLIED, SUGGESTED, RuleRef
from boortho.syllables import is_classical
from boortho.word_lists import FINAL_SA, bundled_word_list

BOTOK = "botok, normalize_old_tib"
CLASSICAL = "classical spelling"

GIGU = "ི"
REVERSED_GIGU = "ྀ"
SUBJOINED_TA = "ྟ"

# Letters and signs that only Sanskrit words are written with.
_SANSKRIT = frozenset("ྺྻྼཊཋཌཎཥཱཾཿྃྂྚྛྜྞྵྷ྄")
_ASPIRATED = str.maketrans("ཀཅཏཔཙ", "ཁཆཐཕཚ")
_UNASPIRATED = str.maketrans("ཁཆཐཕཚྑྖྠྥྪ", "ཀཅཏཔཙྐྕྟྤྩ")

_ENDING = re.compile("(འི|འོ|འིའོ|འིའི|ར|ས)$")
_OTHER_VOWELS = frozenset("ིེོཻཽུ")
_WITH_REVERSED_GIGU = re.compile("[ཀ-\u0fbc]*ྀ[ཀ-\u0fbc]*")

# A rule's rewrite: a canonical syllable in, the new spelling out, or None.
Rewrite = Callable[[str, Collection[str]], "str | None"]


@dataclass(frozen=True)
class OldTibetanRule:
    """One coded rule. `source` and `target` are an example of what it does."""

    id: str
    description: str
    source: str
    target: str
    rewrite: Rewrite
    status: str = APPLIED
    reference: str = BOTOK
    note: str = ""
    # Whether the rule may act next to a Sanskrit syllable (see `near_sanskrit`).
    in_sanskrit: bool = False
    # What the whole text must show for the rule to run at all.
    condition: Callable[[str], bool] | None = None

    @property
    def ref(self) -> RuleRef:
        """What a change-log record uses to point at this rule."""
        return RuleRef("old-tibetan", self.id)


def _is_sanskrit(syllable: str) -> bool:
    return not _SANSKRIT.isdisjoint(syllable)


def _is_one_stack(syllable: str) -> bool:
    """A single stack with at most a vowel: སྠི, but not སྠོན or བསྠ."""
    return sum("ཀ" <= char <= "ཬ" for char in syllable) == 1


def _readable(syllable: str) -> bool:
    """Classical, or made so by one of the rules that run later."""
    return is_classical(syllable) or any(
        rewrite(syllable, bundled_word_list(FINAL_SA)) for rewrite in _LATER
    )


# Signs


def _reversed_gigu(syllable: str) -> str | None:
    if syllable.find(REVERSED_GIGU) < 1 or syllable.count(REVERSED_GIGU) > 1:
        return None
    if _is_sanskrit(syllable):
        return None
    if syllable[syllable.index(REVERSED_GIGU) - 1] in _OTHER_VOWELS:
        return None  # two vowel signs on one letter: ཨྠིྀ
    return syllable.replace(REVERSED_GIGU, GIGU)


def _may_be_vocalic(syllable: str) -> bool:
    """Whether ྀ may be the Sanskrit vowel r or l here (ཀྲྀ, རྀ), rather than i.

    Sanskrit words are written with Tibetan endings too: རྀའི, ཀྲྀད, བྲྀང."""
    at = syllable.index(REVERSED_GIGU)
    stem = syllable[: at + 1]
    ending = syllable[at + 1 :]
    return syllable[at - 1] in "ྲླརལ" and (
        syllable[0] == "ཧ"
        or (_is_one_stack(stem) and ending in ("", "འི", "འོ", "ང", "ད", "ཏ"))
    )


def _writes_i_reversed(text: str) -> bool:
    """Whether `text` has a ྀ that can only be an i."""
    return any(
        _gigu(syllable, ()) is not None
        for syllable in _WITH_REVERSED_GIGU.findall(text)
    )


def _gigu(syllable: str, _: Collection[str]) -> str | None:
    result = _reversed_gigu(syllable)
    if result is None or _may_be_vocalic(syllable):
        return None
    after_r_or_l = syllable[syllable.index(REVERSED_GIGU) - 1] in "ྲླརལ"
    return result if is_classical(result) or not after_r_or_l else None


def _gigu_vocalic(syllable: str, _: Collection[str]) -> str | None:
    result = _reversed_gigu(syllable)
    if result is None or not _may_be_vocalic(syllable):
        return None
    return result if is_classical(result) else None


def _mya(syllable: str, _: Collection[str]) -> str | None:
    result = syllable.replace("མྱི", "མི").replace("མྱེ", "མེ")
    return result if result != syllable else None


# Aspiration


def _pya(syllable: str, _: Collection[str]) -> str | None:
    if syllable == "པྱ":  # in Sanskrit, and in lists of letters
        return None
    result = "ཕ" + syllable[1:]
    return result if syllable.startswith("པྱ") and _readable(result) else None


def _aspiration_prefix(syllable: str, _: Collection[str]) -> str | None:
    if len(syllable) < 2 or syllable[0] not in "མའདགབ" or _readable(syllable):
        return None
    letters = _ASPIRATED if syllable[0] in "མའ" else _UNASPIRATED
    result = syllable[0] + syllable[1].translate(letters) + syllable[2:]
    return result if result != syllable and _readable(result) else None


def _aspiration_stack(syllable: str) -> str | None:
    at = next((i for i, char in enumerate(syllable) if char in "ྑྖྠྥྪ"), 0)
    if at == 0 or syllable[at - 1] not in "སརལ" or _readable(syllable):
        return None
    result = syllable[:at] + syllable[at].translate(_UNASPIRATED) + syllable[at + 1 :]
    return result if _readable(result) else None


def _may_be_sanskrit_stack(syllable: str) -> bool:
    """སྠ, and the same with a Tibetan ending: སྠའི, སྠིར."""
    return _is_one_stack(_ENDING.sub("", syllable)) and syllable[0] in "སར"


def _aspiration_super(syllable: str, _: Collection[str]) -> str | None:
    return None if _may_be_sanskrit_stack(syllable) else _aspiration_stack(syllable)


def _aspiration_bare(syllable: str, _: Collection[str]) -> str | None:
    return _aspiration_stack(syllable) if _may_be_sanskrit_stack(syllable) else None


# Endings


def _da_drag(syllable: str, _: Collection[str]) -> str | None:
    # ཧྥ writes the f of a loanword: ཧྥོརད (Ford).
    if syllable[-2:] not in ("ནད", "རད", "ལད") or is_classical(syllable):
        return None
    if syllable.startswith("ཧྥ"):
        return None
    return syllable[:-1] if is_classical(syllable[:-1]) else None


def _final_a(syllable: str, _: Collection[str]) -> str | None:
    if not syllable.endswith("འ") or is_classical(syllable):
        return None
    return syllable[:-1] if is_classical(syllable[:-1]) else None


# Merged syllables


def _split_ste(syllable: str, final_sa: Collection[str]) -> str | None:
    word = syllable.removesuffix("སྟེ")
    if word == syllable or len(word) < 2 or is_classical(syllable):
        return None
    if word + "ས" in final_sa:
        return f"{word}ས་ཏེ"
    return f"{word}་སྟེ" if is_classical(word) else None


def _split_te(syllable: str, _: Collection[str]) -> str | None:
    if syllable[-2:] not in ("ྟེ", "ྟོ", "ཏེ", "ཏོ") or syllable.startswith("ཨ"):
        return None
    word = syllable[:-2]
    # A stacked ས is left to the rule for སྟེ.
    before = "ནརལ" if syllable[-2] == SUBJOINED_TA else "ནརལས"
    if len(word) < 2 or word[-1] not in before or is_classical(syllable):
        return None
    # མནྟེ and མརྟེ are Sanskrit: two bare letters, then a stack.
    if syllable[-2] == SUBJOINED_TA and len(word) == 2 and word[-1] in "ནར":
        return None
    return f"{word}་ཏ{syllable[-1]}" if is_classical(word) else None


def _split_after(syllable: str, letters: str, tail: str, shortest: int) -> str | None:
    """Split `syllable` = X + `tail`, where the letter both syllables share (the
    end of X and the start of the particle) is one of `letters`."""
    if not syllable.endswith(tail) or is_classical(syllable):
        return None
    word = syllable.removesuffix(tail)
    if len(word) < shortest or word[-1] not in letters or not is_classical(word):
        return None
    return f"{word}་{word[-1]}{tail}"


def _split_gi(syllable: str, _: Collection[str]) -> str | None:
    return _split_after(syllable, "ག", "ི", 2) or _split_after(syllable, "ག", "ིས", 2)


def _split_su(syllable: str, _: Collection[str]) -> str | None:
    return _split_after(syllable, "ས", "ུ", 3)


def _split_o(syllable: str, _: Collection[str]) -> str | None:
    # སོམོ, རོརོ and ཇོམོ are two open syllables written together, not སོམ་མོ.
    if len(syllable) == 4 and syllable[1] == "ོ":
        return None
    return _split_after(syllable, "གངདནབམརལས", "ོ", 3)


_LATER: tuple[Rewrite, ...] = (
    _da_drag,
    _final_a,
    _split_ste,
    _split_te,
    _split_gi,
    _split_su,
    _split_o,
)

# The rules, in the order they run. Ids are persistent: never change one.
OLD_TIBETAN_RULES = (
    OldTibetanRule(
        "OLD-GIGU-VOCALIC",
        "reversed gigu after a lone ར or ལ, or a lone stack with one: ྀ → ི",
        "རྀ",
        "རི",
        _gigu_vocalic,
        status=SUGGESTED,
        reference="",
        note="It may be the Sanskrit vowel r or l, as in ཀྲྀ་ཏ. Only in a text that "
        "has a ྀ which can only be an i.",
        condition=_writes_i_reversed,
    ),
    OldTibetanRule(
        "OLD-GIGU",
        "reversed gigu ྀ → ི",
        "པའྀ",
        "པའི",
        _gigu,
        note="Not in a syllable with Sanskrit letters.",
    ),
    OldTibetanRule("OLD-MYA", "མྱ before ི or ེ → མ", "མྱི", "མི", _mya),
    OldTibetanRule(
        "OLD-PYA",
        "པྱ at the start of a syllable → ཕྱ",
        "པྱག",
        "ཕྱག",
        _pya,
        note="དཔྱིད is classical and stays.",
    ),
    OldTibetanRule(
        "OLD-ASP-PREFIX",
        "aspirated letter after མ or འ, unaspirated after ད, ག or བ",
        "འཙལ",
        "འཚལ",
        _aspiration_prefix,
    ),
    OldTibetanRule(
        "OLD-ASP-SUPER",
        "unaspirated letter under ས, ར or ལ",
        "སྠོན",
        "སྟོན",
        _aspiration_super,
    ),
    OldTibetanRule(
        "OLD-ASP-BARE",
        "unaspirated letter under ས or ར, in a syllable that is only that stack",
        "སྠེ",
        "སྟེ",
        _aspiration_bare,
        status=SUGGESTED,
        reference="",
        note="It may be Sanskrit, as in སྠ་བི་ར.",
    ),
    OldTibetanRule(
        "OLD-DADRAG",
        "drop the second suffix ད after ན, ར or ལ",
        "གྱུརད",
        "གྱུར",
        _da_drag,
        in_sanskrit=True,
        reference=CLASSICAL,
    ),
    OldTibetanRule(
        "OLD-FINAL-A",
        "drop a final འ that nothing calls for",
        "པའ",
        "པ",
        _final_a,
        reference=CLASSICAL,
        note="དགའ and མཁའ need theirs and keep it.",
        in_sanskrit=True,
    ),
    OldTibetanRule(
        "OLD-SPLIT-STE",
        "merged སྟེ: ས་ཏེ after a form that ends in ས, སྟེ after any other",
        "དྲངསྟེ",
        "དྲངས་ཏེ",
        _split_ste,
        note="The word list `final-sa` says which forms end in ས.",
    ),
    OldTibetanRule(
        "OLD-SPLIT-TE",
        "merged ཏེ or ཏོ after ན, ར, ལ or ས",
        "གཅལྟོ",
        "གཅལ་ཏོ",
        _split_te,
    ),
    OldTibetanRule(
        "OLD-SPLIT-GI",
        "merged གི or གིས",
        "སྟགི",
        "སྟག་གི",
        _split_gi,
        in_sanskrit=True,
    ),
    OldTibetanRule(
        "OLD-SPLIT-SU",
        "merged སུ",
        "དུསུ",
        "དུས་སུ",
        _split_su,
        in_sanskrit=True,
    ),
    OldTibetanRule(
        "OLD-SPLIT-O",
        "merged final particle",
        "བཀུམོ",
        "བཀུམ་མོ",
        _split_o,
        in_sanskrit=True,
    ),
)


@lru_cache(maxsize=100_000)
def rewritten(
    rule: OldTibetanRule, syllable: str, final_sa: frozenset[str]
) -> str | None:
    """What `rule` makes of a canonical `syllable`, or None if it does not apply."""
    return rule.rewrite(syllable, final_sa)
