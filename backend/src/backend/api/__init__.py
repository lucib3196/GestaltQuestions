from backend.api.accounts.users import user_routes
from backend.api.chat import router as chat_router
from backend.api.collections.public import router as public_collection_router
from backend.api.collections.router import router as collection_router
from backend.api.developer.router import router as dev_router
from backend.api.health import health_routes
from backend.api.langchain.langchain import router as agent_router
from backend.api.question.public import router as public_question_router
from backend.api.question.router import router as question_router
from backend.api.resources.resource_access import router as resource_access_router
from backend.api.runtime import router as runtime_router
from backend.api.runtime.public import router as public_runtime_router
from backend.api.storage import routes as storage_routes

ALL_ROUTES = [
    *user_routes,
    agent_router,
    chat_router,
    *storage_routes,
    runtime_router,
    public_runtime_router,
    *health_routes,
    dev_router,
    question_router,
    public_question_router,
    collection_router,
    public_collection_router,
    resource_access_router,
]

__all__ = ["ALL_ROUTES"]
