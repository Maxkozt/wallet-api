import datetime as dt
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

Currency = Literal["UAH", "USD", "EUR", "PLN", "GBP", "CHF", "CZK", "CAD", "JPY"]


class CategoryIn(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    name: str = Field(..., min_length=1, max_length=50, examples=["Подарунки"])


class Category(BaseModel):
    id: int
    name: str
    created_at: str


class ExpenseIn(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    amount: float = Field(..., gt=0, le=1_000_000_000, examples=[199.99], description="Сума, більше 0")
    currency: Currency = Field(..., examples=["USD"], description="Код валюти")
    category_id: int = Field(..., gt=0, examples=[1], description="id існуючої категорії")
    description: str = Field("", max_length=200, examples=["Квитки в кіно"])
    date: dt.date = Field(..., examples=["2026-12-13"], description="Дата витрати, формат РРРР-ММ-ДД")

    @field_validator("currency", mode="before")
    @classmethod
    def currency_to_upper(cls, value):
        return value.upper() if isinstance(value, str) else value


class Expense(BaseModel):
    id: int
    amount: float
    currency: str
    category_id: int
    category_name: str
    description: str
    date: dt.date
    created_at: str
