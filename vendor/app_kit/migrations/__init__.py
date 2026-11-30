"""SQL for a new app (MySQL 8, utf8mb4): the identity and notification tables.

An app copies these files into its own infra/db/migrations under its own next numbers; they run through the app's
checksum migration runner like any other migration.
"""
from pathlib import Path

HERE = Path(__file__).resolve().parent


def sql_files():
    """The migration files in order."""
    return sorted(HERE.glob('[0-9][0-9][0-9]_*.sql'))
