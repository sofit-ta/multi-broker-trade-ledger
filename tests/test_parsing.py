from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from ledger.parsing import parse_broker_a


class BrokerAParsingTests(TestCase):
    def test_normalizes_values_and_keeps_physical_row_numbers(self):
        raw_row = "04/02/2026, aapl , sell , 2.5 , 236.37 , "
        with TemporaryDirectory() as directory:
            path = Path(directory) / "broker_a.csv"
            path.write_bytes(
                (
                    "Date,Symbol,Side,Quantity,Price,Commission\r\n"
                    "04/01/2026,AAPL,BUY,80,231.29,1.00\r\n"
                    "\r\n"
                    "  \r\n"
                    f"{raw_row}\r\n"
                ).encode("utf-8-sig")
            )
            trades, anomalies = parse_broker_a(path)

        self.assertEqual(anomalies, [])
        self.assertEqual([trade.source_row for trade in trades], [2, 5])
        self.assertEqual(trades[0].fee, Decimal("1.00"))
        trade = trades[1]
        self.assertEqual(trade.broker, "A")
        self.assertEqual(trade.ticker, "AAPL")
        self.assertEqual(trade.side, "SELL")
        self.assertEqual(trade.executed_at_utc, datetime(2026, 4, 2, tzinfo=UTC))
        self.assertEqual(trade.quantity, Decimal("2.5"))
        self.assertEqual(trade.price, Decimal("236.37"))
        self.assertEqual(trade.currency, "USD")
        self.assertEqual(trade.fee, Decimal("0"))
        self.assertEqual(trade.source_file, "broker_a.csv")
        self.assertEqual(trade.raw, raw_row)

    def test_logs_bad_rows_and_keeps_reading(self):
        invalid_rows = [
            ("13/45/2026,NVDA,BUY,12,148.24,1.00", "bad_date"),
            ("04/01/2026,,BUY,12,148.24,1.00", "missing_ticker"),
            ("04/01/2026,NVDA,other,12,148.24,1.00", "bad_side"),
            ("04/01/2026,AAPL,BUY,0,249.38,1.00", "non_positive_quantity"),
            ("04/01/2026,NVDA,BUY,12,-1,1.00", "non_positive_price"),
            ("04/01/2026,NVDA,BUY,12,148.24,NaN", "unparseable_number"),
            ('"unclosed quote', "unparseable_number"),
        ]
        with TemporaryDirectory() as directory:
            path = Path(directory) / "broker_a.csv"
            path.write_text(
                "Date,Symbol,Side,Quantity,Price,Commission\n"
                + "\n".join(raw for raw, _ in invalid_rows)
                + "\n04/01/2026,AAPL,BUY,2,231.29\n",
                encoding="utf-8",
            )
            trades, anomalies = parse_broker_a(path)

        self.assertEqual([trade.source_row for trade in trades], [9])
        self.assertEqual(trades[0].fee, Decimal("0"))
        self.assertEqual(
            [(item.source_row, item.reason, item.raw) for item in anomalies],
            [(row, reason, raw) for row, (raw, reason) in enumerate(invalid_rows, start=2)],
        )
        self.assertTrue(all(item.source_file == "broker_a.csv" for item in anomalies))
