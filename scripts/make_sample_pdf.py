"""
Regenerate the sample PDF used by the tests and the README examples.

    uv run python scripts/make_sample_pdf.py

Writes data/handbook/scholarships.pdf (two pages of plain English text).
"""

from pathlib import Path

import pymupdf

OUTPUT = Path(__file__).resolve().parents[1] / "data" / "handbook" / "scholarships.pdf"

PAGES = [
    (
        "SCHOLARSHIPS AND FINANCIAL AID",
        "Delta University offers three kinds of financial support.\n\n"
        "Merit scholarship: students with a GPA of 3.7 or higher receive a 25% reduction in "
        "tuition for the next semester. The reduction is reviewed every semester.\n\n"
        "Need-based aid: families with a monthly income below 8,000 EGP may apply for a "
        "reduction of up to 40%. The application needs the income certificate and the national "
        "IDs of both parents. Applications close at the end of week 2 of each semester.\n\n"
        "Siblings discount: when two siblings study at the university at the same time, each "
        "receives a 10% reduction.",
    ),
    (
        "HOW TO APPLY",
        "Apply at the Student Affairs office, building B, room 105, from 9 AM to 2 PM. Results "
        "are announced within 10 working days. A student who receives aid must keep a GPA of at "
        "least 2.5, otherwise the aid stops in the next semester.\n\n"
        "Contact: studentaffairs@delta-uni.example",
    ),
]


def main() -> None:
    document = pymupdf.open()
    for title, body in PAGES:
        page = document.new_page()
        page.insert_text((72, 90), title, fontsize=16)
        page.insert_textbox(pymupdf.Rect(72, 110, 520, 700), body, fontsize=11)
    document.save(OUTPUT)
    print(f"wrote {OUTPUT}")


if __name__ == "__main__":
    main()
