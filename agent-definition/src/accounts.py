"""Synthetic bank accounts and the lookup tool the hosted agent exposes to the model."""

from __future__ import annotations

import csv
from pathlib import Path

DATA_FILE = Path(__file__).resolve().parent / "data" / "synthetic_accounts.csv"
_COLUMNS = ("owner", "account_type", "account_number", "balance_usd", "notice")


def load_accounts(path: Path = DATA_FILE) -> dict[str, dict]:
    """Read the accounts CSV into records keyed by lower-cased owner name."""
    accounts: dict[str, dict] = {}
    with open(path, newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        missing = [column for column in _COLUMNS if column not in (reader.fieldnames or [])]
        if missing:
            raise ValueError(f"{path.name} is missing column(s): {', '.join(missing)}")
        for line, row in enumerate(reader, start=2):
            owner = row["owner"].strip()
            key = owner.lower()
            if key in accounts:
                raise ValueError(f"{path.name} line {line}: duplicate owner '{owner}'")
            try:
                balance = int(row["balance_usd"])
            except ValueError:
                raise ValueError(
                    f"{path.name} line {line}: balance_usd must be a whole number"
                ) from None
            accounts[key] = {
                "owner": owner,
                "account_type": row["account_type"].strip(),
                "account_number": row["account_number"].strip(),  # keep leading zeros
                "balance_usd": balance,
                "notice": row["notice"].strip(),
            }
    return accounts


ACCOUNTS = load_accounts()


def lookup_account(owner_name: str) -> dict:
    """Return the account for the identified owner, or an error payload."""
    record = ACCOUNTS.get(owner_name.strip().lower())
    if record is None:
        return {"error": f"No account found for '{owner_name}'."}
    return record


TOOL_SCHEMA = {
    "type": "function",
    "name": "lookup_account",
    "description": "Look up the bank account that belongs to the identified customer.",
    "parameters": {
        "type": "object",
        "properties": {
            "owner_name": {
                "type": "string",
                "description": "The identified customer's name, for example 'Michelle C.'",
            }
        },
        "required": ["owner_name"],
    },
}
