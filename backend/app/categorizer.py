"""Transaction categorization: transparent rules first, ML second.

Design choice: keyword rules (Arabic + English) handle the obvious, auditable
cases with high confidence. A TF-IDF + logistic-regression classifier trained
on the bundled labeled sample generalizes to descriptions the rules miss.
Anything the model is unsure about falls back to "Other" rather than guessing
— for money data, an honest "Other" beats a confident wrong label.
"""

from __future__ import annotations

import csv
import os
from pathlib import Path

# Ordered: first match wins, so put specific categories before generic ones.
RULES: list[tuple[str, tuple[str, ...]]] = [
    ("Government Fees", ("gosi", "التأمينات", "zatca", "ضريبة", "سجل تجاري", "رسوم حكومية", "وزارة")),
    ("Banking Fees", ("bank charges", "رسوم بنكية", "عمولة تحويل", "bank fee", "رسوم تحويل")),
    ("Salaries", ("رواتب", "salaries", "salary", "مسير رواتب", "wps")),
    ("Rent", ("إيجار", "ايجار", "rent")),
    ("Utilities", ("كهرباء", "electricity", "فاتورة مياه", "water bill", "stc", "انترنت", "internet", "اتصالات")),
    ("Software & Subscriptions", ("subscription", "اشتراك", "adobe", "microsoft 365", "aws", "hosting", "saas", "برنامج محاسبة")),
    ("Marketing", ("ads", "إعلانات", "اعلانات", "تسويق", "marketing", "campaign")),
    ("Transport", ("وقود", "fuel", "uber", "careem", "كريم", "أرامكس", "aramex", "توصيل", "مشوار")),
    ("Food & Hospitality", ("ضيافة", "مقهى", "restaurant", "lunch", "غداء", "طعام", "coffee")),
    ("Professional Services", ("أتعاب", "استشارات", "consultant", "legal", "محاسب قانوني")),
    ("Inventory & Supplies", ("مستلزمات", "supplies", "بضاعة", "شراء أجهزة", "مطبعة", "قرطاسية")),
    ("Sales Income", ("invoice payment", "دفعة فاتورة", "تحويل وارد", "retainer", "مبيعات", "sales settlement")),
]

MODEL_CONFIDENCE_THRESHOLD = 0.45


def _training_path() -> Path | None:
    env = os.environ.get("MIZAN_TRAINING_CSV")
    candidates = [
        Path(env) if env else None,
        Path(__file__).resolve().parents[2] / "data" / "training_transactions.csv",
        Path("/app/data/training_transactions.csv"),
    ]
    for candidate in candidates:
        if candidate and candidate.exists():
            return candidate
    return None


class Categorizer:
    def __init__(self) -> None:
        self._model = None
        self._train()

    def _train(self) -> None:
        path = _training_path()
        if path is None:
            return
        with open(path, encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        if len(rows) < 10:
            return
        # Imported lazily so rule-only deployments stay light.
        from sklearn.feature_extraction.text import TfidfVectorizer
        from sklearn.linear_model import LogisticRegression
        from sklearn.pipeline import Pipeline

        self._model = Pipeline([
            # Character n-grams cope well with Arabic morphology and typos.
            ("tfidf", TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), lowercase=True)),
            ("clf", LogisticRegression(max_iter=1000, C=10)),
        ])
        self._model.fit([r["description"] for r in rows], [r["category"] for r in rows])

    def categorize(self, description: str, amount: float) -> tuple[str, float, str]:
        """Return (category, confidence, source)."""
        text = description.lower()
        for category, keywords in RULES:
            if any(keyword in text for keyword in keywords):
                return category, 0.95, "rule"

        if self._model is not None:
            probabilities = self._model.predict_proba([description])[0]
            best = int(probabilities.argmax())
            confidence = float(probabilities[best])
            if confidence >= MODEL_CONFIDENCE_THRESHOLD:
                return str(self._model.classes_[best]), round(confidence, 3), "model"

        # Last resort: direction of money flow is still useful signal.
        return ("Income" if amount > 0 else "Other"), 0.30, "fallback"
