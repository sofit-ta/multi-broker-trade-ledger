"""Normalized trades and problems found in their source records."""

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import Literal


@dataclass(frozen=True)
class Trade:
    broker: Literal["A", "B", "C"]
    executed_at_utc: datetime
    ticker: str
    side: Literal["BUY", "SELL"]
    quantity: Decimal
    price: Decimal
    currency: str
    fee: Decimal
    source_file: str
    source_row: int
    raw: str


@dataclass(frozen=True)
class Anomaly:
    source_file: str
    source_row: int
    reason: str
    raw: str
