from dataclasses import replace
from datetime import date, datetime
from decimal import Decimal
from io import BytesIO
from unittest import TestCase
from unittest.mock import patch
from urllib.parse import parse_qs, urlparse

from ledger.fx import convert_to_usd
from ledger.models import Trade


TRADE = Trade(
    broker="C",
    executed_at_utc=datetime.fromisoformat("2026-04-04T00:30:00+02:00"),
    ticker="AZN",
    side="BUY",
    quantity=Decimal("2"),
    price=Decimal("100"),
    currency="GBP",
    fee=Decimal("2"),
    source_file="broker_c.json",
    source_row=10,
    raw="fill",
)


class FxTests(TestCase):
    def test_batch_uses_prior_rate_and_keeps_full_precision(self):
        response = BytesIO(
            b'{"rates":{"2026-04-02":{"USD":1.17,"GBP":0.83},'
            b'"2026-04-06":{"USD":1.2,"GBP":0.85}}}'
        )
        eur_trade = replace(TRADE, currency="EUR", source_row=11)
        with patch("ledger.fx.urlopen", return_value=response) as request:
            gbp, eur = convert_to_usd([TRADE, eur_trade])

        request.assert_called_once()
        url = urlparse(request.call_args.args[0])
        self.assertTrue(url.path.endswith("..2026-04-03"))
        self.assertEqual(parse_qs(url.query), {"base": ["EUR"], "symbols": ["GBP,USD"]})
        self.assertEqual(gbp.fx_date, date(2026, 4, 2))
        self.assertEqual(gbp.fx_rate, Decimal("1.17") / Decimal("0.83"))
        self.assertEqual(gbp.price_usd, TRADE.price * gbp.fx_rate)
        self.assertEqual(gbp.fee_usd, TRADE.fee * gbp.fx_rate)
        self.assertEqual(eur.fx_rate, Decimal("1.17"))
        self.assertEqual(eur.price_usd, Decimal("117"))

    def test_usd_trade_does_not_need_a_request(self):
        with patch("ledger.fx.urlopen") as request:
            row, = convert_to_usd([replace(TRADE, currency="USD")])

        request.assert_not_called()
        self.assertEqual(row.fx_date, date(2026, 4, 3))
        self.assertEqual(row.fx_rate, Decimal("1"))
        self.assertEqual(row.price_usd, TRADE.price)
        self.assertEqual(row.fee_usd, TRADE.fee)
