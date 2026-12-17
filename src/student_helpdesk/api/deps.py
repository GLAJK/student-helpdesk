"""What routes ask for with Depends(). Objects built once in the lifespan come from app.state."""

from typing import Annotated

from fastapi import Depends, Request

from student_helpdesk.core.config import Settings
from student_helpdesk.services.ask import AskService
from student_helpdesk.services.ingestion import IngestionService


def get_settings_dep(request: Request) -> Settings:
    return request.app.state.settings


SettingsDep = Annotated[Settings, Depends(get_settings_dep)]


def get_ingestion_service(request: Request, settings: SettingsDep) -> IngestionService:
    state = request.app.state
    return IngestionService(state.files, state.registry, settings)


def get_ask_service(request: Request, settings: SettingsDep) -> AskService:
    state = request.app.state
    return AskService(state.llm, state.ask_prompt, state.registry, settings)


IngestionServiceDep = Annotated[IngestionService, Depends(get_ingestion_service)]
AskServiceDep = Annotated[AskService, Depends(get_ask_service)]
