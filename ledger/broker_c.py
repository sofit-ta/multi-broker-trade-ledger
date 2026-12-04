"""Read Broker C's JSON orders and keep each fill's source text."""

import json
from collections.abc import Iterator
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path
from typing import Literal

from .models import Anomaly, Trade
from .validation import parse_amounts


DECODER = json.JSONDecoder(parse_float=Decimal)
SIDES: dict[str, Literal["BUY", "SELL"]] = {"BUY": "BUY", "B": "BUY", "SELL": "SELL", "S": "SELL"}


def _skip_whitespace(text: str, index: int) -> int:
    while index < len(text) and text[index] in " \t\r\n":
        index += 1
    return index


def _array_start(text: str, name: str) -> int:
    """Find the opening bracket of a named array in this object."""
    index = _skip_whitespace(text, 0) + 1  # Start after the opening brace.
    index = _skip_whitespace(text, index)
    while text[index] != "}":
        field, end = DECODER.raw_decode(text, index)
        colon = _skip_whitespace(text, end)
        value_start = _skip_whitespace(text, colon + 1)
        if field == name:
            if text[value_start] != "[":
                raise ValueError(f"'{name}' must be an array")
            return value_start

        _, end = DECODER.raw_decode(text, value_start)
        index = _skip_whitespace(text, end)
        if text[index] == ",":
            index = _skip_whitespace(text, index + 1)

    raise ValueError(f"Missing '{name}' array")


def _array_items(text: str, name: str) -> Iterator[tuple[object, str]]:
    index = _skip_whitespace(text, _array_start(text, name) + 1)
    while text[index] != "]":
        value, end = DECODER.raw_decode(text, index)
        # raw_decode tells us where the value ends, so we can keep its exact text.
        yield value, text[index:end]
        index = _skip_whitespace(text, end)
        if text[index] == ",":
            index = _skip_whitespace(text, index + 1)


def _as_text(value: object) -> str:
    return "" if value is None else str(value).strip()


def _parse_fill(
    order: dict[str, object], fill: object, source_file: str, source_row: int, raw: str
) -> Trade | str:
    if not isinstance(fill, dict):
        return "bad_date"

    date_text = _as_text(fill.get("executed_at"))
    try:
        executed_at = datetime.fromisoformat(date_text)
        if date_text == executed_at.date().isoformat():
            executed_at = executed_at.replace(tzinfo=UTC)
        if executed_at.tzinfo is None:
            return "bad_date"
        executed_at_utc = executed_at.astimezone(UTC)
    except (ValueError, OverflowError):
        return "bad_date"

    symbol = order.get("symbol")
    if not isinstance(symbol, str) or not symbol.strip():
        return "missing_ticker"

    side = SIDES.get(_as_text(order.get("side")).upper())
    if side is None:
        return "bad_side"

    currency = _as_text(order.get("currency")).upper()
    amounts = parse_amounts(
        _as_text(fill.get("quantity")),
        _as_text(fill.get("price")),
        currency,
        _as_text(fill.get("fee")),
    )
    if isinstance(amounts, str):
        return amounts
    quantity, price, fee = amounts

    return Trade(
        broker="C",
        executed_at_utc=executed_at_utc,
        ticker=symbol.strip().upper(),
        side=side,
        quantity=quantity,
        price=price,
        currency=currency,
        fee=fee,
        source_file=source_file,
        source_row=source_row,
        raw=raw,
    )


def parse_broker_c(path: Path) -> tuple[list[Trade], list[Anomaly]]:
    text = path.read_bytes().decode("utf-8-sig")
    source_file = path.name
    if not isinstance(DECODER.decode(text), dict):
        raise ValueError(f"{source_file} must contain a JSON object")

    trades: list[Trade] = []
    anomalies: list[Anomaly] = []
    source_row = 0
    for order, order_text in _array_items(text, "orders"):
        if not isinstance(order, dict):
            raise ValueError(f"Each order in {source_file} must be a JSON object")
        for fill, raw in _array_items(order_text, "fills"):
            source_row += 1
            result = _parse_fill(order, fill, source_file, source_row, raw)
            if isinstance(result, Trade):
                trades.append(result)
            else:
                anomalies.append(Anomaly(source_file, source_row, result, raw))

    return trades, anomalies
