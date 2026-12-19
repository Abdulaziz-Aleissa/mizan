"""Generate Mizan's synthetic demo data.

Everything produced here is fictional: an invented Riyadh design studio,
invented clients, invented amounts. No real financial data is used anywhere
in this project. Run: python data/generate_demo.py
"""

from __future__ import annotations

import csv
import random
from datetime import date, timedelta
from pathlib import Path

random.seed(42)
HERE = Path(__file__).parent

CLIENTS = ["Noor Retail Group", "شركة الأفق للتجارة", "Falcon Logistics", "مقهى سدرة", "Rimal Real Estate", "شركة واحة التقنية"]
SUPPLIERS = ["مطبعة النور", "Desert Print Co", "مكتبة جرير للأعمال", "TechZone Supplies"]


def demo_rows() -> list[tuple[date, str, float]]:
    rows: list[tuple[date, str, float]] = []
    start = date(2026, 7, 1)
    for month_offset in range(6):
        year = start.year + (start.month - 1 + month_offset) // 12
        month = (start.month - 1 + month_offset) % 12 + 1
        base = date(year, month, 1)
        growth = 1 + month_offset * 0.06

        # Client income: 3-5 invoices a month, growing slowly.
        for i in range(random.randint(3, 5)):
            client = random.choice(CLIENTS)
            amount = round(random.uniform(4_000, 16_000) * growth, 2)
            label = random.choice([
                f"Invoice payment - {client}",
                f"دفعة فاتورة - {client}",
                f"تحويل وارد {client}",
                f"Client retainer {client}",
            ])
            rows.append((base + timedelta(days=random.randint(2, 26)), label, amount))

        # Fixed monthly costs.
        rows.append((base + timedelta(days=1), "إيجار مكتب - حي الياسمين", -6_500.00))
        rows.append((base + timedelta(days=4), "SEC electricity bill - شركة الكهرباء", -round(random.uniform(380, 720), 2)))
        rows.append((base + timedelta(days=5), "STC Business internet فاتورة انترنت", -399.00))
        rows.append((base + timedelta(days=6), "Adobe Creative Cloud subscription", -199.00))
        rows.append((base + timedelta(days=6), "اشتراك Microsoft 365", -149.00))
        rows.append((base + timedelta(days=27), "رواتب موظفين - Salaries transfer", -18_500.00))
        rows.append((base + timedelta(days=27), "GOSI التأمينات الاجتماعية", -1_665.00))

        # Variable costs.
        for _ in range(random.randint(2, 4)):
            rows.append((base + timedelta(days=random.randint(3, 27)),
                         random.choice(["وقود محطة الدريس", "Fuel - Aldrees station", "Uber trip مشوار عمل"]),
                         -round(random.uniform(90, 320), 2)))
        for _ in range(random.randint(1, 3)):
            rows.append((base + timedelta(days=random.randint(3, 27)),
                         random.choice(["Meta Ads campaign", "إعلانات سناب شات", "Google Ads"]),
                         -round(random.uniform(400, 1_800), 2)))
        for _ in range(random.randint(1, 3)):
            supplier = random.choice(SUPPLIERS)
            rows.append((base + timedelta(days=random.randint(3, 27)),
                         random.choice([f"شراء مستلزمات - {supplier}", f"Office supplies - {supplier}"]),
                         -round(random.uniform(250, 2_400), 2)))
        rows.append((base + timedelta(days=random.randint(8, 24)),
                     random.choice(["ضيافة عملاء - مقهى", "Team lunch غداء فريق", "Restaurant client meeting"]),
                     -round(random.uniform(180, 650), 2)))
        rows.append((base + timedelta(days=15), "رسوم بنكية شهرية - Bank charges", -57.50))

    # A duplicate charge and one unusually large expense, so the anomalies
    # panel has something real to find in the demo.
    rows.append((date(2026, 10, 14), "Adobe Creative Cloud subscription", -199.00))
    rows.append((date(2026, 10, 14), "Adobe Creative Cloud subscription", -199.00))
    rows.append((date(2026, 11, 9), "شراء أجهزة - TechZone Supplies", -14_750.00))

    rows.sort(key=lambda r: r[0])
    return rows


