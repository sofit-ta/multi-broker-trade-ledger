"""Command-line entry point for the trade ledger."""

import argparse
from pathlib import Path

from .broker_c import parse_broker_c
from .deduplication import deduplicate_trades
from .fx import convert_to_usd
from .ledger_csv import write_ledger
from .parsing import parse_broker_a, parse_broker_b


def main() -> None:
    parser = argparse.ArgumentParser(description="Merge broker exports into a USD trade ledger.")
    parser.add_argument("--input", type=Path, required=True, help="directory containing the broker exports")
    parser.add_argument("--out", type=Path, required=True, help="directory for the report CSVs")
    args = parser.parse_args()

    trades = []
    anomalies = []
    ledger_path = args.out / "ledger.csv"
    try:
        for filename, parse in (
            ("broker_a.csv", parse_broker_a),
            ("broker_b.csv", parse_broker_b),
            ("broker_c.json", parse_broker_c),
        ):
            parsed_trades, parsing_anomalies = parse(args.input / filename)
            trades.extend(parsed_trades)
            anomalies.extend(parsing_anomalies)

        trades, duplicates = deduplicate_trades(trades)
        anomalies.extend(duplicates)
        ledger_rows = convert_to_usd(trades)
        args.out.mkdir(parents=True, exist_ok=True)
        write_ledger(ledger_path, ledger_rows)
    except (OSError, ValueError) as error:
        parser.exit(1, f"Error: {error}\n")

    print(f"Wrote {len(ledger_rows)} trades to {ledger_path}. Found {len(anomalies)} input anomalies.")


if __name__ == "__main__":
    main()
