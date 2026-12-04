# notes by commits

## 1. initial setup - 10 minutes
Created a repo with all the initial files

## 2. ledger CSV output - 40 minutes
I started with `ledger.csv` file, so I knew what data each broker parser would need to provide.
Added the right structure in the ledger_csv file with the needed sorting as specified in the task.
I took one trade from Broker A and filled in the values by hand to write a test for the output.
The test checks the column order, UTC timestamp and decimal formatting, and sorting by trade ID when timestamps match.


## 3. parcer for A broker - 40 minutes
I wrote the parser for Broker A: added Trade and Anomaly models separatly and parcer file.
At first the parser couldn't find the `Date` column even though I could see it
in the file. I printed the header with `repr()`, looked up `\ufeff`, and learned
it was a UTF-8 BOM. Reading the file with `utf-8-sig` fixed it.
The tests for the parcer were added, I checked that the info is being changed correctly and the wrong rows are recorded
and are not breaking the flow.

## NEXT STEPS
Add a broker B parcer directly near Broker A parcer, as both of them are CSV + tests
