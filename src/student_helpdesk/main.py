"""The entry point: `uv run fastapi dev` imports `app` from here."""

from student_helpdesk.api.factory import create_app

app = create_app()
