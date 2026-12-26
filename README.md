# myfinanceapp

A personal finance app for the command line, written in Python with SQLite. It imports transactions from bank CSV exports, categorizes them, and reports on them by month.

## Features

- **Import:** reads a bank's CSV export, guesses which columns are which, and lets you confirm or change them. It handles a single amount column or separate debit and credit columns.
- **Safe re-imports:** importing replaces that account's transactions for the file's date range, so importing the same file twice doesn't create duplicates.
- **Categories:** each description is mapped to a category once, and later imports are categorized automatically. Matching is on the full description.
- **Change mappings:** moving a description to another category updates past transactions too.
- **Monthly report:** income, expenses, and transfers by category, with the transactions behind each total.

## Running it

It needs Python 3.10 or later and has no other dependencies.

1. Create a folder named `csvimports` next to `main.py` and put your CSV exports in it.
2. Run `python main.py`.
3. Create an account, then import your transactions.

Dates in the CSV need to be in `MM/DD/YYYY` format.

## Your data

Everything stays on your computer, in a `finance.db` file next to the code. That file and your CSV exports are listed in `.gitignore`, so they aren't committed.

## Files

| File | Purpose |
|---|---|
| `main.py` | Opens the database and starts the menu |
| `interface.py` | Menus and screens |
| `importer.py` | Reads and cleans a CSV file |
| `database.py` | Tables and queries |
