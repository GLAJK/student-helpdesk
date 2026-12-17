"""Attempt 2: ONE document in the prompt.

Does it answer from it, and does it admit what the document lacks?

uv run python -m experiments.02_one_document
"""

from experiments.helpers import get_llm, read, show

RULES = "Answer from the document only."
QUESTIONS = [
    "When is the last day to drop a course without a W?",  # in the document
    "What is the tuition per credit hour for Business?",  # in the document
    "What are the library opening hours?",  # NOT in this document
]

if __name__ == "__main__":
    llm, document = get_llm(), read("registration_and_fees.md")
    for question in QUESTIONS:
        messages = [
            {"role": "system", "content": RULES},
            {"role": "user", "content": f"Document:\n{document}\n\nQuestion: {question}"},
        ]
        show("one document", question, llm.chat(messages))
