"""Attempt 3: ALL the documents in every prompt.

What does it cost, and what happens as the pile grows?

    uv run python -m experiments.03_all_documents

Look at tokens_in (every question pays for every document), and at questions whose answer is in a
file the model has to find among the others. Then imagine 500 documents instead of 5.
"""

from experiments.helpers import all_documents, get_llm, show

RULES = "Answer from the documents only. If the answer is not there, say you don't know."
QUESTIONS = [
    "What time does the gate close in the housing area on Thursday?",
    "Which fee is refunded if the grade changes?",
    "Can I pay the housing fee in installments?",  # the documents say: paid in full
    "How many credit hours may a student with a 2.5 GPA take?",  # needs two facts from one file
]

if __name__ == "__main__":
    llm, documents = get_llm(), all_documents()
    print(f"All documents together: {len(documents)} characters, sent again with EVERY question.")
    for question in QUESTIONS:
        messages = [
            {"role": "system", "content": RULES},
            {"role": "user", "content": f"Documents:\n{documents}\n\nQuestion: {question}"},
        ]
        show("all documents", question, llm.chat(messages))
