import csv
from dataclasses import replace
from datetime import UTC, date, datetime
from decimal import Decimal
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from ledger.ledger_csv import LedgerRow, write_ledger
from ledger.models import Trade


class LedgerCsvTests(TestCase):
    def test_writes_required_columns_and_sorts_by_utc_and_string_id(self):
        trade = Trade(
            broker="A",
            executed_at_utc=datetime(2026, 4, 1, tzinfo=UTC),
            ticker="AAPL",
            side="BUY",
            quantity=Decimal("8E+1"),
            price=Decimal("231.29"),
            currency="USD",
            fee=Decimal("1.00"),
            source_file="broker_a.csv",
            source_row=2,
            raw="04/01/2026,AAPL,BUY,80,231.29,1.00",
        )
        same_second = replace(
            trade,
            executed_at_utc=datetime.fromisoformat("2026-03-31T23:00:00.900-01:00"),
            source_row=10,
        )
        later = replace(trade, executed_at_utc=datetime(2026, 4, 2, tzinfo=UTC), source_row=3)
        rows_to_write = [
            LedgerRow(later, Decimal("1"), date(2026, 4, 2)),
            LedgerRow(trade, Decimal("1"), date(2026, 4, 1)),
            LedgerRow(same_second, Decimal("1"), date(2026, 4, 1)),
        ]

        with TemporaryDirectory() as directory:
            path = Path(directory) / "ledger.csv"
            write_ledger(path, rows_to_write)
            with path.open(encoding="utf-8", newline="") as file:
                header, *rows = csv.reader(file)

        self.assertEqual(
            header,
            "trade_id,broker,executed_at_utc,ticker,side,quantity,price,currency,fee,"
            "price_usd,fee_usd,fx_rate,fx_date,source_file,source_row".split(","),
        )
        self.assertEqual([row[0] for row in rows], ["A-10", "A-2", "A-3"])
        self.assertEqual(rows[0][2], "2026-04-01T00:00:00Z")
        self.assertEqual(
            rows[1],
            "A-2,A,2026-04-01T00:00:00Z,AAPL,BUY,80,231.29,USD,1.00,"
            "231.2900,1.0000,1.000000,2026-04-01,broker_a.csv,2".split(","),
        )
