from fastapi import APIRouter

from backend.api.collections.router import router as core_collection_router
from backend.api.developer import (
    collections,
    importer,
    profile,
    question_manager,
    roles,
    tables,
    user_lookup,
)
from backend.api.questions.router import download_router as question_download_router
from backend.api.resources import resource_access

router = APIRouter(prefix="/developer", tags=["Developer"])
router.include_router(profile.router)
router.include_router(resource_access.router)
router.include_router(question_manager.router)
router.include_router(collections.router)
router.include_router(core_collection_router)
router.include_router(roles.router)
router.include_router(tables.router)
router.include_router(user_lookup.router)
router.include_router(question_download_router, prefix="/questions")
router.include_router(importer.router)
