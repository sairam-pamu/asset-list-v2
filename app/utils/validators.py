from __future__ import annotations
import re
from typing import Iterable
UUID_RE = re.compile(r'^[0-9a-fA-F]{8}-?[0-9a-fA-F]{4}-?[0-9a-fA-F]{4}-?[0-9a-fA-F]{4}-?[0-9a-fA-F]{12}$')
MODEL_RE = re.compile(r'^[A-Za-z0-9._\- ]{1,64}$')

def is_uuid_str(value: str) -> bool:
    return bool(UUID_RE.match(value or ''))

def normalize_uuid_hex(value: str) -> bytes:
    cleaned = (value or '').replace('-', '').strip()
    if not UUID_RE.match(cleaned):
        raise ValueError(f'invalid UUID: {value}')
    return bytes.fromhex(cleaned)

def unique_list(values: Iterable) -> list:
    out, seen = [], set()
    for val in values or []:
        key = (type(val), str(val))
        if key not in seen:
            seen.add(key)
            out.append(val)
    return out

def validate_models(values: list[str]) -> list[str]:
    models = []
    for val in unique_list([(v or '').strip() for v in values or []]):
        if not val:
            continue
        if not MODEL_RE.match(val):
            raise ValueError(f'invalid model: {val}')
        models.append(val)
    return models
