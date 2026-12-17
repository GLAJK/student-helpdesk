import sys
from contextlib import asynccontextmanager

from fastapi import FastAPI
from pydantic import ValidationError

from student_helpdesk.api.errors import add_error_handlers
from student_helpdesk.api.limits import BodySizeLimit
from student_helpdesk.api.routes import ask, documents, health
from student_helpdesk.container import build_components
from student_helpdesk.core.config import Settings, format_config_error, get_settings
from student_helpdesk.core.logging import get_logger, setup_logging
from student_helpdesk.providers.llm import LLMProvider

logger = get_logger(__name__)


def build_lifespan(llm_override: LLMProvider | None):
    @asynccontextmanager
    async def lifespan(app: FastAPI):
        """Runs once at start (before yield) and once at stop (after)."""
        settings: Settings = app.state.settings
        components = build_components(
            settings, llm_override
        )  # a missing prompt version stops us HERE
        app.state.files = components.files
        app.state.registry = components.registry
        app.state.llm = components.llm
        app.state.ask_prompt = components.ask_prompt
        logger.info(
            "app_ready",
            app=settings.APP_NAME,
            model=settings.LLM_MODEL,
            prompt=f"ask/{settings.ASK_PROMPT_VERSION}",
        )
        yield
        logger.info("app_stopping")

    return lifespan


def create_app(settings: Settings | None = None, llm: LLMProvider | None = None) -> FastAPI:
    # 1. Settings first. If one is missing or invalid, stop NOW: name the setting, never its value
    if settings is None:
        try:
            settings = get_settings()
        except ValidationError as error:
            sys.exit(format_config_error(error))

    # 2. Logging, then the app
    setup_logging(settings.LOG_LEVEL, settings.LOG_JSON)
    app = FastAPI(
        title=settings.APP_NAME,
        version=settings.APP_VERSION,
        description=(
            "Answers Delta University students' questions from the university's own documents, "
            "and takes in new documents safely."
        ),
        lifespan=build_lifespan(llm),
    )
    app.state.settings = settings

    # 3. No request bigger than the upload limit (plus room for the multipart form around the file)
    app.add_middleware(BodySizeLimit, max_bytes=settings.max_upload_bytes + 64 * 1024)

    # 4. One error shape, then one router per feature
    add_error_handlers(app)
    app.include_router(health.router)
    app.include_router(ask.router)
    app.include_router(documents.router)
    return app
