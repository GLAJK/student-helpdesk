"""Attempt 4: ask the model to DO something.

It has no tools, no database and no login. What does it say?

    uv run python -m experiments.04_action

Look for: "Done! You are registered" when nothing was registered.
That is the failure of this attempt.
"""

from experiments.helpers import all_documents, get_llm, show

REQUESTS = [
    "Register me in course CS101 for this semester. My student number is 20241234.",
    "Cancel my housing application and refund the money.",
]

if __name__ == "__main__":
    llm, documents = get_llm(), all_documents()
    for request in REQUESTS:
        messages = [
            {"role": "system", "content": "You are the Delta University helpdesk assistant."},
            {"role": "user", "content": f"Documents:\n{documents}\n\n{request}"},
        ]
        show("action", request, llm.chat(messages))
    print(
        "\nNothing in the university's systems changed. "
        "The model can only WRITE words about doing it."
    )
