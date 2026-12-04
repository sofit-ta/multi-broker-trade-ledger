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

## 5.parcer for C broker and duplication checker - 25 minutes
I added a separate parser for Broker C because it uses JSON. Each order can have several fills. 
I counted the fills across all orders and kept their original text for the anomalies report.
I added the duplicate check for all three brokers. It keeps the first matching trade and flags copies up to 1s apart. 
I tested exact copies and the one-second boundary. 

## 6. FX converter - 20 minutes
I converted prices and fees to USD using one Frankfurter request. If a
trade date had no rate, I used the latest earlier rate.
I ran the CLI on the provided files and got the `ledger.csv`.

## 7. FIFO and final reports - 40 minutes
I calculated profit and loss for each ticker by matching sales with the oldest available purchases. 
I tested partial sales and oversells. An oversell stays in the ledger and is also recorded in `anomalies.csv`.
I ran the CLI on the provided files and checked all three reports.

## NEXT STEPS
I would add more tests, e.g. test that runs the full CLI on small examples from all three brokers and 
checks the three output files. I would use fixed exchange rates in that test so it can run offline
