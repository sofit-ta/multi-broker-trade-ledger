# Multi-broker trade ledger

A Python CLI that merges trade exports from three brokers, converts prices and fees to USD, and calculates realized 
profit and loss using FIFO.

It uses Python 3.11 or later and the standard library. Extract the `data.zip` in the project folder.

Run `python3 -m ledger --input data/ --out output/`.

The command writes `ledger.csv`, `pnl.csv`, and `anomalies.csv` to `output/`.
