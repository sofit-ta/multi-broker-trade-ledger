"""Write the final ledger report in the required CSV format."""

import csv
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import UTC, date
from decimal import Decimal
from pathlib import Path

from .models import Trade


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
    trade: Trade
    fx_rate: Decimal
    fx_date: date

    @property
    def price_usd(self) -> Decimal:
        return self.trade.price * self.fx_rate

    @property
    def fee_usd(self) -> Decimal:
        return self.trade.fee * self.fx_rate


def _ledger_order(row: LedgerRow) -> tuple[str, str]:
    trade = row.trade
    if trade.executed_at_utc.utcoffset() is None:
        raise ValueError("Ledger timestamps must include a timezone.")
    timestamp = trade.executed_at_utc.astimezone(UTC).isoformat(timespec="seconds")
    return timestamp.removesuffix("+00:00") + "Z", f"{trade.broker}-{trade.source_row}"


def sort_ledger_rows(rows: Iterable[LedgerRow]) -> list[LedgerRow]:
    return sorted(rows, key=_ledger_order)


def _format_row(row: LedgerRow) -> dict[str, str]:
    trade = row.trade
    timestamp, trade_id = _ledger_order(row)
    return {
        "trade_id": trade_id,
        "broker": trade.broker,
        "executed_at_utc": timestamp,
        "ticker": trade.ticker,
        "side": trade.side,
        "quantity": format(trade.quantity, "f"),
        "price": format(trade.price, "f"),
        "currency": trade.currency,
        "fee": format(trade.fee, "f"),
        "price_usd": format(row.price_usd, ".4f"),
        "fee_usd": format(row.fee_usd, ".4f"),
        "fx_rate": format(row.fx_rate, ".6f"),
        "fx_date": row.fx_date.isoformat(),
        "source_file": trade.source_file,
        "source_row": str(trade.source_row),
    }


def write_ledger(path: Path, trades: Iterable[LedgerRow]) -> None:
    rows = [_format_row(row) for row in sort_ledger_rows(trades)]
    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=LEDGER_COLUMNS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
