from fastapi import APIRouter, Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth import UserContext, get_current_user
from app.core.responses import datatable_response, raise_proc_error_if_needed
from app.db.database import get_db
from app.services.display_service import DisplayListService
from app.utils.datatables import parse_display_list_params

router = APIRouter(prefix='/api/v2/display', tags=['display'])

@router.get('/list')
async def get_display_list_v2(
    request: Request,
    current_user: UserContext = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    params = parse_display_list_params(request.query_params)
    result = await DisplayListService(db=db, requester=current_user).get_display_list(params)
    raise_proc_error_if_needed(result)
    return datatable_response(params.draw, result['total'], result['data'])
