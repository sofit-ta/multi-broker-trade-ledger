"""Command-line entry point for the trade ledger."""

import argparse
from pathlib import Path


def main() -> None:
    parser = argparse.ArgumentParser(description="Merge broker exports into a USD trade ledger.")
    parser.add_argument("--input", type=Path, required=True, help="directory containing the broker exports")
    parser.add_argument("--out", type=Path, required=True, help="directory for the report CSVs")
    parser.parse_args()
    parser.exit(1, "Trade processing is pending.\n")


if __name__ == "__main__":
    main()
