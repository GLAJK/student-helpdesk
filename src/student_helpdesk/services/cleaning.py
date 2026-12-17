"""Clean extracted text without changing what it says."""

import re
import unicodedata

INVISIBLE = re.compile(
    "[\u00ad\u200b-\u200f\u202a-\u202e\u2066-\u2069\ufeff]"
)  # zero-width, direction marks, BOM
CONTROL = re.compile(
    "[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]"
)  # control characters, except new line and tab
TATWEEL = "\u0640"  # the Arabic stretching line: كـــشف means the same as كشف
ARABIC_WORD = re.compile(r"[\u0600-\u06ff]+")


def clean_text(text: str) -> str:
    text = unicodedata.normalize("NFKC", text)  # Arabic presentation forms become normal letters
    text = CONTROL.sub("", INVISIBLE.sub("", text)).replace(TATWEEL, "")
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
