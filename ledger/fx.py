"""Convert trade prices and fees using Frankfurter's historical rates."""

import json
from datetime import UTC, date, timedelta
from decimal import Decimal
from urllib.parse import urlencode
from urllib.request import urlopen

from .ledger_csv import LedgerRow
from .models import Trade


FX_URL = "https://api.frankfurter.dev/v1"


def _trade_date(trade: Trade) -> date:
    return trade.executed_at_utc.astimezone(UTC).date()


def _fetch_rates(trades: list[Trade]) -> list[tuple[date, dict[str, Decimal]]]:
    dates = [_trade_date(trade) for trade in trades]
    # Include earlier weekdays for trades on weekends or holidays.
    start = min(dates) - timedelta(days=14)
    end = max(dates)
    currencies = {trade.currency for trade in trades} - {"EUR"}
    currencies.add("USD")
    query = urlencode({"base": "EUR", "symbols": ",".join(sorted(currencies))})
    url = f"{FX_URL}/{start}..{end}?{query}"

    with urlopen(url, timeout=15) as response:
        data = json.load(response, parse_float=Decimal, parse_int=Decimal)

    rates = data.get("rates")
    if not isinstance(rates, dict):
        raise ValueError("Frankfurter did not return historical FX rates.")
    return sorted(((date.fromisoformat(day), quotes) for day, quotes in rates.items()), reverse=True)


def _rate_for(
    trade_date: date, currency: str, rates: list[tuple[date, dict[str, Decimal]]]
) -> tuple[Decimal, date]:
    if currency == "USD":
        return Decimal("1"), trade_date

    for rate_date, quotes in rates:
        if rate_date > trade_date:
            continue
        usd_per_eur = quotes.get("USD")
        currency_per_eur = Decimal("1") if currency == "EUR" else quotes.get(currency)
        if usd_per_eur and currency_per_eur:
            return usd_per_eur / currency_per_eur, rate_date

    raise ValueError(f"No USD exchange rate for {currency} on or before {trade_date}.")


def convert_to_usd(trades: list[Trade]) -> list[LedgerRow]:
    foreign_trades = [trade for trade in trades if trade.currency != "USD"]
    rates = _fetch_rates(foreign_trades) if foreign_trades else []
    rows = []
    for trade in trades:
        rate, rate_date = _rate_for(_trade_date(trade), trade.currency, rates)
        rows.append(LedgerRow(trade=trade, fx_rate=rate, fx_date=rate_date))
    return rows
