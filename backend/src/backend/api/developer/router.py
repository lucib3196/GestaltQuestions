from fastapi import APIRouter

from backend.api.developer import profile, roles, user_lookup

router = APIRouter(prefix="/developer", tags=["Developer"])
router.include_router(profile.router)

router.include_router(roles.router)
router.include_router(user_lookup.router)
