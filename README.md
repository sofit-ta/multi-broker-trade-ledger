# Multi-broker trade ledger

Requires Python 3.11 or later. No third-party packages are needed.

Place the three broker exports in `data/` and run `python3 -m ledger --input data/ --out output/`.

The CLI currently writes `output/ledger.csv` with prices and fees converted to USD.
