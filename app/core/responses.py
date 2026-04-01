from fastapi import HTTPException, status
from app.core.constants import BaseRespCodes


def json_resp(status_flag: int, data):
    return {'status': status_flag, 'data': data}


def datatable_response(draw: int, total: int = 0, data: list | None = None) -> dict:
    return {
        'draw': draw,
        'recordsTotal': total,
        'recordsFiltered': total,
        'data': data or [],
    }


def proc_to_http(proc_code: int) -> tuple[int, dict]:
    http_code = status.HTTP_200_OK
    if proc_code == BaseRespCodes.PROC_INVALID:
        http_code = status.HTTP_400_BAD_REQUEST
    elif proc_code in {BaseRespCodes.PROC_SERIALIZATION_FAILURE, BaseRespCodes.PROC_SQL_ERROR}:
        http_code = status.HTTP_500_INTERNAL_SERVER_ERROR
    return http_code, json_resp(1 if proc_code == BaseRespCodes.PROC_OK else 0, BaseRespCodes.PROC_TXT.get(proc_code, 'fail'))


def raise_proc_error_if_needed(result):
    if isinstance(result, int):
        code, body = proc_to_http(result)
        raise HTTPException(status_code=code, detail=body)
