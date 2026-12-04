# notes by commits

## 1. initial setup - 10 minutes
Created a repo with all the initial files

## 2. ledger CSV output - 40 minutes
I started with `ledger.csv` file, so I knew what data each broker parser would need to provide.
Added the right structure in the ledger_csv file with the needed sorting as specified in the task.
I took one trade from Broker A and filled in the values by hand to write a test for the output.
The test checks the column order, UTC timestamp and decimal formatting, and sorting by trade ID when timestamps match.

## NEXT STEPS
Build the parser for Broker A. It will turn each valid CSV row into a trade
and keep the original line number and text for anomaly reporting.
