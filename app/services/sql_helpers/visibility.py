from __future__ import annotations
from dataclasses import dataclass
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.auth import UserContext
from app.core.constants import BaseRespCodes, DisplayNetwork
from app.utils.validators import is_uuid_str, normalize_uuid_hex, unique_list

@dataclass
class VisibilityService:
    db: AsyncSession
    requester: UserContext

    async def mem2mcb_view(self, net_cond=None, stage_cond=None, mcb_cond=None, strict_mount=False, strict_status=True):
        network_ids = await self.mem2mcb_network_view(net_cond, strict_mount=strict_mount, strict_status=strict_status)
        if isinstance(network_ids, int):
            return network_ids
        stage_ids = await self.mem2mcb_stage_view(stage_cond, strict_mount=strict_mount, strict_status=strict_status)
        if isinstance(stage_ids, int):
            return stage_ids
        pools = [set(network_ids), set(stage_ids)]
        if mcb_cond:
            pools.append(set([int(v) for v in unique_list(mcb_cond) if int(v) > 0]))
        return sorted(set.intersection(*pools)) if pools else []

    async def mem2mcb_network_view(self, net_cond=None, strict_mount=False, strict_status=True):
        requested = list(unique_list(net_cond or []))
        user_scope = list(unique_list(self.requester.network or []))
        effective = requested or user_scope if self.requester.type > DisplayNetwork.DETECT_THRESHOLD else requested
        joins, where, params = [], ['a.belong_to = :company'], {'company': self.requester.company}
        if strict_status:
            where.append("a.status != 'D'")
        if strict_mount:
            joins.append('INNER JOIN displayer_realtime_sync rs ON rs.id = a.id')
            where.append('rs.mount = 1')
        if effective:
            for val in effective:
                if not is_uuid_str(val):
                    return BaseRespCodes.PROC_INVALID
            joins.append('INNER JOIN displayer_network_mcb dnm ON dnm.mcb_id = a.id')
            ph = []
            for i, val in enumerate(effective):
                k = f'net_{i}'
                params[k] = normalize_uuid_hex(val)
                ph.append(f':{k}')
            where.append(f"dnm.net_uuid IN ({', '.join(ph)})")
        sql = f"SELECT DISTINCT a.id FROM displayer a {' '.join(joins)} WHERE {' AND '.join(where)}"
        rows = await self.db.execute(text(sql), params)
        return [int(r[0]) for r in rows.fetchall()]

    async def mem2mcb_stage_view(self, stage_cond=None, strict_mount=False, strict_status=True):
        requested = [int(v) for v in unique_list(stage_cond or [])]
        user_scope = [int(v) for v in unique_list(self.requester.stage or [])]
        effective = requested or user_scope if self.requester.type != 1 else requested
        joins, where, params = [], ['a.belong_to = :company'], {'company': self.requester.company}
        if strict_status:
            where.append("a.status != 'D'")
        if strict_mount:
            joins.append('INNER JOIN displayer_realtime_sync rs ON rs.id = a.id')
            where.append('rs.mount = 1')
        if effective:
            ph = []
            for i, val in enumerate(effective):
                if val < 0 or val > 255:
                    return BaseRespCodes.PROC_INVALID
                k = f'stage_{i}'
                params[k] = val
                ph.append(f':{k}')
            where.append(f"a.situation IN ({', '.join(ph)})")
        sql = f"SELECT DISTINCT a.id FROM displayer a {' '.join(joins)} WHERE {' AND '.join(where)}"
        rows = await self.db.execute(text(sql), params)
        return [int(r[0]) for r in rows.fetchall()]
