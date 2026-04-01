from __future__ import annotations

from typing import List, Literal
from pydantic import BaseModel, Field, field_validator

from app.core.constants import CONDITION_ALLOWED, MAX_PER_PAGE, MODE_ALLOWED

class DataTableOrder(BaseModel):
    column: int
    dir: Literal['asc', 'desc'] = 'asc'

class AddressFilter(BaseModel):
    logic: int = 0
    country: str | None = None
    zip: str | None = None
    state: str | None = None
    city: str | None = None

    @field_validator('logic')
    @classmethod
    def validate_logic(cls, v: int) -> int:
        if v not in {0, 1}:
            raise ValueError('logic must be 0 or 1')
        return v

    @field_validator('country')
    @classmethod
    def validate_country(cls, v: str | None) -> str | None:
        if v in (None, ''):
            return v
        if len(v) != 2 or not v.isalpha():
            raise ValueError('country must be 2-char alpha code')
        return v.upper()

    @field_validator('zip')
    @classmethod
    def validate_zip(cls, v: str | None) -> str | None:
        if v is not None and len(v) > 100:
            raise ValueError('zip too long')
        return v

    @field_validator('state', 'city')
    @classmethod
    def validate_text(cls, v: str | None) -> str | None:
        if v is not None and len(v) > 100:
            raise ValueError('location text too long')
        return v

class DisplayListQueryParams(BaseModel):
    draw: int = Field(default=0)
    page: int = Field(default=0, ge=0)
    per: int = Field(default=25, ge=1, le=MAX_PER_PAGE)
    order: List[DataTableOrder] = Field(default_factory=list)
    search: str = Field(default='')
    mode: int = Field(default=0)
    noinit: int = Field(default=0, ge=0)
    logic: int = Field(default=0)
    country: str | None = None
    zip: str | None = None
    state: str | None = None
    city: str | None = None
    status: int = Field(default=-1)
    tag: str = Field(default='')
    alarm: List[str] = Field(default_factory=list)
    net: List[str] = Field(default_factory=list)
    models: List[str] = Field(default_factory=list)
    stage: List[int] = Field(default_factory=list)

    @field_validator('mode')
    @classmethod
    def validate_mode(cls, v: int) -> int:
        if v not in MODE_ALLOWED:
            raise ValueError('mode out of range')
        return v

    @field_validator('status')
    @classmethod
    def validate_status(cls, v: int) -> int:
        if v not in CONDITION_ALLOWED:
            raise ValueError('status out of range')
        return v

    @field_validator('search', 'tag')
    @classmethod
    def validate_search_len(cls, v: str) -> str:
        if len(v) > 4096:
            raise ValueError('search too long')
        return v

    @property
    def address(self) -> AddressFilter:
        return AddressFilter(
            logic=self.logic,
            country=self.country,
            zip=self.zip,
            state=self.state,
            city=self.city,
        )
