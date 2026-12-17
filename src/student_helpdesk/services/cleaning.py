"""Clean extracted text without changing what it says."""

import re
import unicodedata

# Characters we delete outright, listed as code points (no regex ranges to get wrong)
_INVISIBLE = [
    0x00AD,  # soft hyphen
    *range(0x200B, 0x2010),  # zero-width characters and left/right direction marks
    *range(0x202A, 0x202F),  # embedding and override direction controls
    *range(0x2066, 0x206A),  # isolate direction controls
    0xFEFF,  # byte order mark
]
_CONTROL = [
    *range(0x00, 0x09),  # control characters, except tab (09), new line (0A) and return (0D)
    0x0B,
    0x0C,
    *range(0x0E, 0x20),
    0x7F,
]
REMOVE = dict.fromkeys([*_INVISIBLE, *_CONTROL])  # {code point: None} is what str.translate wants
TATWEEL = "\u0640"  # the Arabic stretching line: كـــشف means the same as كشف
ARABIC_WORD = re.compile(r"[\u0600-\u06ff]+")


def clean_text(text: str) -> str:
    text = unicodedata.normalize("NFKC", text)  # Arabic presentation forms become normal letters
    text = text.translate(REMOVE).replace(TATWEEL, "")
    text = text.replace("\r\n", "\n").replace("\t", " ").replace("\u00a0", " ")
    lines = [re.sub(r" {2,}", " ", line).strip() for line in text.split("\n")]
    return re.sub(
        r"\n{3,}", "\n\n", "\n".join(lines)
    ).strip()  # keep paragraph breaks: the chunker uses them


def looks_broken(text: str) -> bool:
    """Arabic words split into single letters mean the PDF's text came out broken."""
    words = ARABIC_WORD.findall(text)
    if len(words) < 20:
        return False
    return sum(1 for w in words if len(w) == 1) / len(words) > 0.2
