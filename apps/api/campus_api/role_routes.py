from fastapi import APIRouter, Depends, Response

from .auth_routes import NO_STORE, require_role

router = APIRouter(prefix="/api/v1")


@router.get("/lecturer/home", dependencies=[Depends(require_role("lecturer"))])
@router.get("/admin/home", dependencies=[Depends(require_role("admin"))])
def role_home():
    return Response(status_code=204, headers=NO_STORE)
