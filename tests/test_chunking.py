from itertools import pairwise

from student_helpdesk.services.chunking import chunk_text
from student_helpdesk.services.cleaning import clean_text, looks_broken

TEXT = " ".join(f"Sentence number {i} is here." for i in range(200))


def test_no_chunk_is_bigger_than_size():
    assert all(len(c) <= 800 for c in chunk_text(TEXT, 800, 120))


def test_chunks_overlap_and_nothing_is_lost():
    chunks = chunk_text(TEXT, 800, 120)
    assert len(chunks) > 1
    for before, after in pairwise(chunks):
        assert after[:30] in before  # each chunk starts with text the previous one ended with
    assert "Sentence number 199" in chunks[-1]


def test_short_text_is_one_chunk():
    assert chunk_text("hello world", 800, 120) == ["hello world"]


def test_cleaning_arabic_and_invisible_characters():
    assert clean_text("كـــشف\u200b  الجلدية\x00") == "كشف الجلدية"
    assert clean_text("a\n\n\n\nb") == "a\n\nb"


def test_broken_arabic_is_detected():
    assert looks_broken("ا ل خ د م ا ت " * 10)
    assert not looks_broken("الخدمات متاحة يوميا " * 10)


def test_cleaning_removes_control_and_invisible_characters_but_keeps_layout():
    dirty = "a\x07b\x7fc\u00add\u200be\ufeff\tf\r\ng\n\nh\x0bi\x0cj"
    assert clean_text(dirty) == "abcde f\ng\n\nhij"
