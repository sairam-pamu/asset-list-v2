# app/services/display_osd_service.py

from __future__ import annotations

import logging
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth import UserContext
from app.core.constants import BaseRespCodes
from app.services.sql_helpers.visibility import VisibilityService
from app.utils.ds_raw_data_proc import DsRawDataProc

from typing import Dict, Any
import json

logger = logging.getLogger(__name__)


class DisplayOSDService:
    def __init__(self, db: AsyncSession, requester: UserContext):
        self.db = db
        self.requester = requester
        self.visibility = VisibilityService(db=db, requester=requester)

    
    async def get_display_osd(self, display_id: int, timestamp: int):

        # ------------------------------------------------------------
        # Permission (same logic level as display/list)
        # ------------------------------------------------------------
        if self.requester.permission.get("displayer", 0) < 1:
            return BaseRespCodes.PROC_NO_ACCESS

        if self.requester.company <= 0:
            return BaseRespCodes.PROC_INVALID

        # ------------------------------------------------------------
        # Visibility: stage + network (reuse existing helper)
        # ------------------------------------------------------------
        visible_ids = await self.visibility.mem2mcb_view(
            net_cond=[],
            stage_cond=[],
            mcb_cond=[display_id],
            strict_mount=False,
            strict_status=True,
        )

        if isinstance(visible_ids, int):
            return visible_ids

        if display_id not in visible_ids:
            return BaseRespCodes.PROC_NO_ACCESS

        # ------------------------------------------------------------
        # Load last_raw snapshot (realtime table)
        # ------------------------------------------------------------
        row = (
            await self.db.execute(
                text(
                    """
                    SELECT
                        UNIX_TIMESTAMP(b.update_on) AS update_on,
                        b.last_raw,
                        b.freq
                    FROM displayer a
                    INNER JOIN displayer_realtime_sync b ON b.id = a.id
                    WHERE
                        a.status != 'D'
                        AND a.id = :id
                        AND a.belong_to = :company
                    LIMIT 1
                    """
                ),
                {"id": display_id, "company": self.requester.company},
            )
        ).mappings().first()

        if not row:
            return BaseRespCodes.PROC_FAIL

        update_on = int(row["update_on"] or 0)
        freq = int(row["freq"] or 0)

        
        last_raw: Dict[str, Any] | None = None

        if row["last_raw"]:
            try:
                parsed = json.loads(row["last_raw"])
                if not isinstance(parsed, dict):
                    return BaseRespCodes.PROC_INVALID
                last_raw = parsed
            except Exception:
                return BaseRespCodes.PROC_INVALID
        
        if last_raw is None:
            return BaseRespCodes.PROC_FAIL



        use_last_raw = False

        # ------------------------------------------------------------
        # PHP parity: timestamp decision
        # ------------------------------------------------------------
        if timestamp == 0 and last_raw:
            use_last_raw = True
        elif timestamp > 0 and timestamp >= update_on and last_raw:
            timestamp = update_on
            use_last_raw = True

        # ------------------------------------------------------------
        # Fast path: use last_raw
        # ------------------------------------------------------------
        if use_last_raw:
            try:
                osd_json = DsRawDataProc.convert_raw_to_osd(
                    raw_json=last_raw,
                    export_mode=DsRawDataProc.SOC_OSD_SETTINGS_EXPORT,
                )
            except Exception:
                logger.exception("OSD raw conversion failed")
                return BaseRespCodes.PROC_INVALID

            if osd_json is False:
                return BaseRespCodes.PROC_INVALID

            return {"status": 1, "data": osd_json}

        # ------------------------------------------------------------
        # Slow path: raw DB (future extension)
        # ------------------------------------------------------------
        # NOTE: intentionally left as PROC_FAIL for now,
        # matches current migration scope
        return BaseRespCodes.PROC_FAIL