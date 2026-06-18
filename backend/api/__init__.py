from api.health import router as health_router
from api.upload import router as upload_router
from api.extract import router as extract_router
from api.validate import router as validate_router
from api.workflow import router as workflow_router
from api.summary import router as summary_router
from api.sdk import router as sdk_router
from api.websocket import router as websocket_router

__all__ = [
    "health_router",
    "upload_router",
    "extract_router",
    "validate_router",
    "workflow_router",
    "summary_router",
    "sdk_router",
    "websocket_router",
]
