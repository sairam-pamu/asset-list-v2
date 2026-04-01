from __future__ import annotations

class SyntaxKiosk:
    @staticmethod
    def sql_main_sn(alias_a: str = 'a', alias_b: str = 'b') -> str:
        return f"IF(IFNULL({alias_b}.bonding, '') != '', {alias_b}.bonding, {alias_a}.sn)"
    @staticmethod
    def sql_bonding_main_sn(alias_a: str = 'a', alias_b: str = 'b') -> str:
        return SyntaxKiosk.sql_main_sn(alias_a, alias_b)
    @staticmethod
    def sql_bonding_main_id(alias_a: str = 'a', alias_b: str = 'b') -> str: 
        return f"""
            CAST(
                SUBSTRING_INDEX(
                    GROUP_CONCAT(
                        CASE WHEN {alias_b}.mount = 1 THEN {alias_a}.id END
                        ORDER BY {alias_b}.lcm_id ASC
                    ),
                    ',', 1
                ) AS UNSIGNED
            )
            """

    @staticmethod
    def sql_is_dual_side(alias_a: str = 'a', alias_b: str = 'b', alias_dm: str = 'dm') -> str:
        return f"MAX(CASE WHEN IFNULL({alias_dm}.is_kiosk, 0) = 1 AND IFNULL({alias_dm}.face_total_num, 0) >= 2 THEN 1 ELSE 0 END)"
    @staticmethod
    def sql_is_mount_error(alias_a: str = 'a', alias_b: str = 'b', alias_dm: str = 'dm') -> str:
        return f"CASE WHEN MAX(CASE WHEN IFNULL({alias_dm}.is_kiosk, 0) = 1 THEN 1 ELSE 0 END) = 1 AND SUM(CASE WHEN {alias_b}.mount = 1 THEN 1 ELSE 0 END) = 0 THEN 1 ELSE 0 END"
    @staticmethod
    def sql_bonding_condition_flg(alias_a: str = 'a', alias_b: str = 'b', alias_dm: str = 'dm') -> str:
        return f"CASE WHEN MIN({alias_b}.condition_flg) = 3 AND MAX({alias_b}.condition_flg) = 3 THEN 3 WHEN MAX({alias_b}.condition_flg) >= 2 THEN 2 WHEN MAX({alias_b}.condition_flg) = 1 THEN 1 ELSE 0 END"
