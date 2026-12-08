import psycopg2

from src.account import Account
from src.company_account import CompanyAccount

DATABASE_URL = "postgresql://postgres:bank@localhost:5432/postgres"

_connection = None  # opened on the first use


def _execute(query, values=()):
    """Run one SQL query and return its rows (the only user of the connection)."""
    global _connection
    if _connection is None:
        _connection = psycopg2.connect(DATABASE_URL)
        cursor = _connection.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS accounts (
                account_number TEXT PRIMARY KEY,
                type           TEXT NOT NULL,
                first_name     TEXT,
                last_name      TEXT,
                pesel          TEXT,
                company_name   TEXT,
                nip            TEXT,
                balance        DOUBLE PRECISION NOT NULL
            )
        """)
        _connection.commit()
    cursor = _connection.cursor()
    cursor.execute(query, values)
    rows = cursor.fetchall() if cursor.description else []
    _connection.commit()
    return rows


def insert_account(account) -> None:
    """Insert a new account (one row of the table)."""
    if isinstance(account, Account):
        values = (account.account_number, "personal", account.first_name,
                  account.last_name, account.pesel, None, None, account.balance)
    else:
        values = (account.account_number, "company", None, None, None,
                  account.company_name, account.nip, account.balance)
    _execute(
        "INSERT INTO accounts "
        "(account_number, type, first_name, last_name, "
        "pesel, company_name, nip, balance) "
        "VALUES (%s, %s, %s, %s, %s, %s, %s, %s)",
        values,
    )


def update_balance(account) -> None:
    """Save the new balance of an account that is already in the table."""
    _execute("UPDATE accounts SET balance = %s WHERE account_number = %s",
             (account.balance, account.account_number))


def find_account(account_number: str):
    rows = _execute("SELECT * FROM accounts WHERE account_number = %s",
                    (account_number,))
    return _row_to_account(rows[0]) if rows else None


def all_accounts() -> list:
    rows = _execute("SELECT * FROM accounts ORDER BY account_number")
    return [_row_to_account(row) for row in rows]


def _row_to_account(row):
    (account_number, kind, first_name, last_name,
     pesel, company_name, nip, balance) = row
    if kind == "personal":
        account = Account(first_name, last_name, pesel)
    else:
        account = CompanyAccount(company_name, nip)
    # the constructor made a new account number: put the stored one back
    account.account_number = account_number
    account.balance = balance
    return account
