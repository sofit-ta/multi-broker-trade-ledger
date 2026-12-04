"""Write the final ledger report in the required CSV format."""

import csv
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import UTC, date, datetime
from decimal import Decimal
from pathlib import Path
from typing import Literal


LEDGER_COLUMNS = (
    "trade_id",
    "broker",
    "executed_at_utc",
    "ticker",
    "side",
    "quantity",
    "price",
    "currency",
    "fee",
    "price_usd",
    "fee_usd",
    "fx_rate",
    "fx_date",
    "source_file",
    "source_row",
)


@dataclass(frozen=True)
class LedgerRow:
    broker: Literal["A", "B", "C"]
    executed_at_utc: datetime
    ticker: str
    side: Literal["BUY", "SELL"]
    quantity: Decimal
    price: Decimal
    currency: str
    fee: Decimal
    price_usd: Decimal
    fee_usd: Decimal
    fx_rate: Decimal
    fx_date: date
    source_file: str
    source_row: int


def _format_row(trade: LedgerRow) -> dict[str, str]:
    if trade.executed_at_utc.utcoffset() is None:
        raise ValueError("Ledger timestamps must include a timezone.")
    timestamp = trade.executed_at_utc.astimezone(UTC).isoformat(timespec="seconds")

    return {
        "trade_id": f"{trade.broker}-{trade.source_row}",
        "broker": trade.broker,
        "executed_at_utc": timestamp.removesuffix("+00:00") + "Z",
        "ticker": trade.ticker,
        "side": trade.side,
        "quantity": format(trade.quantity, "f"),
        "price": format(trade.price, "f"),
        "currency": trade.currency,
        "fee": format(trade.fee, "f"),
        "price_usd": format(trade.price_usd, ".4f"),
        "fee_usd": format(trade.fee_usd, ".4f"),
        "fx_rate": format(trade.fx_rate, ".6f"),
        "fx_date": trade.fx_date.isoformat(),
        "source_file": trade.source_file,
        "source_row": str(trade.source_row),
    }


def write_ledger(path: Path, trades: Iterable[LedgerRow]) -> None:
    rows = sorted(
        (_format_row(trade) for trade in trades),
        key=lambda row: (row["executed_at_utc"], row["trade_id"]),
    )
    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=LEDGER_COLUMNS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
