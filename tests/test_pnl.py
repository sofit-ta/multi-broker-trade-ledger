from dataclasses import replace
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from unittest import TestCase

from ledger.ledger_csv import LedgerRow
from ledger.models import Anomaly, Trade
from ledger.pnl import calculate_pnl


FIRST_BUY = Trade(
    broker="A",
    executed_at_utc=datetime(2026, 4, 1, tzinfo=UTC),
    ticker="AAPL",
    side="BUY",
    quantity=Decimal("2"),
    price=Decimal("10"),
    currency="USD",
    fee=Decimal("1"),
    source_file="broker_a.csv",
    source_row=2,
    raw="first buy",
)


def usd_row(trade: Trade) -> LedgerRow:
    return LedgerRow(trade, Decimal("1"), trade.executed_at_utc.date())


class FifoTests(TestCase):
    def test_matches_across_brokers_and_flags_oversell(self):
        second_buy = replace(
            FIRST_BUY, broker="B", source_file="broker_b.csv",
            executed_at_utc=datetime(2026, 4, 2, tzinfo=UTC),
            quantity=Decimal("3"), price=Decimal("12"),
        )
        first_sale = replace(
            FIRST_BUY, broker="C", source_file="broker_c.json", side="SELL",
            executed_at_utc=datetime(2026, 4, 3, tzinfo=UTC),
            quantity=Decimal("4"), price=Decimal("15"),
        )
        oversell = replace(
            first_sale, executed_at_utc=datetime(2026, 4, 4, tzinfo=UTC),
            quantity=Decimal("2"), price=Decimal("14"), source_row=3, raw="oversell",
        )
        later_buy = replace(
            FIRST_BUY, executed_at_utc=datetime(2026, 4, 5, tzinfo=UTC),
            quantity=Decimal("1"), source_row=4,
        )

        trades = [oversell, later_buy, second_buy, first_sale, FIRST_BUY]
        summaries, anomalies = calculate_pnl(usd_row(trade) for trade in trades)

        summary, = summaries
        self.assertEqual((summary.buys, summary.sells), (3, 2))
        self.assertEqual(summary.quantity_bought, Decimal("6"))
        self.assertEqual(summary.quantity_sold, Decimal("6"))
        self.assertEqual(summary.open_quantity, Decimal("1"))
        self.assertEqual(summary.fees_usd, Decimal("5"))
        self.assertEqual(summary.realized_pnl_usd, Decimal("13"))
        self.assertEqual(anomalies, [Anomaly("broker_c.json", 3, "sell_exceeds_holdings", "oversell")])

    def test_uses_string_trade_id_to_break_timestamp_ties(self):
        buy_a10 = replace(FIRST_BUY, source_row=10, price=Decimal("12"))
        sale = replace(
            FIRST_BUY,
            executed_at_utc=FIRST_BUY.executed_at_utc + timedelta(seconds=1),
            side="SELL", quantity=Decimal("1"), price=Decimal("15"), source_row=3,
        )

        summaries, anomalies = calculate_pnl([usd_row(sale), usd_row(FIRST_BUY), usd_row(buy_a10)])

        self.assertEqual(anomalies, [])
        self.assertEqual(summaries[0].matched_pnl_usd, Decimal("3"))
        self.assertEqual(summaries[0].open_quantity, Decimal("3"))
