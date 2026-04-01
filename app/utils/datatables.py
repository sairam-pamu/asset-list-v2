from __future__ import annotations
import json, re
from collections import defaultdict
from typing import Any
from starlette.datastructures import QueryParams
from app.schemas import DataTableOrder, DisplayListQueryParams
ORDER_COL_RE = re.compile(r'^order\[(\d+)\]\[column\]$')
ORDER_DIR_RE = re.compile(r'^order\[(\d+)\]\[dir\]$')

def _all_values(query: QueryParams, key: str) -> list[str]:
    try:
        return query.getlist(key)
    except Exception:
        v = query.get(key)
        return [] if v is None else [v]

def _parse_order(query: QueryParams) -> list[dict[str, Any]]:
    orders: dict[int, dict[str, Any]] = defaultdict(dict)
    for key, value in query.multi_items():
        m1 = ORDER_COL_RE.match(key)
        m2 = ORDER_DIR_RE.match(key)
        if m1:
            orders[int(m1.group(1))]['column'] = int(value)
        elif m2:
            orders[int(m2.group(1))]['dir'] = value
    if orders:
        return [orders[idx] for idx in sorted(orders) if 'column' in orders[idx]]
    parsed: list[dict[str, Any]] = []
    for val in (_all_values(query, 'order') or _all_values(query, 'order[]')):
        try:
            obj = json.loads(val)
            if isinstance(obj, list):
                parsed.extend([i for i in obj if isinstance(i, dict) and 'column' in i])
            elif isinstance(obj, dict) and 'column' in obj:
                parsed.append(obj)
        except Exception:
            pass
    return parsed

def parse_display_list_params(query: QueryParams) -> DisplayListQueryParams:
    payload = {
        'draw': int(query.get('draw', 0) or 0),
        'page': int(query.get('page', 0) or 0),
        'per': int(query.get('per', 25) or 25),
        'order': [DataTableOrder(**item) for item in _parse_order(query)],
        'search': query.get('search', '') or '',
        'mode': int(query.get('mode', 0) or 0),
        'noinit': int(query.get('noinit', 0) or 0),
        'logic': int(query.get('logic', 0) or 0),
        'country': query.get('country'),
        'zip': query.get('zip'),
        'state': query.get('state'),
        'city': query.get('city'),
        'status': int(query.get('status', -1) or -1),
        'tag': query.get('tag', '') or '',
        'alarm': _all_values(query, 'alarm') or _all_values(query, 'alarm[]'),
        'net': _all_values(query, 'net') or _all_values(query, 'net[]'),
        'models': _all_values(query, 'models') or _all_values(query, 'models[]'),
        'stage': [int(v) for v in (_all_values(query, 'stage') or _all_values(query, 'stage[]')) if str(v).strip() != ''],
    }
    return DisplayListQueryParams(**payload)
