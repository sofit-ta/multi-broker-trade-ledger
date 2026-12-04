"""Read broker exports into validated trade records."""

import csv
from datetime import UTC, datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Literal

from .models import Anomaly, Trade


BROKER_A_REQUIRED_COLUMNS = {"Date", "Symbol", "Side", "Quantity", "Price"}
BROKER_B_REQUIRED_COLUMNS = {"Trade Date", "Instrument", "Direction", "Quantity", "Price", "Currency"}
SIDES: dict[str, Literal["BUY", "SELL"]] = {"BUY": "BUY", "SELL": "SELL"}
KNOWN_CURRENCIES = {"USD", "EUR", "PLN", "CHF", "GBP"}


def _parse_decimal(value: str, *, decimal_comma: bool) -> Decimal | None:
    if decimal_comma:
        value = "".join(value.split()).replace(",", ".")
    try:
        number = Decimal(value)
    except InvalidOperation:
        return None
    if not number.is_finite():
        return None
    return number


def _parse_trade(
    fields: dict[str, str],
    source_file: str,
    source_row: int,
    raw: str,
    *,
    broker: Literal["A", "B"],
) -> Trade | str:
    is_broker_b = broker == "B"
    if is_broker_b:
        date_text = fields.get("Trade Date", "")
        date_format = "%d.%m.%Y"
        ticker = fields.get("Instrument", "").rsplit(".", 1)[0].strip()
        side_text = fields.get("Direction", "")
        currency = fields.get("Currency", "").upper()
        fee_text = fields.get("Fee", "")
    else:
        date_text = fields.get("Date", "")
        date_format = "%m/%d/%Y"
        ticker = fields.get("Symbol", "")
        side_text = fields.get("Side", "")
        currency = "USD"
        fee_text = fields.get("Commission", "")

    try:
        executed_at = datetime.strptime(date_text, date_format)
    except ValueError:
        return "bad_date"

    if not ticker:
        return "missing_ticker"

    side = SIDES.get(side_text.upper())
    if side is None:
        return "bad_side"

    quantity = _parse_decimal(fields.get("Quantity", ""), decimal_comma=is_broker_b)
    if quantity is None:
        return "unparseable_number"
    if quantity <= 0:
        return "non_positive_quantity"

    price = _parse_decimal(fields.get("Price", ""), decimal_comma=is_broker_b)
    if price is None:
        return "unparseable_number"
    if price <= 0:
        return "non_positive_price"

    if currency not in KNOWN_CURRENCIES:
        return "unknown_currency"

    fee = _parse_decimal(fee_text or "0", decimal_comma=is_broker_b)
    if fee is None:
        return "unparseable_number"

    return Trade(
        broker=broker,
        executed_at_utc=executed_at.replace(tzinfo=UTC),
        ticker=ticker.upper(),
        side=side,
        quantity=quantity,
        price=price,
        currency=currency,
        fee=fee,
        source_file=source_file,
        source_row=source_row,
        raw=raw,
    )


def _parse_csv(
    path: Path, *, broker: Literal["A", "B"]
) -> tuple[list[Trade], list[Anomaly]]:
    if broker == "A":
        delimiter = ","
        required_columns = BROKER_A_REQUIRED_COLUMNS
    else:
        delimiter = ";"
        required_columns = BROKER_B_REQUIRED_COLUMNS

    trades: list[Trade] = []
    anomalies: list[Anomaly] = []
    source_file = path.name

    with path.open(encoding="utf-8-sig", newline="") as file:
        header = next(
            csv.reader([file.readline()], delimiter=delimiter, skipinitialspace=True, strict=True)
        )
        columns = [column.strip() for column in header]
        missing_columns = required_columns.difference(columns)
        if missing_columns:
            missing = ", ".join(sorted(missing_columns))
            raise ValueError(f"{source_file} is missing required columns: {missing}")

        for source_row, line in enumerate(file, start=2):
            if not line.strip():
                continue

            raw = line.rstrip("\r\n")
            try:
                values = next(
                    csv.reader([raw], delimiter=delimiter, skipinitialspace=True, strict=True)
                )
            except csv.Error:
                anomalies.append(Anomaly(source_file, source_row, "unparseable_number", raw))
                continue
            if len(values) > len(columns):
                anomalies.append(Anomaly(source_file, source_row, "unparseable_number", raw))
                continue

            fields = dict(zip(columns, (value.strip() for value in values)))
            result = _parse_trade(fields, source_file, source_row, raw, broker=broker)
            if isinstance(result, Trade):
                trades.append(result)
            else:
                anomalies.append(Anomaly(source_file, source_row, result, raw))

    return trades, anomalies


def parse_broker_a(path: Path) -> tuple[list[Trade], list[Anomaly]]:
    return _parse_csv(path, broker="A")


def parse_broker_b(path: Path) -> tuple[list[Trade], list[Anomaly]]:
    return _parse_csv(path, broker="B")
