"""Synthetic bank accounts and the lookup tool the hosted agent exposes to the model."""

from __future__ import annotations

# name, account type, account number, balance (USD), notice
_ROWS = [
    ("Linda B.", "Checking", "01234578", 4210, "active"),
    ("Marcus T.", "Savings", "01749263", 12850, "active"),
    ("Rachel K.", "Checking", "02385147", 1635, "active"),
    ("Daniel M.", "Savings", "03176492", 7840, "inactive"),
    ("Sophia R.", "Checking", "04629315", 5920, "active"),
    ("James P.", "Checking", "05281764", 875, "active"),
    ("Nicole S.", "Savings", "06413829", 21450, "active"),
    ("Kevin L.", "Checking", "07192536", 3280, "inactive"),
    ("Michelle C.", "Savings", "08364721", 9640, "active"),
    ("Robert H.", "Checking", "09527138", 2765, "active"),
]

ACCOUNTS = {
    name.lower(): {
        "owner": name,
        "account_type": kind,
        "account_number": number,
        "balance_usd": balance,
        "notice": notice,
    }
    for name, kind, number, balance, notice in _ROWS
}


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
