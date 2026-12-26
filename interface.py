## The interface for the app

from pathlib import Path
from database import list_accounts, add_account, replace_transactions, add_category, list_uncategorized, list_categories, add_rule, apply_rules
from database import list_rules, update_rule, list_months, category_totals, category_detail
from importer import Importer
import sqlite3

# this file path is read once at app startup
csv_folder = Path(__file__).parent / 'csvimports'

# function to choose import file, returns file or None
def choose_file():

    # read files in specified file location, sorted for iteration
    files = sorted(csv_folder.glob('*.csv'))

    # bails if there are no files to choose from
    if not files:
        print('There are no files available for import in {}. ' \
        'If the folder has changed, restart the app.'.format(
            csv_folder)
            )
        return None

    # simple loop to enumerate files found and display them
    for number, file in enumerate(files, start=1):
        print('{}. {}'.format(number, file.name))


    # main interface loop, runs until reaching defined escape route
    user_choice = ''
    while True:
        user_choice = input(
            'Enter the file number you would like to import or enter C to cancel: ').strip().upper()
        if user_choice == 'C':
            return None
        else:
            try:
                chosen_file = int(user_choice)
                if chosen_file > len(files) or chosen_file < 1:
                    print('Error, invalid selection.')
                    continue
                return files[chosen_file - 1]
                
            except ValueError:
                print('Error, invalid selection.')

# function to choose account, returns database id for account or None
def choose_account(conn):

    # read account list
    accounts = list_accounts(conn)

    # bail if there are no accounts yet
    if not accounts:
        print('There are no accounts setup yet. Please create an account first.')
        return None

    # displays accounts in an enumerated list for users
    for number, account in enumerate(accounts, start=1):
        print('{}. {} {} {}'.format(number,
                                    account['account_name'],
                                    account['institution_name'],
                                    account['account_last4']))

    user_choice = ''

    # main interface loop, runs until reaching defined escape route
    while True:
        user_choice = input(
            'Enter the list number of the account you would like to choose or enter C to cancel: '
        ).strip().upper()
        if user_choice == 'C':
            return None
        else:
            try:
                chosen_account = int(user_choice)
                if chosen_account > len(accounts) or chosen_account < 1:
                    print('Error, invalid choice.')
                    continue
                return accounts[chosen_account - 1]['id']
            except ValueError:
                print('Error, invalid selection.')

def create_account(conn):

    name, institution, last4, account_type = '', '', '', ''

    account_types = {1: 'Checking',
                     2: 'Savings',
                     3: 'Investments',
                     4: 'Other Assets',
                     5: 'Credit Card',
                     6: 'Loan',
                     7: 'Other Liability'}

    print('Welcome to account setup.')




    name = input('Enter the account name: ').strip().upper()
    institution = input('Enter the institution name: ').strip().upper()
    last4 = input('Enter the last 4 digits of the account or card number: ').strip()

    for number, label in account_types.items():
        print('{}. {}'.format(number, label))

    while True:
        try:
            account_type = int(input('Enter number for account type: '))
            if account_type in account_types.keys():
                account_type = account_types[account_type]
                break

            else:
                print('Error, invalid input.')
                continue
        except ValueError:
            print('Error, invalid input.')

    while True:
        print('Creating account {} **{} at {} with type {}.'.format(
            name, last4, institution, account_type
        ))
        user_confirm = input('Enter Y to confirm, N to cancel: ')
        if user_confirm.strip().upper() == 'N':
            break
        elif user_confirm.strip().upper() == 'Y':
            new_id = add_account(conn, name, institution, last4, account_type)
            print('Account created.')
            return new_id
        
        else:
            print('Error, invalid input.')

def pick_header(headers, field):
    for number, header in enumerate(headers, start=1):
        print('{}. {}'.format(number, header))
    while True:
        user_choice = input('Enter the matching header number for {}, or 0 if no matches: '.format(field)).strip()
        if user_choice == '0':
            return None
        elif user_choice.isdigit() and int(user_choice) > 0 and int(user_choice) <= len(headers):
            return headers[int(user_choice) - 1]
        else:
            print('Error, invalid input')
            continue

