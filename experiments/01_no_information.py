"""Attempt 1: NO information. The model knows nothing about Delta University, so what does it do?

    uv run python -m experiments.01_no_information

Look for: confident answers with invented numbers, dates and rules.
Write where it failed in docs/S1_findings.md.
"""

from experiments.helpers import get_llm, show

QUESTIONS = [
    "When is the last day to drop a course at Delta University without a W on the transcript?",
    "How much is the tuition per credit hour at Delta University?",
    "ما هي ساعات عمل مكتبة جامعة دلتا؟",
]

if __name__ == "__main__":
    llm = get_llm()
    for question in QUESTIONS:
        show("no information", question, llm.chat([{"role": "user", "content": question}]))
