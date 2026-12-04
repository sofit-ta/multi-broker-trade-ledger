from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from ledger.broker_c import parse_broker_c
from ledger.models import Anomaly


class BrokerCParsingTests(TestCase):
    def test_reads_fills_in_order_and_keeps_original_json_text(self):
        buy = (
            '{"executed_at":"2026-04-02T00:15:00+02:00",\r\n'
            ' "quantity":"2.50", "price":104.9800000000000001, "note":"a ], b {"}'
        )
        bad_quantity = '{ "executed_at": "2026-04-02T01:00:00Z", "quantity": "1O", "price": 105 }'
        sell = '{"executed_at":"2026-04-02T01:30:00Z","quantity":"1","price":106,"fee":0.20}'
        document = (
            '{"metadata":{"orders":[]},"orders":['
            '{"symbol":" azn ","side":" b ","currency":" gbp ","metadata":{"fills":[]},"fills":['
            f'{buy}, {bad_quantity}'
            ']},'
            '{"symbol":"AZN","side":"S","currency":"GBP","fills":['
            f'{sell}'
            ']}]}'
        )
        with TemporaryDirectory() as directory:
            path = Path(directory) / "broker_c.json"
            path.write_bytes(document.encode("utf-8"))
            trades, anomalies = parse_broker_c(path)

        self.assertEqual([trade.source_row for trade in trades], [1, 3])
        first, last = trades
        self.assertEqual(first.broker, "C")
        self.assertEqual(first.source_file, "broker_c.json")
        self.assertEqual(first.ticker, "AZN")
        self.assertEqual(first.side, "BUY")
        self.assertEqual(first.currency, "GBP")
        self.assertEqual(first.executed_at_utc, datetime(2026, 4, 1, 22, 15, tzinfo=UTC))
        self.assertEqual(first.quantity, Decimal("2.50"))
        self.assertEqual(first.price, Decimal("104.9800000000000001"))
        self.assertEqual(first.fee, Decimal("0"))
        self.assertEqual(first.raw, buy)
        self.assertEqual(last.side, "SELL")
        self.assertEqual(last.fee, Decimal("0.20"))
        self.assertEqual(last.raw, sell)
        self.assertEqual(anomalies, [Anomaly("broker_c.json", 2, "unparseable_number", bad_quantity)])

    def test_flags_unknown_side_and_invalid_date(self):
        valid_fill = '{"executed_at":"2026-04-02","quantity":"1","price":105}'
        invalid_date = '{"executed_at":"2026-04-02T01:00:00","quantity":"1","price":105}'
        document = (
            '{"orders":['
            '{"symbol":"AZN","side":"hold","currency":"GBP","fills":['
            f'{valid_fill}'
            ']},'
            '{"symbol":"AZN","side":"buy","currency":"GBP","fills":['
            f'{invalid_date}, {valid_fill}'
            ']}]}'
        )
        with TemporaryDirectory() as directory:
            path = Path(directory) / "broker_c.json"
            path.write_text(document, encoding="utf-8")
            trades, anomalies = parse_broker_c(path)

        self.assertEqual([trade.source_row for trade in trades], [3])
        self.assertEqual(trades[0].executed_at_utc, datetime(2026, 4, 2, tzinfo=UTC))
        self.assertEqual(anomalies, [
            Anomaly("broker_c.json", 1, "bad_side", valid_fill),
            Anomaly("broker_c.json", 2, "bad_date", invalid_date),
        ])
