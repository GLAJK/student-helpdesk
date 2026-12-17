import pytest
from pydantic import ValidationError

from student_helpdesk.core.config import Settings


def test_missing_llm_settings_stop_at_startup():
    with pytest.raises(ValidationError) as error:
        Settings(_env_file=None)
    names = {e["loc"][0] for e in error.value.errors()}
    assert {"LLM_BASE_URL", "LLM_API_KEY", "LLM_MODEL"} <= names


def test_overlap_must_be_smaller_than_half_the_chunk():
    with pytest.raises(ValidationError):
        Settings(
            _env_file=None,
            LLM_BASE_URL="x",
            LLM_API_KEY="k",
            LLM_MODEL="m",
            CHUNK_SIZE=800,
            CHUNK_OVERLAP=400,
        )


def test_secret_never_printed():
    s = Settings(_env_file=None, LLM_BASE_URL="x", LLM_API_KEY="super-secret", LLM_MODEL="m")
    assert "super-secret" not in repr(s) and "super-secret" not in str(s)


def test_version_comes_from_the_package():
    from student_helpdesk import __version__

    s = Settings(_env_file=None, LLM_BASE_URL="x", LLM_API_KEY="k", LLM_MODEL="m")
    assert __version__ == s.APP_VERSION
