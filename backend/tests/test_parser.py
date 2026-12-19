import pytest

from app.parser import parse_amount, parse_date, parse_statement_csv


def test_signed_amount_format():
    result = parse_statement_csv(
        "Date,Description,Amount\n"
        "2026-01-05,Invoice payment,5000.00\n"
        "2026-01-06,إيجار مكتب,-6500.00\n"
    )
    assert result.skipped == 0
    assert [r.amount for r in result.rows] == [5000.00, -6500.00]


def test_debit_credit_columns():
    result = parse_statement_csv(
        "Transaction Date,Details,Debit,Credit\n"
        "05/01/2026,Client payment,,12000\n"
        "06/01/2026,Rent,6500,\n"
    )
    assert [r.amount for r in result.rows] == [12000.00, -6500.00]


def test_arabic_headers_and_digits():
    result = parse_statement_csv(
        "التاريخ,الوصف,المبلغ\n"
        "2026-01-05,دفعة فاتورة,٥٠٠٠\n"
        "2026-01-06,وقود,-٢٥٠٫٥٠\n"
    )
    assert [r.amount for r in result.rows] == [5000.00, -250.50]


def test_semicolon_delimiter_and_parenthesized_negative():
    result = parse_statement_csv(
        "Date;Description;Amount\n"
        "2026-01-05;Bank charges;(57.50)\n"
    )
    assert result.rows[0].amount == -57.50


def test_bad_rows_are_skipped_not_fatal():
    result = parse_statement_csv(
        "Date,Description,Amount\n"
        "not-a-date,Ghost,100\n"
        "2026-01-05,Real,100\n"
        "2026-01-06,Zero,0\n"
    )
    assert len(result.rows) == 1
    assert result.skipped == 2


def test_unknown_headers_raise():
    with pytest.raises(ValueError):
        parse_statement_csv("Foo,Bar\n1,2\n")


def test_parse_amount_variants():
    assert parse_amount("SAR 3,000.00") == 3000.00
    assert parse_amount("(1,250.50)") == -1250.50
    assert parse_amount("75-") == -75.00
    assert parse_amount("") is None
    assert parse_amount("n/a") is None


def test_parse_date_variants():
    assert parse_date("2026-01-05").isoformat() == "2026-01-05"
    assert parse_date("05/01/2026").isoformat() == "2026-01-05"
    assert parse_date("05-01-2026").isoformat() == "2026-01-05"
    assert parse_date("garbage") is None
