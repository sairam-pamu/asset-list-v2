from __future__ import annotations
from dataclasses import dataclass
from typing import Any
from app.schemas import AddressFilter

@dataclass
class SQLFragment:
    sql: str
    params: dict[str, Any]

class SyntaxAddress:
    @staticmethod
    def sql_address_filter(address_tab_agent: str, address_country_agent: str, address: AddressFilter | None, *, no_loc: int = 0) -> SQLFragment:
        if no_loc and int(no_loc) > 0:
            return SQLFragment('a.address_hash IS NULL', {})
        if address is None:
            return SQLFragment('', {})
        clauses, params = [], {}
        if address.country:
            clauses.append(f'{address_country_agent}.alpha_2 = :country')
            params['country'] = address.country
        if address.zip:
            clauses.append(f'{address_tab_agent}.zip_code = :zip_code')
            params['zip_code'] = address.zip
        if address.state:
            clauses.append(f'{address_tab_agent}.state = :state')
            params['state'] = address.state
        if address.city:
            clauses.append(f'{address_tab_agent}.city = :city')
            params['city'] = address.city
        if not clauses:
            return SQLFragment('', {})
        glue = ' OR ' if address.logic == 1 else ' AND '
        return SQLFragment('(' + glue.join(clauses) + ')', params)
