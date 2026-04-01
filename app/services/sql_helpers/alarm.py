from __future__ import annotations
from dataclasses import dataclass
from typing import Any
from app.core.constants import DisplayAlarm
from app.utils.validators import unique_list

@dataclass
class SQLFragment:
    sql: str
    params: dict[str, Any]

class SyntaxAlarm:
    @staticmethod
    def sql_realtime_alarm_filter(alarm_codes: list[str], table_header: str = 'b') -> SQLFragment:
        alarm_codes = [str(v) for v in unique_list(alarm_codes or [])]
        if not alarm_codes:
            return SQLFragment('', {})
        clauses = []
        for code in alarm_codes:
            col = DisplayAlarm.DISPLAY_ALARM_FILTER_MAP.get(code)
            if not col:
                return SQLFragment('__INVALID__', {})
            clauses.append(f'{table_header}.condition_flg = 3' if code == '201' else f'{table_header}.{col} = 1')
        return SQLFragment('(' + ' OR '.join(clauses) + ')', {})
