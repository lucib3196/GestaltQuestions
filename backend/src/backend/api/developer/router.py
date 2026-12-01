from fastapi import APIRouter

from backend.api.collections.router import router as core_collection_router
from backend.api.developer import (
    profile,
    roles,
    tables,
    user_lookup,
)
from backend.api.resources import resource_access

router = APIRouter(prefix="/developer", tags=["Developer"])
router.include_router(profile.router)
router.include_router(resource_access.router)
router.include_router(core_collection_router)
router.include_router(roles.router)
router.include_router(tables.router)
router.include_router(user_lookup.router)
