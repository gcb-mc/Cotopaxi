import pytest
from src import accounts
from src.accounts import ACCOUNTS, load_accounts, lookup_account

HEADER = "owner,account_type,account_number,balance_usd,notice\n"


def test_tool_reads_shipped_csv_with_exact_payload():
    assert accounts.DATA_FILE.is_file()
    assert len(ACCOUNTS) == 10
    assert lookup_account("Daniel M.") == {
        "owner": "Daniel M.",
        "account_type": "Savings",
        "account_number": "03176492",
        "balance_usd": 7840,
        "notice": "inactive",
    }


def test_lookup_ignores_case_and_whitespace_and_reports_unknown_owner():
    assert lookup_account("  michelle c. ")["account_number"] == "08364721"
    assert lookup_account("Nobody Q.") == {"error": "No account found for 'Nobody Q.'."}


def test_tool_reflects_the_csv_it_is_given(tmp_path):
    csv_file = tmp_path / "accounts.csv"
    csv_file.write_text(HEADER + "Test U.,Checking,00000042,17,active\n", encoding="utf-8")
    assert load_accounts(csv_file) == {
        "test u.": {
            "owner": "Test U.",
            "account_type": "Checking",
            "account_number": "00000042",
            "balance_usd": 17,
            "notice": "active",
        }
    }


@pytest.mark.parametrize("content,message", [
    ("owner,account_type,account_number,balance_usd\nA.,Checking,1,5\n", "missing column"),
    (HEADER + "A.,Checking,1,5,active\na.,Savings,2,6,active\n", "duplicate owner"),
    (HEADER + "A.,Checking,1,lots,active\n", "whole number"),
])
def test_invalid_csv_fails_loudly(tmp_path, content, message):
    csv_file = tmp_path / "accounts.csv"
    csv_file.write_text(content, encoding="utf-8")
    with pytest.raises(ValueError, match=message):
        load_accounts(csv_file)