def confirm_columns(headers, columns):
    fields = list(columns)
    while True:
        for number, field in enumerate(fields, start=1):
            print('{}. {}: {}'.format(number, field, columns[field] or '(None)'))
        user_choice = input('Enter a number to update mapping, enter Y to confirm, C to cancel: ').strip().upper()
        if user_choice == 'C':
            return None
        elif user_choice == 'Y':
            if columns['date'] and columns['description']:
                if columns['amount'] or (columns['debit'] and columns['credit']):
                    return columns
            print('You need a date, a description, and either an amount or both debit and credit.')
        elif user_choice.isdigit() and int(user_choice) > 0 and int(user_choice) <= len(columns):
            field = fields[int(user_choice) - 1]
            columns[field] = pick_header(headers, field)
        else:
            print('Error, invalid selection.')



def import_transactions(conn):
    print('Welcome to transaction import wizard.')

    file = choose_file()
    if file is None:
        return None
    account = choose_account(conn)
    if account is None:
        return None
    data = Importer(file)
    columns = confirm_columns(data.headers, data.est_columns())
    if columns is None:
        return None
    clean_data = data.clean_rows(columns)
    start, end = data.detect_date_range(clean_data)
    accounts = list_accounts(conn)
    account_details = next((a for a in accounts if a['id'] == account), None)
    while True:
        print('All transaction data will be deleted and replaced for {} {} at {} between {} and {}'.format(
            account_details['account_name'], account_details['account_last4'], account_details['institution_name'], start, end
        ))
        data_prev = clean_data[0:10]
        for row in data_prev:
            print('{} | {} | {:.2f}'.format(
                row['date'], row['description'], row['amount']/100
            ))
        user_choice = input('Confirm transaction import [Y/N]: ').strip().upper()
        match user_choice:
            case 'N':
                print('Aborted.')
                return None
            case 'Y':
                replace_transactions(conn, account, start, end, clean_data)
                apply_rules(conn)
                print('Transactions successfully loaded.')
                break
            case _:
                print('Error, invalid input.')

def create_category(conn):
    name, ctype = '', ''

    c_types = {
        '1': 'Income',
        '2': 'Expense',
        '3': 'Transfers'
    }

    while True:
        name = input('Enter new category name: ').strip()
        for number, label in c_types.items():
            print('{}. {}'.format(number, label))
        while True:
            ctype = input('Enter the number for the type of category you are creating: ').strip()
            match ctype:
                case '1':
                    ctype = 'Income'
                    break

                case '2':
                    ctype = 'Expense'
                    break

                case '3':
                    ctype = 'Transfers'
                    break

                case _:
                    print('Error, invalid input.')

        while True:
            print('A new category {} of type {} will be created.'.format(name, ctype))
            user_choice = input('Confirm [Y/N]: ').strip().upper()
            match user_choice:
                case 'N':
                    print('Aborted.')
                    return None
                case 'Y':
                    try:
                        new_id = add_category(conn, name, ctype)
                        print('New category created.')
                        return new_id
                    except sqlite3.IntegrityError:
                        print('Category already exists.')
                        break

                case _:
                    print('Error, invalid choice.')

def categorize_transactions(conn):
    print('Welcome to transaction categorizer.')

    for desc, times, amt in list_uncategorized(conn):
        while True:
            print('{} | seen {} times | total {:,.2f}'.format(desc, times, amt / 100))

            categories = list_categories(conn)
            for number, category in enumerate(categories, start=1):
                print('{}: {} ({})'.format(number, category['category_name'], category['category_type']))

            user_choice = input('Enter a category number, N for new, S to skip, Q to quit: ').strip().upper()

            if user_choice == 'Q':
                return None
            elif user_choice == 'S':
                break
            elif user_choice == 'N':
                cid = create_category(conn)
                if cid is None:
                    continue
            elif user_choice.isdigit() and 1 <= int(user_choice) <= len(categories):
                cid = categories[int(user_choice) - 1]['id']
            else:
                print('Error, invalid choice.')
                continue

            add_rule(conn, cid, desc)
            apply_rules(conn)
            print('Rule added and applied.')
            break

# function to choose a category, returns database id for category or None
def choose_category(conn):
    while True:
        categories = list_categories(conn)
        for number, category in enumerate(categories, start=1):
            print('{}. {} ({})'.format(number, category['category_name'], category['category_type']))

        user_choice = input('Enter a category number, N for new, C to cancel: ').strip().upper()
        if user_choice == 'C':
            return None
        elif user_choice == 'N':
            return create_category(conn)
        elif user_choice.isdigit() and 1 <= int(user_choice) <= len(categories):
            return categories[int(user_choice) - 1]['id']
        else:
            print('Error, invalid choice.')

