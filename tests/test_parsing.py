from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from ledger.parsing import parse_broker_a, parse_broker_b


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


class BrokerBParsingTests(TestCase):
    def test_normalizes_european_fields_and_preserves_source_text(self):
        raw_row = "01.04.2026; asml.nl ;Buy;1,5;1 179,46;eur;82,80"
        with TemporaryDirectory() as directory:
            path = Path(directory) / "broker_b.csv"
            path.write_text(
                "Trade Date;Instrument;Direction;Quantity;Price;Currency;Fee\n"
                f"{raw_row}\n\n"
                "02.04.2026;BRK.B.US;Sell;2;500,00;USD\n",
                encoding="utf-8",
            )
            trades, anomalies = parse_broker_b(path)

        self.assertEqual(anomalies, [])
        self.assertEqual([trade.source_row for trade in trades], [2, 4])
        first, second = trades
        self.assertEqual(first.broker, "B")
        self.assertEqual(first.executed_at_utc, datetime(2026, 4, 1, tzinfo=UTC))
        self.assertEqual(first.ticker, "ASML")
        self.assertEqual(first.side, "BUY")
        self.assertEqual(first.quantity, Decimal("1.5"))
        self.assertEqual(first.price, Decimal("1179.46"))
        self.assertEqual(first.currency, "EUR")
        self.assertEqual(first.fee, Decimal("82.80"))
        self.assertEqual(first.source_file, "broker_b.csv")
        self.assertEqual(first.raw, raw_row)
        self.assertEqual(second.ticker, "BRK.B")
        self.assertEqual(second.fee, Decimal("0"))

    def test_records_broker_b_validation_errors(self):
        invalid_rows = [
            ("16.04.2026;ASML.NL;Buy;3;-5;EUR;2,50", "non_positive_price"),
            ("11.05.2026;SAP.DE;Buy;7;277,83;XYZ;2,50", "unknown_currency"),
            ("12.05.2026;;Sell;10;279,58;EUR;2,50", "missing_ticker"),
            ("12.05.2026;SAP.DE;Sell;10;279,58,1;EUR;2,50", "unparseable_number"),
        ]
        with TemporaryDirectory() as directory:
            path = Path(directory) / "broker_b.csv"
            path.write_text(
                "Trade Date;Instrument;Direction;Quantity;Price;Currency;Fee\n"
                + "\n".join(raw for raw, _ in invalid_rows)
                + "\n",
                encoding="utf-8",
            )
            trades, anomalies = parse_broker_b(path)

        self.assertEqual(trades, [])
        self.assertEqual(
            [(item.source_row, item.reason, item.raw) for item in anomalies],
            [(row, reason, raw) for row, (raw, reason) in enumerate(invalid_rows, start=2)],
        )
        self.assertTrue(all(item.source_file == "broker_b.csv" for item in anomalies))
