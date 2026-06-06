from fastapi import APIRouter

from app.core.registry import crawler_registry, parser_registry, sinker_registry
from app.schemas.schemas import TypeInfo

# 触发注册
import app.crawler  # noqa: F401,E402
import app.parser  # noqa: F401,E402
import app.sinker  # noqa: F401,E402

router = APIRouter(prefix="/meta", tags=["meta"])


@router.get("/types", response_model=TypeInfo)
def get_types():
    return TypeInfo(
        crawler=crawler_registry.types(),
        parser=parser_registry.types(),
        sinker=sinker_registry.types(),
    )