# function to review the descriptions mapped to a category and move them to another
def change_mappings(conn):
    print('Choose the category to review.')
    cid = choose_category(conn)
    if cid is None:
        return None

    while True:
        # read fresh each time so a moved description drops off the list
        rules = list_rules(conn, cid)
        if not rules:
            print('There are no descriptions mapped to this category.')
            return None

        for number, rule in enumerate(rules, start=1):
            print('{}. {} | seen {} times'.format(number, rule['match_text'], rule['times']))

        user_choice = input('Enter a description number to move it, C to go back: ').strip().upper()
        if user_choice == 'C':
            return None
        elif user_choice.isdigit() and 1 <= int(user_choice) <= len(rules):
            rule = rules[int(user_choice) - 1]
            print('Choose the new category for {}.'.format(rule['match_text']))
            new_cid = choose_category(conn)
            if new_cid is None:
                continue
            update_rule(conn, rule['id'], new_cid)
            apply_rules(conn)
            print('Mapping changed and applied.')
        else:
            print('Error, invalid choice.')

# function to choose a month that has activity, returns YYYY-MM or None
def choose_month(conn):
    months = list_months(conn)
    if not months:
        print('There are no transactions to report on yet.')
        return None

    for number, month in enumerate(months, start=1):
        print('{}. {}'.format(number, month))

    while True:
        user_choice = input('Enter a month number, C to cancel: ').strip().upper()
        if user_choice == 'C':
            return None
        elif user_choice.isdigit() and 1 <= int(user_choice) <= len(months):
            return months[int(user_choice) - 1]
        else:
            print('Error, invalid choice.')

# function to show totals by category for a month, with drilldown into each one
def monthly_report(conn):
    month = choose_month(conn)
    if month is None:
        return None

    totals = category_totals(conn, month)

    # groups by category type, uncategorized activity has no type
    sections = [('Income', 'Income'), ('Expense', 'Expenses'), ('Transfers', 'Transfers'), (None, 'Uncategorized')]
    subtotals = {}

    while True:
        print()
        print('Report for {}'.format(month))

        # keeps rows in the order they are numbered on screen
        shown = []
        for ctype, label in sections:
            rows = [row for row in totals if row['category_type'] == ctype]
            subtotals[ctype] = sum(row['total'] for row in rows)
            if not rows:
                continue
            print()
            print(label)
            for row in rows:
                shown.append(row)
                print('{:>4}. {:<32}{:>5}{:>14,.2f}'.format(
                    len(shown), row['category_name'] or 'Uncategorized', row['times'], row['total'] / 100
                ))
            print('{:<43}{:>14,.2f}'.format('      Total ' + label, subtotals[ctype] / 100))

        print()
        print('{:<43}{:>14,.2f}'.format('Net (income and expenses only)', (subtotals['Income'] + subtotals['Expense']) / 100))
        print()

        user_choice = input('Enter a number to see its transactions, C to go back: ').strip().upper()
        if user_choice == 'C':
            return None
        elif user_choice.isdigit() and 1 <= int(user_choice) <= len(shown):
            row = shown[int(user_choice) - 1]
            print()
            print('{} for {}'.format(row['category_name'] or 'Uncategorized', month))
            for item in category_detail(conn, month, row['category_id']):
                print('{} | {} | {:,.2f}'.format(item['activity_date'], item['description'], item['amount'] / 100))
            input('Press Enter to return to the report: ')
        else:
            print('Error, invalid choice.')

def main_menu(conn):

    menu_options = {
        '1': 'Create Account',
        '2': 'Import Transactions',
        '3': 'Create Category',
        '4': 'Categorize Transactions',
        '5': 'Change Category Mappings',
        '6': 'Monthly Report',
        '9': 'Exit'
    }

    while True:

        for number, label in menu_options.items():
            print('{}. {}'.format(number, label))
        
        user_choice = input('Enter menu option to proceed: ').strip()
        match user_choice:
            case '1':
                create_account(conn)

            case '2':
                import_transactions(conn)

            case '3':
                create_category(conn)

            case '4':
                categorize_transactions(conn)

            case '5':
                change_mappings(conn)

            case '6':
                monthly_report(conn)

            case '9':
                print('Goodbye...')
                break

            case _:
                print('Error, invalid choice.')
                