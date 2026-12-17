from fastapi import APIRouter

from student_helpdesk.api.deps import SettingsDep
from student_helpdesk.api.schemas import HealthOut

router = APIRouter(tags=["health"])


@router.get("/health")
def health(settings: SettingsDep) -> HealthOut:
    """Is the service running?"""
    return HealthOut(status="ok", app=settings.APP_NAME, version=settings.APP_VERSION)
