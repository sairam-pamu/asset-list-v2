from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List

from fastapi import Depends, Header, HTTPException, status
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

try:
    import jwt
except Exception:
    jwt = None

from app.core.config import settings
from app.core.constants import BaseRespCodes, DisplayNetwork
from app.db.database import get_db

@dataclass
class UserContext:
    id: int
    company: int
    plan: int
    type: int
    status: int
    permission: Dict[str, int]
    network: List[str]
    stage: List[int]


def _decode_token(token: str) -> Dict[str, Any]:
    if jwt is None:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail='PyJWT not installed')
    try:
        return jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm])
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=f'token error: {exc}')


def _hex_to_uuid(value: str) -> str:
    value = (value or '').lower().replace('-', '')
    if len(value) != 32:
        return value
    return f'{value[0:8]}-{value[8:12]}-{value[12:16]}-{value[16:20]}-{value[20:32]}'


async def _load_user_context_from_api_jti(db: AsyncSession, jti: str) -> UserContext:
    row = (await db.execute(text("""
        SELECT a.user_id, m.company_id
        FROM oauth_api a
        INNER JOIN member m ON m.id = a.user_id
        INNER JOIN company c ON c.id = m.company_id
        WHERE a.id = :jti
          AND c.status = 1
          AND m.status = 1
          AND m.type > 0
          AND a.exp_time > NOW()
        LIMIT 1
    """), {'jti': jti})).mappings().first()

    if not row:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=BaseRespCodes.PROC_TXT[BaseRespCodes.PROC_TOKEN_ERROR])

    mem_id, company_id = int(row['user_id']), int(row['company_id'])

    general = (await db.execute(text("""
        SELECT m.status, m.type, c.plan_id, g.id AS role_id
        FROM member m
        INNER JOIN company c ON c.id = m.company_id
        INNER JOIN roles g ON g.id = m.role_id
        WHERE m.company_id = :company AND m.id = :mem
        LIMIT 1
    """), {'company': company_id, 'mem': mem_id})).mappings().first()

    if not general:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=BaseRespCodes.PROC_TXT[BaseRespCodes.PROC_TOKEN_ERROR])

    perms = (await db.execute(text('SELECT * FROM roles_properties WHERE role_id = :role LIMIT 1'), {'role': int(general['role_id'])})).mappings().first()
    if not perms:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=BaseRespCodes.PROC_TXT[BaseRespCodes.PROC_TOKEN_ERROR])

    permission = dict(perms)
    permission.pop('role_id', None)
    permission.pop('modify_on', None)

    net_sql = text('SELECT LOWER(HEX(uuid)) AS uuid FROM displayer_network WHERE status >= 1 AND company_id = :company')
    net_params = {'company': company_id}
    if int(general['type']) > DisplayNetwork.DETECT_THRESHOLD:
        net_sql = text("""
            SELECT LOWER(HEX(nm.net_uuid)) AS uuid
            FROM displayer_network_mem nm
            INNER JOIN displayer_network nw ON nw.uuid = nm.net_uuid
            WHERE nw.status >= 1 AND nm.mem_id = :mem AND nw.company_id = :company
        """)
        net_params = {'mem': mem_id, 'company': company_id}
    networks = [_hex_to_uuid(r['uuid']) for r in (await db.execute(net_sql, net_params)).mappings().all()]

    stage_sql = text('SELECT life_code AS id FROM displayer_situation_company WHERE company_id = :company')
    stage_params = {'company': company_id}
    if int(general['type']) != 1:
        stage_sql = text('SELECT life_code AS id FROM displayer_situation_mem WHERE mem_id = :mem AND company_id = :company')
        stage_params = {'mem': mem_id, 'company': company_id}
    stages = [int(r['id']) for r in (await db.execute(stage_sql, stage_params)).mappings().all()]

    return UserContext(
        id=mem_id,
        company=company_id,
        plan=int(general['plan_id']),
        type=int(general['type']),
        status=int(general['status']),
        permission=permission,
        network=networks,
        stage=stages,
    )


async def get_current_user(
    authorization: str | None = Header(default=None),
    db: AsyncSession = Depends(get_db),
) -> UserContext:
    if not authorization or not authorization.lower().startswith('bearer '):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=BaseRespCodes.PROC_TXT[BaseRespCodes.PROC_TOKEN_ERROR])
    payload = _decode_token(authorization.split(' ', 1)[1].strip())
    jti = payload.get('jti')
    print(jti)
    if not jti:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=BaseRespCodes.PROC_TXT[BaseRespCodes.PROC_TOKEN_ERROR])
    return await _load_user_context_from_api_jti(db, jti)
