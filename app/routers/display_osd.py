# app/routers/display_osd.py

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth import UserContext, get_current_user
from app.core.responses import raise_proc_error_if_needed
from app.db.database import get_db
from app.services.display_osd_service import DisplayOSDService

router = APIRouter(prefix="/api/v1/display", tags=["display"])


@router.get("/osd")
async def get_display_osd(
    id: int = Query(..., ge=1),
    t: int = Query(0, ge=0),
    current_user: UserContext = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await DisplayOSDService(
        db=db,
        requester=current_user,
    ).get_display_osd(display_id=id, timestamp=t)

    raise_proc_error_if_needed(result)
    return result
