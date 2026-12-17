"""Cut long text into overlapping pieces that fit in a prompt."""

BREAKS = ["\n\n", "\n", ". ", "? ", "! ", "؟ ", "، ", " "]  # where we prefer to cut, best first


def chunk_text(text: str, size: int, overlap: int) -> list[str]:
    """Pieces of at most `size` characters; each repeats ~`overlap` characters of the one before."""
    if overlap >= size:
        raise ValueError("overlap must be smaller than size")
    text = text.strip()
    pieces, start = [], 0
    while start < len(text):
        end = min(start + size, len(text))
        if end < len(text):
            end = _best_break(text, start, end)
        piece = text[start:end].strip()
        if piece:
            pieces.append(piece)
        if end >= len(text):
            break
        next_start = max(end - overlap, start + 1)
        if overlap:  # move forward to a word start, so no piece begins mid-word
            space = text.find(" ", next_start, end)
            if space != -1:
                next_start = space + 1
        start = next_start
    return pieces


def _best_break(text: str, start: int, end: int) -> int:
    earliest = start + (end - start) // 2  # never cut in the first half: no tiny pieces
    for mark in BREAKS:
        position = text.rfind(mark, earliest, end)
        if position != -1:
            return position + len(mark)
    return end
