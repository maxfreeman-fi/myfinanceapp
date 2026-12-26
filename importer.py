## The import infrastructure for the app

import csv
from pathlib import Path
from datetime import datetime
from decimal import Decimal

# Column name guessing
column_names = {
    'date': ['date', 'transaction_date', 'post_date', 'posting_date'],
    'description': ['description', 'memo', 'payee', 'details'],
    'amount': ['amount'],
    'debit': ['debit'],
    'credit': ['credit'],
}


class Importer:

    # Constructor
    def __init__(self, file_path):
        self.file_path = Path(file_path)
        self.headers = []
        self.rows = []
        self.load()

    # Loads headers and rows using csv library
    def load(self):
        with open(self.file_path, mode="r", encoding="utf-8-sig") as file:
            reader = csv.DictReader(file)
            self.headers = list(reader.fieldnames)
            self.rows = list(reader)

    # Guess column uses
    def est_columns(self):
        guesses = {}
        for field, names in column_names.items():
            guesses[field] = None
            for header in self.headers:
                if header.strip().lower() in names:
                    guesses[field] = header
                    break
        return guesses

    # detect date range for delete and re-add
    def detect_date_range(self, cleaned_rows):
        dates = [row['date'] for row in cleaned_rows]
        return min(dates), max(dates)

    # clean the rows to just what we require
    def clean_rows(self, columns):
        cleaned = []
        for row in self.rows:
            # sets datetime inline
            parsed_date = datetime.strptime(row[columns['date']], '%m/%d/%Y').date()

            # identifies how transaction amounts are conveyed
            if columns['amount']:
                money_in, money_out = row[columns['amount']], ''
            else:
                money_in, money_out = row[columns['credit']], row[columns['debit']]

            # formats transaction amounts
            money_in = Decimal(money_in.replace('$','').replace(',','').strip() or '0')
            money_out = Decimal(money_out.replace('$','').replace(',','').strip() or '0')

            # builds a cleaned transactions object
            cleaned.append({
                'date': parsed_date,
                'description': row[columns['description']],
                'amount': int((money_in - money_out) * 100),
            })
        return cleaned
