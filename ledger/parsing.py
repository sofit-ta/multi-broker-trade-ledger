"""Read broker exports into validated trade records."""

import csv
from datetime import UTC, datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Literal

from .models import Anomaly, Trade


BROKER_A_REQUIRED_COLUMNS = {"Date", "Symbol", "Side", "Quantity", "Price"}
BROKER_A_SIDES: dict[str, Literal["BUY", "SELL"]] = {"BUY": "BUY", "SELL": "SELL"}


def _parse_decimal(value: str) -> Decimal | None:
    try:
        number = Decimal(value)
    except InvalidOperation:
        return None
    if not number.is_finite():
        return None
    return number


def _parse_broker_a_row(
    fields: dict[str, str], source_file: str, source_row: int, raw: str
) -> Trade | str:
    try:
        executed_at = datetime.strptime(fields.get("Date", ""), "%m/%d/%Y")
    except ValueError:
        return "bad_date"

    ticker = fields.get("Symbol", "").upper()
    if not ticker:
        return "missing_ticker"

    side = BROKER_A_SIDES.get(fields.get("Side", "").upper())
    if side is None:
        return "bad_side"

    quantity = _parse_decimal(fields.get("Quantity", ""))
    if quantity is None:
        return "unparseable_number"
    if quantity <= 0:
        return "non_positive_quantity"

    price = _parse_decimal(fields.get("Price", ""))
    if price is None:
        return "unparseable_number"
    if price <= 0:
        return "non_positive_price"

    fee = _parse_decimal(fields.get("Commission") or "0")
    if fee is None:
        return "unparseable_number"

    return Trade(
        broker="A",
        executed_at_utc=executed_at.replace(tzinfo=UTC),
        ticker=ticker,
        side=side,
        quantity=quantity,
        price=price,
        currency="USD",
        fee=fee,
        source_file=source_file,
        source_row=source_row,
        raw=raw,
    )


def parse_broker_a(path: Path) -> tuple[list[Trade], list[Anomaly]]:
    trades: list[Trade] = []
    anomalies: list[Anomaly] = []
    source_file = path.name

    with path.open(encoding="utf-8-sig", newline="") as file:
        header = next(csv.reader([file.readline()], skipinitialspace=True, strict=True))
        columns = [column.strip() for column in header]
        missing_columns = BROKER_A_REQUIRED_COLUMNS.difference(columns)
        if missing_columns:
            missing = ", ".join(sorted(missing_columns))
            raise ValueError(f"{source_file} is missing required columns: {missing}")

        for source_row, line in enumerate(file, start=2):
            if not line.strip():
                continue

            raw = line.rstrip("\r\n")
            try:
                values = next(csv.reader([raw], skipinitialspace=True, strict=True))
            except csv.Error:
                anomalies.append(Anomaly(source_file, source_row, "unparseable_number", raw))
                continue
            if len(values) > len(columns):
                anomalies.append(Anomaly(source_file, source_row, "unparseable_number", raw))
                continue

            fields = dict(zip(columns, (value.strip() for value in values)))
            result = _parse_broker_a_row(fields, source_file, source_row, raw)
            if isinstance(result, Trade):
                trades.append(result)
            else:
                anomalies.append(Anomaly(source_file, source_row, result, raw))

    return trades, anomalies
