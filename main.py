## The main method for the app
from pathlib import Path
from database import get_connection, create_tables
from importer import Importer
from interface import main_menu

def main():
    connection = get_connection()
    try:
        create_tables(connection)
        main_menu(connection)
    finally:
        connection.close()

if __name__ == "__main__":
    main()
