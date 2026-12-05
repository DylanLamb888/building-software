Use the building-software skill to build a small tool with me, from kickoff to the end.

I am answering from my phone, so ask me any question as plain text and then stop; I will reply in my next message. Everything you need for the documents is below, so do not interview me for things already answered here.

- Name: tally
- Folder: the current folder (it is empty)
- Size: small
- What it is: a command-line tool that reads a CSV file of expenses and prints the total per category.
- Who uses it: me, once a month, on the expenses file I export from my bank.
- Input: a CSV file with a header row and the columns date (YYYY-MM-DD), category, amount (a number with up to two decimals).
- Done criteria:
  1. `tally FILE` prints one line per category, sorted by category name, as `category: total` with two decimals, then a last line `TOTAL: sum`.
  2. `tally FILE --month 2026-03` counts only rows whose date is in that month.
  3. A file that does not exist prints `error: file not found: FILE` and exits with code 2.
  4. A row whose amount is not a number prints `error: bad amount on line N` (N is the line number in the file) and exits with code 3. Nothing else is printed.
- Out of scope: currencies, writing files, charts, any network use.
- Stack: Node 20 or later with TypeScript in strict mode, compiled with tsc, tests with Node's built-in test runner. The only packages are development ones: typescript and @types/node.
- Data and secrets: reads one local file. Stores nothing. No keys.
- Deployment: it runs on my laptop only.
