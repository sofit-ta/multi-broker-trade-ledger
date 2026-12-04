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

## 4. parcer for B broker - 15 minutes
Added a parcer for Broker B with reusing the parts of broker A parcer.
I added tests for the new format and checked that a row with currency `XYZ` is
recorded as `unknown_currency`. I also checked that Broker A still gives
the same results after sharing the code.

## NEXT STEPS
Write a Broker C parcer (separately from regular parcer as it is JSON, not CSV) and tests to it
