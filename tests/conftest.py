import pytest
from fastapi.testclient import TestClient

from student_helpdesk.api.factory import create_app
from student_helpdesk.core.config import Settings
from student_helpdesk.providers.llm import LLMError, LLMReply


class FakeLLM:
    """Stands in for the real model: no key, no network, the same shape."""

    def __init__(self):
        self.calls: list[list[dict]] = []
        self.fail = False

    def chat(self, messages):
        self.calls.append(messages)
        if self.fail:
            raise LLMError("The assistant is not available right now. Please try again later.")
        return LLMReply(text="  Fake answer.  ", tokens_in=10, tokens_out=3)


@pytest.fixture
def settings(tmp_path):
    return Settings(
        _env_file=None,
        LLM_BASE_URL="http://fake/v1",
        LLM_API_KEY="k",
        LLM_MODEL="fake",
        UPLOAD_DIR=tmp_path / "uploads",
        MAX_UPLOAD_MB=1,
    )


@pytest.fixture
def llm():
    return FakeLLM()


@pytest.fixture
def client(settings, llm):
    with TestClient(
        create_app(settings, llm), raise_server_exceptions=False
    ) as test_client:  # `with` runs the lifespan
        yield test_client
