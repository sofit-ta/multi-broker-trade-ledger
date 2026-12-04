"""Match sales to the oldest available purchases for each ticker."""

from collections import defaultdict, deque
from collections.abc import Iterable
from dataclasses import dataclass
from decimal import Decimal

from .ledger_csv import LedgerRow, sort_ledger_rows
from .models import Anomaly


@dataclass
class BuyLot:
    quantity: Decimal
    price_usd: Decimal


@dataclass
class TickerPnl:
    ticker: str
    buys: int = 0
    sells: int = 0
    quantity_bought: Decimal = Decimal("0")
    quantity_sold: Decimal = Decimal("0")
    open_quantity: Decimal = Decimal("0")
    fees_usd: Decimal = Decimal("0")
    matched_pnl_usd: Decimal = Decimal("0")

    @property
    def realized_pnl_usd(self) -> Decimal:
        return self.matched_pnl_usd - self.fees_usd


def calculate_pnl(rows: Iterable[LedgerRow]) -> tuple[list[TickerPnl], list[Anomaly]]:
    trades_by_ticker: defaultdict[str, list[LedgerRow]] = defaultdict(list)
    for row in sort_ledger_rows(rows):
        trades_by_ticker[row.trade.ticker].append(row)

    summaries: list[TickerPnl] = []
    anomalies: list[Anomaly] = []
    for ticker in sorted(trades_by_ticker):
        summary, oversells = _calculate_ticker_pnl(ticker, trades_by_ticker[ticker])
        summaries.append(summary)
        anomalies.extend(oversells)
    return summaries, anomalies


def _calculate_ticker_pnl(
    ticker: str, rows: list[LedgerRow]
) -> tuple[TickerPnl, list[Anomaly]]:
    summary = TickerPnl(ticker)
    lots: deque[BuyLot] = deque()
    anomalies: list[Anomaly] = []

    for row in rows:
        trade = row.trade
        price_usd = row.price_usd
        summary.fees_usd += row.fee_usd

        if trade.side == "BUY":
            summary.buys += 1
            summary.quantity_bought += trade.quantity
            lots.append(BuyLot(trade.quantity, price_usd))
            continue

        summary.sells += 1
        summary.quantity_sold += trade.quantity
        remaining = trade.quantity
        while remaining > 0 and lots:
            lot = lots[0]
            matched = min(remaining, lot.quantity)
            summary.matched_pnl_usd += matched * (price_usd - lot.price_usd)
            remaining -= matched
            lot.quantity -= matched
            if lot.quantity == 0:
                lots.popleft()

        if remaining > 0:
            anomalies.append(
                Anomaly(trade.source_file, trade.source_row, "sell_exceeds_holdings", trade.raw)
            )

    summary.open_quantity = sum((lot.quantity for lot in lots), Decimal("0"))
    return summary, anomalies
