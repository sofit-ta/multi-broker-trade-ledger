"""Remove duplicate trades in source order."""

from collections.abc import Iterable
from datetime import datetime, timedelta
from decimal import Decimal

from .models import Anomaly, Trade


ONE_SECOND = timedelta(seconds=1)


def deduplicate_trades(trades: Iterable[Trade]) -> tuple[list[Trade], list[Anomaly]]:
    kept: list[Trade] = []
    anomalies: list[Anomaly] = []
    kept_times: dict[tuple[str, str, str, Decimal, Decimal], list[datetime]] = {}

    for trade in trades:
        key = (trade.broker, trade.ticker, trade.side, trade.quantity, trade.price)
        times = kept_times.setdefault(key, [])
        if any(abs(trade.executed_at_utc - time) <= ONE_SECOND for time in times):
            anomalies.append(Anomaly(trade.source_file, trade.source_row, "duplicate", trade.raw))
            continue

        times.append(trade.executed_at_utc)
        kept.append(trade)

    return kept, anomalies
