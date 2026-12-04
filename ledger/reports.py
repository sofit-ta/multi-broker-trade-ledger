"""Write the profit and loss and anomaly reports."""

import csv
from collections.abc import Iterable
from pathlib import Path

from .models import Anomaly
from .pnl import TickerPnl


def write_pnl(path: Path, summaries: Iterable[TickerPnl]) -> None:
    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow((
            "ticker", "buys", "sells", "quantity_bought", "quantity_sold",
            "realized_pnl_usd", "fees_usd", "open_quantity",
        ))
        for summary in summaries:
            writer.writerow((
                summary.ticker,
                summary.buys,
                summary.sells,
                format(summary.quantity_bought, "f"),
                format(summary.quantity_sold, "f"),
                format(summary.realized_pnl_usd, ".2f"),
                format(summary.fees_usd, ".2f"),
                format(summary.open_quantity, "f"),
            ))


def write_anomalies(path: Path, anomalies: Iterable[Anomaly]) -> None:
    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(("source_file", "source_row", "reason", "raw"))
        for anomaly in anomalies:
            writer.writerow((anomaly.source_file, anomaly.source_row, anomaly.reason, anomaly.raw))
