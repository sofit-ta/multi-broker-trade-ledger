from dataclasses import replace
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from unittest import TestCase

from ledger.deduplication import deduplicate_trades
from ledger.models import Anomaly, Trade


class DeduplicationTests(TestCase):
    def test_duplicates_use_kept_rows_and_an_inclusive_one_second_window(self):
        time = datetime(2026, 4, 2, 0, 0, 2, 500000, tzinfo=UTC)
        first = Trade(
            broker="C",
            executed_at_utc=time,
            ticker="AAPL",
            side="BUY",
            quantity=Decimal("2"),
            price=Decimal("10"),
            currency="USD",
            fee=Decimal("0"),
            source_file="broker_c.json",
            source_row=1,
            raw="first fill",
        )
        exact_copy = replace(first, source_row=2)
        one_second_earlier = replace(
            first, executed_at_utc=time - timedelta(seconds=1), source_row=3, raw="earlier fill"
        )
        just_outside_window = replace(
            first,
            executed_at_utc=time - timedelta(seconds=1, microseconds=1),
            source_row=4,
        )
        other_broker = replace(first, broker="B", source_file="broker_b.csv", source_row=2)
        one_second_later = replace(
            first, executed_at_utc=time + timedelta(seconds=1), source_row=5, raw="later fill"
        )

        kept, anomalies = deduplicate_trades(
            [first, exact_copy, one_second_earlier, just_outside_window, other_broker, one_second_later]
        )

        self.assertEqual(kept, [first, just_outside_window, other_broker])
        self.assertEqual(anomalies, [
            Anomaly("broker_c.json", 2, "duplicate", "first fill"),
            Anomaly("broker_c.json", 3, "duplicate", "earlier fill"),
            Anomaly("broker_c.json", 5, "duplicate", "later fill"),
        ])