TRAINING: list[tuple[str, str]] = [
    ("Invoice payment - Noor Retail Group", "Sales Income"),
    ("دفعة فاتورة عميل", "Sales Income"),
    ("تحويل وارد من عميل", "Sales Income"),
    ("Client retainer monthly", "Sales Income"),
    ("مبيعات متجر إلكتروني", "Sales Income"),
    ("POS sales settlement", "Sales Income"),
    ("إيجار مكتب شهري", "Rent"),
    ("Office rent payment", "Rent"),
    ("إيجار مستودع", "Rent"),
    ("SEC electricity bill", "Utilities"),
    ("فاتورة كهرباء", "Utilities"),
    ("STC internet bill", "Utilities"),
    ("فاتورة مياه", "Utilities"),
    ("رواتب موظفين", "Salaries"),
    ("Salaries transfer WPS", "Salaries"),
    ("مسير رواتب", "Salaries"),
    ("Adobe Creative Cloud subscription", "Software & Subscriptions"),
    ("اشتراك Microsoft 365", "Software & Subscriptions"),
    ("AWS hosting invoice", "Software & Subscriptions"),
    ("اشتراك برنامج محاسبة", "Software & Subscriptions"),
    ("Meta Ads campaign", "Marketing"),
    ("إعلانات سناب شات", "Marketing"),
    ("Google Ads payment", "Marketing"),
    ("تسويق مؤثرين", "Marketing"),
    ("وقود محطة", "Transport"),
    ("Fuel station payment", "Transport"),
    ("Uber trip", "Transport"),
    ("توصيل شحنة أرامكس", "Transport"),
    ("ضيافة عملاء مقهى", "Food & Hospitality"),
    ("Team lunch restaurant", "Food & Hospitality"),
    ("طلبات طعام مكتب", "Food & Hospitality"),
    ("GOSI التأمينات الاجتماعية", "Government Fees"),
    ("رسوم سجل تجاري", "Government Fees"),
    ("ZATCA VAT payment ضريبة القيمة المضافة", "Government Fees"),
    ("رسوم بنكية شهرية", "Banking Fees"),
    ("Bank charges and fees", "Banking Fees"),
    ("عمولة تحويل", "Banking Fees"),
    ("شراء مستلزمات مكتبية", "Inventory & Supplies"),
    ("Office supplies purchase", "Inventory & Supplies"),
    ("شراء بضاعة مورد", "Inventory & Supplies"),
    ("أتعاب محاسب قانوني", "Professional Services"),
    ("Legal consultant fee", "Professional Services"),
    ("استشارات تسويقية", "Professional Services"),
    ("Payment from client for design work", "Sales Income"),
    ("حوالة واردة من عميل", "Sales Income"),
    ("Monthly office lease payment", "Rent"),
    ("دفعة إيجار شهرية", "Rent"),
    ("Supplier payment for materials", "Inventory & Supplies"),
    ("دفعة مورد", "Inventory & Supplies"),
    ("Electricity and water utilities", "Utilities"),
    ("فاتورة جوال أعمال", "Utilities"),
    ("Payroll for staff", "Salaries"),
    ("بدلات موظفين", "Salaries"),
    ("Cloud software subscription renewal", "Software & Subscriptions"),
    ("تجديد اشتراك منصة", "Software & Subscriptions"),
    ("Social media advertising spend", "Marketing"),
    ("حملة إعلانية ممولة", "Marketing"),
    ("Delivery and shipping costs", "Transport"),
    ("مصاريف شحن وتوصيل", "Transport"),
]


def main() -> None:
    with open(HERE / "demo_statement.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["Date", "Description", "Amount"])
        for d, desc, amount in demo_rows():
            writer.writerow([d.isoformat(), desc, f"{amount:.2f}"])

    with open(HERE / "training_transactions.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["description", "category"])
        writer.writerows(TRAINING)

    print("Wrote demo_statement.csv and training_transactions.csv (synthetic data)")


if __name__ == "__main__":
    main()
