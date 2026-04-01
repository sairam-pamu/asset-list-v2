from __future__ import annotations

import json
import logging
from typing import Any, Sequence

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth import UserContext
from app.core.config import settings
from app.core.constants import BaseRespCodes
from app.schemas import DisplayListQueryParams, DataTableOrder
from app.services.sql_helpers.address import SyntaxAddress
from app.services.sql_helpers.alarm import SyntaxAlarm
from app.services.sql_helpers.kiosk import SyntaxKiosk
from app.services.sql_helpers.visibility import VisibilityService
from app.utils.validators import validate_models

logger = logging.getLogger(__name__)


class DisplayListService:
    def __init__(self, db: AsyncSession, requester: UserContext):
        self.db = db
        self.requester = requester
        self.visibility = VisibilityService(db=db, requester=requester)

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------
    async def get_display_list(self, params: DisplayListQueryParams):
        if self.requester.permission.get("displayer", 0) < 1:
            return BaseRespCodes.PROC_NO_ACCESS

        if self.requester.company <= 0:
            return BaseRespCodes.PROC_INVALID

        try:
            visible_ids = await self.visibility.mem2mcb_view(
                params.net,
                params.stage,
                [],
                strict_mount=bool(params.alarm),
                strict_status=True,
            )

            if isinstance(visible_ids, int):
                return visible_ids

            if not visible_ids:
                return {"total": 0, "data": []}

            count_sql, count_params = self._build_count_query(params, visible_ids)
            total = int((await self.db.execute(text(count_sql), count_params)).scalar() or 0)

            if total == 0:
                return {"total": 0, "data": []}

            list_sql, list_params = self._build_list_query(params, visible_ids)
            rows = await self.db.execute(text(list_sql), list_params)

            data = [self._normalize_row(dict(r._mapping), params.mode) for r in rows]
            return {"total": total, "data": data}

        except ValueError:
            logger.exception("Validation error in get_display_list")
            if settings.app_debug:
                raise
            return BaseRespCodes.PROC_INVALID

        except Exception:
            logger.exception("Unhandled exception in get_display_list")
            if settings.app_debug:
                raise
            return BaseRespCodes.PROC_SQL_ERROR

    # ------------------------------------------------------------------
    # SQL builders
    # ------------------------------------------------------------------
    def _build_count_query(self, params: DisplayListQueryParams, visible_ids: Sequence[int]):
        base_sql, sql_params = self._build_base_filtered_mainsn_subquery(params, visible_ids)
        condition_sql = self._condition_outer_where(params.status)

        sql = f"""
        SELECT COUNT(*) AS num
        FROM (
            SELECT
                {SyntaxKiosk.sql_bonding_main_sn('a','b')} AS main_sn,
                {SyntaxKiosk.sql_bonding_condition_flg('a','b','dm')} AS condition_flg
            FROM displayer a
            INNER JOIN displayer_realtime_sync b ON b.id = a.id
            LEFT JOIN displayer_model dm ON dm.model = a.model
            WHERE a.status != 'D' AND a.belong_to = :company
            GROUP BY main_sn
        ) AS tab_1
        INNER JOIN (
            {base_sql}
        ) AS tab_2 ON tab_2.main_sn = tab_1.main_sn
        {condition_sql}
        """

        sql_params["company"] = self.requester.company
        return sql, sql_params

    def _build_list_query(self, params: DisplayListQueryParams, visible_ids: Sequence[int]):
        base_sql, sql_params = self._build_base_filtered_mainsn_subquery(params, visible_ids)
        condition_sql = self._condition_outer_where(params.status)
        order_sql = self._order_by_sql(params.mode, params.order)
        select_mode_sql = self._mode_select_sql(params.mode)

        sql = f"""
        SELECT
            tab_1.main_sn AS sn,
            tab_1.main_id,
            tab_1.condition_flg,
            IFNULL(
                (
                    SELECT main_descp
                    FROM displayer_kiosk_info
                    WHERE main_sn = tab_1.main_sn AND company_id = :company
                ),
                (SELECT descp FROM displayer WHERE id = tab_1.main_id)
            ) AS descp,
            IF(tab_1.is_dual = 1,
                (
                    SELECT JSON_ARRAYAGG(JSON_OBJECT(
                        'lcm_id', bb.lcm_id,
                        'mcb_id', bb.id,
                        'sn', bb.sn,
                        'model', aa.model,
                        'mount', bb.mount
                    ))
                    FROM displayer_realtime_sync bb
                    INNER JOIN displayer aa ON aa.id = bb.id
                    WHERE bb.bonding = tab_1.main_sn
                      AND aa.status != 'D'
                      AND aa.belong_to = :company
                ),
                JSON_ARRAY()
            ) AS mcb_group,
            IFNULL(
                IF(tab_1.is_dual = 1,
                    (
                        SELECT GROUP_CONCAT(DISTINCT t2.tag)
                        FROM displayer_tag dt2
                        INNER JOIN tags t2 ON t2.uuid = dt2.tag_uuid
                        WHERE dt2.displayer_id IN (
                            SELECT id FROM displayer_realtime_sync WHERE bonding = tab_1.main_sn
                        )
                    ),
                    (
                        SELECT GROUP_CONCAT(DISTINCT t2.tag)
                        FROM displayer_tag dt2
                        INNER JOIN tags t2 ON t2.uuid = dt2.tag_uuid
                        WHERE dt2.displayer_id = tab_1.main_id
                    )
                ),
                ''
            ) AS tags,
            tab_1.last_on
            {select_mode_sql}
        FROM (
            SELECT
                {SyntaxKiosk.sql_bonding_main_sn('a','b')} AS main_sn,
                {SyntaxKiosk.sql_bonding_main_id('a','b')} AS main_id,
                {SyntaxKiosk.sql_is_dual_side('a','b','dm')} AS is_dual,
                {SyntaxKiosk.sql_bonding_condition_flg('a','b','dm')} AS condition_flg,
                {SyntaxKiosk.sql_is_mount_error('a','b','dm')} AS mount_err,
                MAX(a.mark) AS mark,
                UNIX_TIMESTAMP(MAX(b.update_on)) AS last_on
            FROM displayer a
            INNER JOIN displayer_realtime_sync b ON b.id = a.id
            LEFT JOIN displayer_model dm ON dm.model = a.model
            WHERE a.status != 'D' AND a.belong_to = :company
            GROUP BY main_sn
        ) AS tab_1
        INNER JOIN ({base_sql}) AS tab_2 ON tab_2.main_sn = tab_1.main_sn
        INNER JOIN displayer tab_a ON tab_a.id = tab_1.main_id
        INNER JOIN displayer_realtime_sync tab_b ON tab_b.id = tab_a.id
        LEFT JOIN address tab_ad ON tab_ad.hash_id = tab_a.address_hash
        LEFT JOIN addr_country_code tab_c ON tab_c.code = tab_ad.country_code
        {condition_sql}
        ORDER BY {order_sql}
        LIMIT :page, :per
        """

        sql_params.update(
            {
                "company": self.requester.company,
                "page": params.page,
                "per": params.per,
                "requester_id": self.requester.id,
            }
        )
        return sql, sql_params

    # ------------------------------------------------------------------
    # Order by – FIXED (NO SUBSCRIPT BUG)
    # ------------------------------------------------------------------
    def _order_by_sql(self, mode: int, orders: list[DataTableOrder]) -> str:
        allowed = {
            0: ["tab_1.condition_flg", "sn", "descp", "last_on"],
            1: [
                "tab_1.condition_flg",
                "sn",
                "descp",
                "last_on",
                "country",
                "zip_code",
                "state",
                "city",
                "address_1",
                "address_2",
            ],
            2: [
                "tab_1.condition_flg",
                "sn",
                "descp",
                "last_on",
                "country",
                "zip_code",
                "state",
                "city",
                "address_1",
                "address_2",
                "tab_1.mark",
                "tags",
                "network_sort",
                "stage",
            ],
            3: [
                "tab_1.condition_flg",
                "sn",
                "descp",
                "last_on",
                "country",
                "zip_code",
                "state",
                "city",
                "address_1",
                "address_2",
                "tab_1.mark",
                "tags",
                "network_sort",
                "stage",
                "ac_w",
                "brightness_sort",
            ],
        }[mode]

        sql_parts: list[str] = []

        for item in orders:
            idx = int(item.column)
            direction = "DESC" if item.dir.lower() == "desc" else "ASC"

            if 0 <= idx < len(allowed):
                sql_parts.append(f"{allowed[idx]} {direction}")

        if mode == 2 and not sql_parts:
            sql_parts.append("tab_1.mark DESC")

        sql_parts.append("tab_1.main_id DESC")
        return ", ".join(sql_parts)

    


    def _mode_select_sql(self, mode: int) -> str:
        """
        Builds additional SELECT clauses based on display mode.
        Mirrors PHP displayMainList_v2 mode behavior.
        """
        sql = ""

        # ------------------------------------------------------------
        # mode >= 1 : address fields
        # ------------------------------------------------------------
        if mode >= 1:
            sql += """
            , IFNULL(tab_c.alpha_2, '') AS country
            , IFNULL(tab_ad.zip_code, '') AS zip_code
            , IFNULL(tab_ad.state, '') AS state
            , IFNULL(tab_ad.city, '') AS city
            , IFNULL(tab_ad.address_1, '') AS address_1
            , IFNULL(tab_ad.address_2, '') AS address_2
            """

        # ------------------------------------------------------------
        # mode == 1 : GPS
        # ------------------------------------------------------------
        if mode == 1:
            sql += """
            , IFNULL(CONCAT(ST_Y(tab_ad.gps), ',', ST_X(tab_ad.gps)), '') AS gps
            """

        # ------------------------------------------------------------
        # mode >= 2 : mark, stage, network
        # ------------------------------------------------------------
        if mode >= 2:
            network_join = ""
            network_user_clause = ""

            # Member-level users are network‑restricted (like PHP)
            if self.requester.type > 2:
                network_join = "INNER JOIN displayer_network_mem dnd ON dnd.net_uuid = dn.uuid"
                network_user_clause = " AND dnd.mem_id = :requester_id "

            sql += f"""
            , tab_1.mark
            , (
                SELECT bb.name
                FROM displayer aa
                INNER JOIN displayer_situation bb ON bb.id = aa.situation
                WHERE aa.id = tab_1.main_id
            ) AS stage
            , (
                SELECT JSON_ARRAYAGG(IFNULL(dn.name, ''))
                FROM displayer_network_mcb dnm
                INNER JOIN displayer_network dn ON dn.uuid = dnm.net_uuid
                {network_join}
                WHERE dnm.mcb_id = tab_1.main_id
                AND dn.status = 1
                AND dn.company_id = :company
                {network_user_clause}
            ) AS network
            , (
                SELECT GROUP_CONCAT(IFNULL(dn.name, ''))
                FROM displayer_network_mcb dnm
                INNER JOIN displayer_network dn ON dn.uuid = dnm.net_uuid
                {network_join}
                WHERE dnm.mcb_id = tab_1.main_id
                AND dn.status = 1
                AND dn.company_id = :company
                {network_user_clause}
            ) AS network_sort
            """

        # ------------------------------------------------------------
        # mode == 3 : power / brightness
        # ------------------------------------------------------------
        if mode == 3:
            sql += """
            , CAST(
                IFNULL(JSON_UNQUOTE(JSON_EXTRACT(tab_b.status_tags, '$.ac_power.p')), -1)
                AS SIGNED
            ) AS ac_w
            , IF(
                tab_1.is_dual != 1,
                (
                    /* -------- Single screen -------- */
                    SELECT JSON_ARRAY(
                        CAST(
                            (
                                SELECT
                                    CASE
                                        WHEN a_bright_h = 0 THEN IFNULL(
                                            JSON_UNQUOTE(JSON_EXTRACT(last_raw, '$."40H"."data"."BRILVH"')), 0
                                        )
                                        WHEN a_bright_h = 1 THEN IFNULL(
                                            JSON_UNQUOTE(JSON_EXTRACT(last_raw, '$."40H"."data"."BRILVL"')), 0
                                        )
                                        ELSE 0
                                    END
                                FROM displayer_realtime_sync
                                WHERE id = tab_1.main_id AND mount = 1
                                ORDER BY update_on DESC
                                LIMIT 1
                            ) AS UNSIGNED
                        )
                    )
                ),
                (
                    /* -------- Dual screen -------- */
                    SELECT JSON_ARRAY(
                        CAST(
                            (
                                SELECT
                                    CASE
                                        WHEN a_bright_h = 0 THEN IFNULL(
                                            JSON_UNQUOTE(JSON_EXTRACT(last_raw, '$."40H"."data"."BRILVH"')), 0
                                        )
                                        WHEN a_bright_h = 1 THEN IFNULL(
                                            JSON_UNQUOTE(JSON_EXTRACT(last_raw, '$."40H"."data"."BRILVL"')), 0
                                        )
                                        ELSE 0
                                    END
                                FROM displayer_realtime_sync
                                WHERE id = (
                                    SELECT id
                                    FROM displayer_realtime_sync
                                    WHERE
                                        lcm_id = 1
                                        AND mount = 1
                                        AND bonding = (
                                            SELECT bonding
                                            FROM displayer_realtime_sync
                                            WHERE id = tab_1.main_id
                                        )
                                    ORDER BY update_on DESC
                                    LIMIT 1
                                )
                            ) AS UNSIGNED
                        ),
                        CAST(
                            (
                                SELECT
                                    CASE
                                        WHEN a_bright_h = 0 THEN IFNULL(
                                            JSON_UNQUOTE(JSON_EXTRACT(last_raw, '$."40H"."data"."BRILVH"')), 0
                                        )
                                        WHEN a_bright_h = 1 THEN IFNULL(
                                            JSON_UNQUOTE(JSON_EXTRACT(last_raw, '$."40H"."data"."BRILVL"')), 0
                                        )
                                        ELSE 0
                                    END
                                FROM displayer_realtime_sync
                                WHERE id = (
                                    SELECT id
                                    FROM displayer_realtime_sync
                                    WHERE
                                        lcm_id = 2
                                        AND mount = 1
                                        AND bonding = (
                                            SELECT bonding
                                            FROM displayer_realtime_sync
                                            WHERE id = tab_1.main_id
                                        )
                                    ORDER BY update_on DESC
                                    LIMIT 1
                                )
                            ) AS UNSIGNED
                        )
                    )
                )
            ) AS brightness
            , (
                SELECT SUM(bv.value)
                FROM (
                    SELECT
                        CAST(
                            CASE
                                WHEN a_bright_h = 0 THEN IFNULL(
                                    JSON_UNQUOTE(JSON_EXTRACT(last_raw, '$."40H"."data"."BRILVH"')), 0
                                )
                                WHEN a_bright_h = 1 THEN IFNULL(
                                    JSON_UNQUOTE(JSON_EXTRACT(last_raw, '$."40H"."data"."BRILVL"')), 0
                                )
                                ELSE 0
                            END
                        AS UNSIGNED) AS value
                    FROM displayer_realtime_sync
                    WHERE mount = 1
                    AND (
                        (tab_1.is_dual != 1 AND id = tab_1.main_id)
                        OR (
                            tab_1.is_dual = 1
                            AND bonding = (
                                SELECT bonding
                                FROM displayer_realtime_sync
                                WHERE id = tab_1.main_id
                            )
                        )
                    )
                    ORDER BY lcm_id ASC, update_on DESC
                ) bv
            ) AS brightness_sort
            """

        return sql


    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------
    def _condition_outer_where(self, condition: int) -> str:
        if condition == -1:
            return ""
        if condition == 1000:
            return "WHERE tab_1.condition_flg <= 2"
        return f"WHERE tab_1.condition_flg = {int(condition)}"

    def _build_base_filtered_mainsn_subquery(self, params: DisplayListQueryParams, visible_ids: Sequence[int]):
        filters: list[str] = []
        sql_params: dict[str, Any] = {}

        id_keys = []
        for i, v in enumerate(visible_ids):
            key = f"id_{i}"
            sql_params[key] = int(v)
            id_keys.append(f":{key}")

        filters.append(f"a.id IN ({', '.join(id_keys)})")

        search_sql, search_params = self._fulltext_search_fragment(params.search)
        if search_sql:
            filters.append(search_sql)
            sql_params.update(search_params)

        tag_sql, tag_params = self._tag_search_fragment(params.tag)
        if tag_sql:
            filters.append(tag_sql)
            sql_params.update(tag_params)

        addr_frag = SyntaxAddress.sql_address_filter("ad", "c", params.address, no_loc=params.noinit)
        if addr_frag.sql:
            filters.append(addr_frag.sql)
            sql_params.update(addr_frag.params)

        alarm_frag = SyntaxAlarm.sql_realtime_alarm_filter(params.alarm, "b")
        if alarm_frag.sql:
            if alarm_frag.sql == "__INVALID__":
                raise ValueError("Invalid alarm filter")
            filters.append(alarm_frag.sql)

        model_sql, model_params = self._model_filter_fragment(params.models)
        if model_sql:
            filters.append(model_sql)
            sql_params.update(model_params)

        where_sql = "WHERE " + " AND ".join(filters)

        sql = f"""
        SELECT {SyntaxKiosk.sql_bonding_main_sn('a2','b2')} AS main_sn
        FROM (
            SELECT DISTINCT a.id AS id
            FROM displayer a
            INNER JOIN displayer_realtime_sync b ON b.id = a.id
            LEFT JOIN displayer_kiosk_info dk ON dk.main_sn = b.bonding AND dk.company_id = :company
            LEFT JOIN address ad ON ad.hash_id = a.address_hash
            LEFT JOIN addr_country_code c ON c.code = ad.country_code
            LEFT JOIN displayer_tag dt ON dt.displayer_id = a.id
            LEFT JOIN tags t ON t.uuid = dt.tag_uuid
            {where_sql}
        ) AS t1
        INNER JOIN displayer a2 ON a2.id = t1.id
        INNER JOIN displayer_realtime_sync b2 ON b2.id = a2.id
        LEFT JOIN displayer_model dm ON dm.model = a2.model
        GROUP BY main_sn
        """

        sql_params["company"] = self.requester.company
        return sql, sql_params

    def _fulltext_search_fragment(self, search: str):
        if not search:
            return "", {}
        cols = [
            "a.sn",
            "a.model",
            "a.descp",
            "ad.zip_code",
            "ad.state",
            "ad.city",
            "ad.address_1",
            "ad.address_2",
            "b.bonding",
            "c.name",
            "c.alpha_2",
            "c.alpha_3",
            "t.tag",
            "dk.main_descp",
        ]
        return "(" + " OR ".join(f"{c} LIKE :search" for c in cols) + ")", {"search": f"%{search}%"}

    def _tag_search_fragment(self, tag: str):
        if not tag:
            return "", {}
        return "t.tag LIKE :tag_search", {"tag_search": f"%{tag}%"}

    def _model_filter_fragment(self, models: list[str]):
        models = validate_models(models)
        if not models:
            return "", {}
        params, ph = {}, []
        for i, model in enumerate(models):
            key = f"model_{i}"
            params[key] = model
            ph.append(f":{key}")
        return f"a.model IN ({', '.join(ph)})", params

    def _normalize_row(self, row: dict[str, Any], mode: int):
        if isinstance(row.get("mcb_group"), str):
            try:
                row["mcb_group"] = sorted(json.loads(row["mcb_group"]), key=lambda x: x.get("lcm_id", 0))
            except Exception:
                row["mcb_group"] = []

        if mode >= 2 and isinstance(row.get("network"), str):
            try:
                row["network"] = json.loads(row["network"])
            except Exception:
                row["network"] = []

        row.pop("network_sort", None)
        row.pop("brightness_sort", None)
        return row