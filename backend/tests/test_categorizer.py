from app.categorizer import Categorizer

categorizer = Categorizer()


def test_arabic_rules():
    assert categorizer.categorize("إيجار مكتب - حي الياسمين", -6500)[0] == "Rent"
    assert categorizer.categorize("رواتب موظفين", -18500)[0] == "Salaries"
    assert categorizer.categorize("دفعة فاتورة - شركة الأفق", 9000)[0] == "Sales Income"


def test_english_rules():
    assert categorizer.categorize("Adobe Creative Cloud subscription", -199)[0] == "Software & Subscriptions"
    assert categorizer.categorize("GOSI contribution", -1665)[0] == "Government Fees"
    assert categorizer.categorize("Bank charges monthly", -57.5)[0] == "Banking Fees"


def test_rule_confidence_and_source():
    category, confidence, source = categorizer.categorize("Office rent", -6500)
    assert (category, source) == ("Rent", "rule")
    assert confidence >= 0.9


def test_unknown_falls_back_by_direction():
    category, confidence, source = categorizer.categorize("zxqw vbnm kjhg", -100)
    assert category in {"Other", "Income"} or source == "model"
    if source == "fallback":
        assert category == "Other"
        assert confidence < 0.5
