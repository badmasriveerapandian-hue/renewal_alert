"""Renewal Alert Module 5: Data Storage, CSV Reports, and Error Handling.

Filename: data_manager.py

This module serves as the central storage engine, validation layer, and
custom CSV report generator for the Renewal Alert personal reminder and
expense management system. It integrates seamlessly with Modules 1 through 4:
- Module 1: Main application & unified dashboard
- Module 2: Household Expenses (household_expenses.csv)
- Module 3: Reminder Centre (data/reminders.csv via load_records,
            append_record, save_records contract)
- Module 4: Prepaid Recharge Centre (prepaid_records.csv,
            recharge_history.csv, payments.csv)
"""

import calendar
import csv
import math
import os
import shutil
import tempfile
from collections import defaultdict
from datetime import date, datetime, timedelta


# ==============================================================================
# 1. STORAGE CONFIGURATION & SCHEMA REGISTRY (ALIGNED WITH MODULES 1-4)
# ==============================================================================

DATA_DIR = "data"
REPORTS_DIR = "reports"
BACKUP_DIR = os.path.join(DATA_DIR, "backups")
DATE_FORMAT = "%Y-%m-%d"
MONTH_FORMAT = "%Y-%m"

# Exact file paths and field names matching Modules 2, 3, and 4
DATASET_CONFIG = {
    "expenses": {
        "file_path": "household_expenses.csv",
        "fieldnames": [
            "Date",
            "Category",
            "Description",
            "Amount",
            "Payment Status",
            "Due Date",
        ],
        "id_field": None,
        "id_prefix": "",
        "description": "Household Expenses (Module 2)",
    },
    "reminders": {
        "file_path": os.path.join(DATA_DIR, "reminders.csv"),
        "fieldnames": [
            "reminder_id",
            "title",
            "category",
            "due_date",
            "frequency",
            "amount",
            "status",
        ],
        "id_field": "reminder_id",
        "id_prefix": "R",
        "description": "Subscriptions and Personal Reminders (Module 3)",
    },
    "prepaid": {
        "file_path": "prepaid_records.csv",
        "fieldnames": [
            "record_id",
            "service_name",
            "service_category",
            "recharge_date",
            "recharge_amount",
            "balance",
            "validity_days",
            "expiry_date",
        ],
        "id_field": "record_id",
        "id_prefix": "",
        "description": "Prepaid Service Records (Module 4)",
    },
    "recharge_history": {
        "file_path": "recharge_history.csv",
        "fieldnames": [
            "transaction_id",
            "service_name",
            "recharge_date",
            "recharge_amount",
        ],
        "id_field": "transaction_id",
        "id_prefix": "",
        "description": "Prepaid Recharge History (Module 4)",
    },
    "payments": {
        "file_path": "payments.csv",
        "fieldnames": [
            "payment_id",
            "date",
            "category",
            "description",
            "amount",
        ],
        "id_field": "payment_id",
        "id_prefix": "",
        "description": "Payment History Log (Module 4)",
    },
}

# Domain constants matching Modules 2, 3, and 4
EXPENSE_CATEGORIES = [
    "Milk and Dairy",
    "Gas Cylinder",
    "Electricity",
    "Water",
    "Groceries",
    "Rent",
    "Internet and Telephone",
    "Household Maintenance",
    "Other Household Expenses",
]

REMINDER_CATEGORIES = [
    "subscription",
    "mobile recharge",
    "dth recharge",
    "personal",
]
REMINDER_FREQUENCIES = ["one-time", "monthly", "yearly"]
REMINDER_STATUSES = ["pending", "done"]


# ==============================================================================
# 2. INPUT VALIDATION & ERROR HANDLING UTILITIES
# ==============================================================================

def parse_iso_date(raw_value):
    """Safely parse a YYYY-MM-DD string into a datetime.date object."""
    if not isinstance(raw_value, str):
        return None
    text = raw_value.strip()
    try:
        parsed = datetime.strptime(text, DATE_FORMAT).date()
        return parsed if text == parsed.isoformat() else None
    except (ValueError, TypeError):
        return None


def parse_month_string(raw_value):
    """Safely parse a YYYY-MM string into (year, month) integers."""
    if not isinstance(raw_value, str):
        return None
    text = raw_value.strip()
    try:
        parsed = datetime.strptime(text, MONTH_FORMAT)
        if len(text) == 7 and text[4] == "-":
            return parsed.year, parsed.month
        return None
    except (ValueError, TypeError):
        return None


def parse_safe_float(raw_value, allow_zero=True):
    """Convert numeric input to a finite float, returning None if invalid."""
    try:
        number = float(str(raw_value).strip())
        if not math.isfinite(number):
            return None
        if allow_zero and number < 0:
            return None
        if not allow_zero and number <= 0:
            return None
        return round(number, 2)
    except (ValueError, TypeError):
        return None


def validate_single_record(dataset_name, record, existing_ids=None):
    """Validate a single dictionary record against its dataset schema."""
    if dataset_name not in DATASET_CONFIG:
        raise ValueError(f"Unknown dataset '{dataset_name}'.")
    if not isinstance(record, dict):
        raise ValueError("Record must be a dictionary.")

    config = DATASET_CONFIG[dataset_name]
    expected_fields = config["fieldnames"]

    if set(record.keys()) != set(expected_fields):
        raise ValueError(
            f"Columns for '{dataset_name}' do not match expected schema: "
            f"{', '.join(expected_fields)}"
        )

    cleaned = {}
    for key in expected_fields:
        val = record.get(key)
        if val is None:
            cleaned[key] = ""
        elif isinstance(val, (int, float)):
            if not math.isfinite(val):
                raise ValueError(f"Field '{key}' must be a finite number.")
            cleaned[key] = f"{val:.2f}" if isinstance(val, float) else str(val)
        elif isinstance(val, str):
            cleaned[key] = val.strip()
        else:
            raise ValueError(f"Unsupported data type in field '{key}'.")

    # Dataset-specific strict validation rules
    if dataset_name == "reminders":
        for key in expected_fields:
            if not cleaned[key]:
                raise ValueError(f"Reminder field '{key}' cannot be empty.")

        rem_id = cleaned["reminder_id"]
        if (
            not rem_id.startswith("R")
            or not rem_id[1:].isascii()
            or not rem_id[1:].isdigit()
        ):
            raise ValueError("Reminder ID must start with 'R' followed by digits.")

        if existing_ids is not None:
            if rem_id in existing_ids:
                raise ValueError(f"Duplicate reminder ID '{rem_id}' detected.")
            existing_ids.add(rem_id)

        if cleaned["category"] not in REMINDER_CATEGORIES:
            raise ValueError(f"Invalid reminder category: '{cleaned['category']}'.")
        if cleaned["frequency"] not in REMINDER_FREQUENCIES:
            raise ValueError(f"Invalid reminder frequency: '{cleaned['frequency']}'.")
        if cleaned["status"] not in REMINDER_STATUSES:
            raise ValueError(f"Invalid reminder status: '{cleaned['status']}'.")
        if parse_iso_date(cleaned["due_date"]) is None:
            raise ValueError(f"Invalid reminder due date: '{cleaned['due_date']}'.")

        amt = parse_safe_float(cleaned["amount"], allow_zero=True)
        if amt is None:
            raise ValueError("Reminder amount must be a finite non-negative number.")
        cleaned["amount"] = f"{amt:.2f}"

    elif dataset_name == "expenses":
        if parse_iso_date(cleaned["Date"]) is None:
            raise ValueError(f"Invalid expense date: '{cleaned['Date']}'.")
        if not cleaned["Category"]:
            raise ValueError("Expense category cannot be empty.")
        if not cleaned["Description"]:
            raise ValueError("Expense description cannot be empty.")
        amt = parse_safe_float(cleaned["Amount"], allow_zero=False)
        if amt is None:
            raise ValueError("Expense amount must be greater than zero.")
        cleaned["Amount"] = f"{amt:.2f}"
        if cleaned["Payment Status"] not in ("Paid", "Unpaid"):
            raise ValueError("Payment Status must be 'Paid' or 'Unpaid'.")
        if cleaned["Due Date"] and parse_iso_date(cleaned["Due Date"]) is None:
            raise ValueError(f"Invalid expense due date: '{cleaned['Due Date']}'.")

    elif dataset_name == "prepaid":
        for req in ("record_id", "service_name", "recharge_date", "expiry_date"):
            if not cleaned[req]:
                raise ValueError(f"Prepaid field '{req}' cannot be empty.")
        if parse_iso_date(cleaned["recharge_date"]) is None:
            raise ValueError("Invalid prepaid recharge date.")
        if parse_iso_date(cleaned["expiry_date"]) is None:
            raise ValueError("Invalid prepaid expiry date.")
        r_amt = parse_safe_float(cleaned["recharge_amount"], allow_zero=False)
        bal = parse_safe_float(cleaned["balance"], allow_zero=True)
        if r_amt is None or bal is None or bal > r_amt:
            raise ValueError("Invalid prepaid recharge amount or balance.")
        cleaned["recharge_amount"] = f"{r_amt:.2f}"
        cleaned["balance"] = f"{bal:.2f}"

    elif dataset_name == "recharge_history":
        if parse_iso_date(cleaned["recharge_date"]) is None:
            raise ValueError("Invalid recharge history date.")
        r_amt = parse_safe_float(cleaned["recharge_amount"], allow_zero=False)
        if r_amt is None:
            raise ValueError("Invalid recharge history amount.")
        cleaned["recharge_amount"] = f"{r_amt:.2f}"

    elif dataset_name == "payments":
        if parse_iso_date(cleaned["date"]) is None:
            raise ValueError("Invalid payment date.")
        p_amt = parse_safe_float(cleaned["amount"], allow_zero=True)
        if p_amt is None:
            raise ValueError("Invalid payment amount.")
        cleaned["amount"] = f"{p_amt:.2f}"

    return cleaned


def validate_dataset_records(dataset_name, records):
    """Validate an entire list of records for a given dataset."""
    if not isinstance(records, list):
        raise ValueError(f"Expected a list of records for '{dataset_name}'.")
    seen_ids = set()
    validated = []
    for row in records:
        validated.append(validate_single_record(dataset_name, row, seen_ids))
    return validated


# ==============================================================================
# 3. CORE STORAGE CONTRACT (REQUIRED BY MODULE 3 & MODULE 4)
# ==============================================================================

def ensure_storage_ready(dataset_name=None):
    """Create directories and initialize CSV headers if files are missing."""
    os.makedirs(DATA_DIR, exist_ok=True)
    os.makedirs(REPORTS_DIR, exist_ok=True)

    targets = [dataset_name] if dataset_name else list(DATASET_CONFIG.keys())
    for name in targets:
        if name not in DATASET_CONFIG:
            raise ValueError(f"Unknown dataset '{name}'.")
        config = DATASET_CONFIG[name]
        file_path = config["file_path"]
        parent = os.path.dirname(os.path.abspath(file_path))
        os.makedirs(parent, exist_ok=True)

        if not os.path.exists(file_path) or os.path.getsize(file_path) == 0:
            with open(file_path, "w", newline="", encoding="utf-8") as handle:
                writer = csv.DictWriter(handle, fieldnames=config["fieldnames"])
                writer.writeheader()


def load_records(dataset_name):
    """Load and validate all records for a dataset.

    Contract matches Module 3:
    - Returns a list of dicts when valid.
    - Returns [] if file is empty or newly created.
    - Raises FileNotFoundError, PermissionError, UnicodeDecodeError,
      csv.Error, ValueError, or OSError on failure so callers can handle cleanly.
    """
    if dataset_name not in DATASET_CONFIG:
        raise ValueError(f"Unknown dataset '{dataset_name}'.")

    config = DATASET_CONFIG[dataset_name]
    file_path = config["file_path"]
    expected_fields = config["fieldnames"]

    if not os.path.exists(file_path):
        return []

    with open(file_path, "r", newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle, strict=True)
        if reader.fieldnames is None:
            return []
        if reader.fieldnames != expected_fields:
            raise ValueError(
                f"CSV header mismatch in {file_path}. "
                f"Expected {expected_fields}, found {reader.fieldnames}."
            )
        raw_rows = list(reader)

    return validate_dataset_records(dataset_name, raw_rows)


def append_record(dataset_name, row):
    """Validate and safely append a single record to a dataset CSV.

    Contract matches Module 3:
    - Validates the new row against existing records (checking duplicate IDs).
    - Writes atomically via save_records to guarantee file integrity.
    - Returns True on success, False on failure.
    """
    if dataset_name not in DATASET_CONFIG:
        return False

    try:
        existing = load_records(dataset_name)
        combined = existing + [dict(row)]
        return save_records(dataset_name, combined)
    except (OSError, csv.Error, ValueError, TypeError) as error:
        print(f"Storage error while appending to '{dataset_name}': {error}")
        return False


def save_records(dataset_name, rows):
    """Validate and atomically rewrite all records for a dataset CSV.

    Contract matches Module 3:
    - Uses a temporary file in the target folder + os.replace() to prevent
      partial writes or data corruption if interrupted.
    - Returns True on success, False on failure.
    """
    if dataset_name not in DATASET_CONFIG:
        return False

    try:
        validated_rows = validate_dataset_records(dataset_name, rows)
        config = DATASET_CONFIG[dataset_name]
        file_path = config["file_path"]
        folder = os.path.dirname(os.path.abspath(file_path))
        os.makedirs(folder, exist_ok=True)

        with tempfile.TemporaryDirectory(dir=folder) as temp_dir:
            temp_file = os.path.join(temp_dir, os.path.basename(file_path))
            with open(temp_file, "w", newline="", encoding="utf-8") as handle:
                writer = csv.DictWriter(handle, fieldnames=config["fieldnames"])
                writer.writeheader()
                writer.writerows(validated_rows)
            os.replace(temp_file, file_path)
        return True
    except (OSError, csv.Error, ValueError, TypeError) as error:
        print(f"Storage error while saving '{dataset_name}': {error}")
        return False


def safe_load_all_datasets():
    """Load all 5 project datasets safely without crashing on missing/corrupt files."""
    loaded = {}
    errors = {}
    for name in DATASET_CONFIG:
        try:
            loaded[name] = load_records(name)
        except Exception as exc:
            loaded[name] = []
            errors[name] = str(exc)
    return loaded, errors


# ==============================================================================
# 4. CROSS-MODULE ANALYTICS & UNIFIED DASHBOARD AGGREGATOR
# ==============================================================================

def compute_reminder_state(record, reference_date=None):
    """Classify a reminder's status and day delta."""
    ref = reference_date or date.today()
    if record.get("status") == "done":
        return "completed", 0
    due = parse_iso_date(record.get("due_date", ""))
    if due is None:
        return "invalid", 0
    days = (due - ref).days
    if days < 0:
        return "overdue", days
    if days == 0:
        return "due today", 0
    if days <= 7:
        return "due soon", days
    return "upcoming", days


def compute_prepaid_state(record, reference_date=None):
    """Classify a prepaid service's expiry status and remaining days."""
    ref = reference_date or date.today()
    expiry = parse_iso_date(record.get("expiry_date", ""))
    if expiry is None:
        return "Invalid", 0
    days_left = (expiry - ref).days
    if days_left < 0:
        return "Expired", days_left
    if days_left == 0:
        return "Expires today", 0
    if days_left <= 7:
        return "Expiring soon", days_left
    return "Active", days_left


def get_unified_dashboard_data():
    """Compile real-time metrics across Modules 2, 3, and 4 for Module 1."""
    data, errors = safe_load_all_datasets()
    today = date.today()

    # 1. Household Expenses (Module 2)
    expenses = data["expenses"]
    month_expenses = [
        row for row in expenses
        if (d := parse_iso_date(row.get("Date", ""))) is not None
        and d.year == today.year and d.month == today.month
    ]
    total_expense_all = sum(
        parse_safe_float(r.get("Amount", 0)) or 0.0 for r in expenses
    )
    total_expense_month = sum(
        parse_safe_float(r.get("Amount", 0)) or 0.0 for r in month_expenses
    )
    unpaid_expenses = [
        r for r in expenses
        if r.get("Payment Status", "").lower() == "unpaid"
    ]
    unpaid_total = sum(
        parse_safe_float(r.get("Amount", 0)) or 0.0 for r in unpaid_expenses
    )

    # 2. Reminders & Subscriptions (Module 3)
    reminders = data["reminders"]
    overdue_rem = []
    due_soon_rem = []
    active_subs = []
    for rem in reminders:
        state, _ = compute_reminder_state(rem, today)
        if state == "overdue":
            overdue_rem.append(rem)
        elif state in ("due today", "due soon"):
            due_soon_rem.append(rem)
        if rem.get("category") == "subscription" and rem.get("status") != "done":
            active_subs.append(rem)

    # 3. Prepaid Services & Payments (Module 4)
    prepaid = data["prepaid"]
    total_prepaid_balance = sum(
        parse_safe_float(r.get("balance", 0)) or 0.0 for r in prepaid
    )
    expiring_prepaid = []
    low_balance_prepaid = []
    for svc in prepaid:
        status, _ = compute_prepaid_state(svc, today)
        if status in ("Expired", "Expires today", "Expiring soon"):
            expiring_prepaid.append(svc)
        bal = parse_safe_float(svc.get("balance", 0)) or 0.0
        if bal < 50.0:
            low_balance_prepaid.append(svc)

    payments = data["payments"]
    total_payments_logged = sum(
        parse_safe_float(p.get("amount", 0)) or 0.0 for p in payments
    )

    return {
        "as_of_date": today.isoformat(),
        "errors": errors,
        "expenses": {
            "total_records": len(expenses),
            "all_time_total": round(total_expense_all, 2),
            "current_month_count": len(month_expenses),
            "current_month_total": round(total_expense_month, 2),
            "unpaid_count": len(unpaid_expenses),
            "unpaid_total": round(unpaid_total, 2),
        },
        "reminders": {
            "total_records": len(reminders),
            "overdue_count": len(overdue_rem),
            "due_soon_count": len(due_soon_rem),
            "active_subscriptions": len(active_subs),
            "overdue_items": overdue_rem,
            "due_soon_items": due_soon_rem,
        },
        "prepaid": {
            "total_services": len(prepaid),
            "total_balance": round(total_prepaid_balance, 2),
            "expiring_or_expired_count": len(expiring_prepaid),
            "low_balance_count": len(low_balance_prepaid),
        },
        "payments": {
            "total_transactions": len(payments),
            "total_paid_amount": round(total_payments_logged, 2),
        },
    }


def display_live_dashboard():
    """Render a screen-reader-friendly live dashboard across all modules."""
    summary = get_unified_dashboard_data()
    print("\n" + "=" * 60)
    print(f"RENEWAL ALERT UNIFIED LIVE DASHBOARD (Date: {summary['as_of_date']})")
    print("=" * 60)

    if summary["errors"]:
        print("\nStorage Warnings:")
        for ds, msg in summary["errors"].items():
            print(f"  - {ds}: {msg}")

    exp = summary["expenses"]
    print("\n1. Household Expense Overview (Module 2)")
    print(f"   Total recorded expenses: {exp['total_records']} (Rs. {exp['all_time_total']:.2f})")
    print(f"   This month's spending:   Rs. {exp['current_month_total']:.2f} ({exp['current_month_count']} items)")
    print(f"   Unpaid pending bills:    Rs. {exp['unpaid_total']:.2f} ({exp['unpaid_count']} bills)")

    rem = summary["reminders"]
    print("\n2. Upcoming Reminders & Subscriptions (Module 3)")
    print(f"   Total reminders stored:  {rem['total_records']}")
    print(f"   Overdue reminders:       {rem['overdue_count']}")
    print(f"   Due today / next 7 days: {rem['due_soon_count']}")
    print(f"   Active subscriptions:    {rem['active_subscriptions']}")

    prep = summary["prepaid"]
    print("\n3. Prepaid Balance Overview (Module 4)")
    print(f"   Active prepaid services: {prep['total_services']}")
    print(f"   Combined balance left:   Rs. {prep['total_balance']:.2f}")
    print(f"   Expiring / expired plans:{prep['expiring_or_expired_count']}")
    print(f"   Low balance (< Rs. 50):  {prep['low_balance_count']}")

    pay = summary["payments"]
    print("\n4. Payment History Log (Module 4)")
    print(f"   Recorded payments:       {pay['total_transactions']} (Rs. {pay['total_paid_amount']:.2f})")
    print("=" * 60)


# ==============================================================================
# 5. POWERFUL CUSTOM CSV REPORT GENERATOR ENGINE
# ==============================================================================

def _write_report_csv(base_name, fieldnames, rows, custom_filename=None):
    """Write report rows to reports/<filename>.csv and return the absolute path."""
    os.makedirs(REPORTS_DIR, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    if custom_filename:
        safe_name = "".join(
            ch if (ch.isalnum() or ch in ("_", "-")) else "_"
            for ch in custom_filename.strip()
        ).strip("_")
        if not safe_name:
            safe_name = f"{base_name}_{timestamp}"
    else:
        safe_name = f"{base_name}_{timestamp}"

    if not safe_name.lower().endswith(".csv"):
        safe_name += ".csv"

    output_path = os.path.join(REPORTS_DIR, safe_name)

    with open(output_path, "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    return os.path.abspath(output_path)


def generate_unified_financial_ledger_report(
    start_date=None,
    end_date=None,
    category_filter=None,
    source_filter=None,
    min_amount=None,
    max_amount=None,
    custom_filename=None,
):
    """Generate a consolidated financial ledger merging Module 2, 3, and 4 records."""
    data, _ = safe_load_all_datasets()
    ledger = []

    # 1. Include Household Expenses (Module 2)
    for idx, row in enumerate(data["expenses"], start=1):
        amt = parse_safe_float(row.get("Amount", 0)) or 0.0
        ledger.append({
            "entry_date": row.get("Date", ""),
            "source_module": "Household Expenses",
            "reference_id": f"EXP-{idx:03d}",
            "category": row.get("Category", ""),
            "title_or_description": row.get("Description", ""),
            "amount_rs": f"{amt:.2f}",
            "status": row.get("Payment Status", ""),
            "due_or_expiry_date": row.get("Due Date", ""),
        })

    # 2. Include Reminders / Subscriptions with amount > 0 (Module 3)
    for row in data["reminders"]:
        amt = parse_safe_float(row.get("amount", 0)) or 0.0
        state, _ = compute_reminder_state(row)
        ledger.append({
            "entry_date": row.get("due_date", ""),
            "source_module": "Reminders & Subscriptions",
            "reference_id": row.get("reminder_id", ""),
            "category": row.get("category", ""),
            "title_or_description": f"{row.get('title', '')} ({row.get('frequency', '')})",
            "amount_rs": f"{amt:.2f}",
            "status": state,
            "due_or_expiry_date": row.get("due_date", ""),
        })

    # 3. Include Prepaid Recharges (Module 4)
    for row in data["prepaid"]:
        amt = parse_safe_float(row.get("recharge_amount", 0)) or 0.0
        state, _ = compute_prepaid_state(row)
        ledger.append({
            "entry_date": row.get("recharge_date", ""),
            "source_module": "Prepaid Recharges",
            "reference_id": f"PRE-{row.get('record_id', '')}",
            "category": row.get("service_category", ""),
            "title_or_description": f"{row.get('service_name', '')} (Bal: Rs. {row.get('balance', '0.00')})",
            "amount_rs": f"{amt:.2f}",
            "status": state,
            "due_or_expiry_date": row.get("expiry_date", ""),
        })

    # Apply user filters
    filtered = []
    for item in ledger:
        item_date = parse_iso_date(item["entry_date"])
        if start_date and (item_date is None or item_date < start_date):
            continue
        if end_date and (item_date is None or item_date > end_date):
            continue
        if source_filter and source_filter.lower() not in item["source_module"].lower():
            continue
        if category_filter and category_filter.lower() not in item["category"].lower():
            continue
        amt_val = float(item["amount_rs"])
        if min_amount is not None and amt_val < min_amount:
            continue
        if max_amount is not None and amt_val > max_amount:
            continue
        filtered.append(item)

    filtered.sort(key=lambda r: r["entry_date"], reverse=True)

    # Append summary total row
    grand_total = sum(float(r["amount_rs"]) for r in filtered)
    if filtered:
        filtered.append({
            "entry_date": "TOTAL",
            "source_module": f"{len(filtered)} Records",
            "reference_id": "-",
            "category": "ALL FILTERED",
            "title_or_description": "Grand Total Amount",
            "amount_rs": f"{grand_total:.2f}",
            "status": "-",
            "due_or_expiry_date": "-",
        })

    fieldnames = [
        "entry_date",
        "source_module",
        "reference_id",
        "category",
        "title_or_description",
        "amount_rs",
        "status",
        "due_or_expiry_date",
    ]
    path = _write_report_csv("unified_financial_ledger", fieldnames, filtered, custom_filename)
    return path, len(filtered) - (1 if filtered else 0), round(grand_total, 2)


def generate_household_expense_report(
    mode="all",
    target_month=None,
    category=None,
    status_filter=None,
    custom_filename=None,
):
    """Generate customized Household Expense CSV reports (detailed, monthly, or category summary)."""
    data, _ = safe_load_all_datasets()
    expenses = data["expenses"]

    filtered = []
    for row in expenses:
        row_date = parse_iso_date(row.get("Date", ""))
        if target_month:
            if row_date is None or (row_date.year, row_date.month) != target_month:
                continue
        if category and category.lower() not in row.get("Category", "").lower():
            continue
        if status_filter and row.get("Payment Status", "").lower() != status_filter.lower():
            continue
        filtered.append(row)

    if mode == "category_summary":
        totals = defaultdict(lambda: {"count": 0, "paid": 0.0, "unpaid": 0.0, "total": 0.0})
        for row in filtered:
            cat = row.get("Category", "Other Household Expenses")
            amt = parse_safe_float(row.get("Amount", 0)) or 0.0
            totals[cat]["count"] += 1
            totals[cat]["total"] += amt
            if row.get("Payment Status", "").lower() == "paid":
                totals[cat]["paid"] += amt
            else:
                totals[cat]["unpaid"] += amt

        grand_total = sum(v["total"] for v in totals.values())
        summary_rows = []
        for cat in sorted(totals.keys()):
            info = totals[cat]
            share = (info["total"] / grand_total * 100.0) if grand_total > 0 else 0.0
            summary_rows.append({
                "Category": cat,
                "Transaction_Count": str(info["count"]),
                "Paid_Amount_Rs": f"{info['paid']:.2f}",
                "Unpaid_Amount_Rs": f"{info['unpaid']:.2f}",
                "Total_Amount_Rs": f"{info['total']:.2f}",
                "Share_Percentage": f"{share:.2f}%",
            })

        if summary_rows:
            summary_rows.append({
                "Category": "GRAND TOTAL",
                "Transaction_Count": str(sum(v["count"] for v in totals.values())),
                "Paid_Amount_Rs": f"{sum(v['paid'] for v in totals.values()):.2f}",
                "Unpaid_Amount_Rs": f"{sum(v['unpaid'] for v in totals.values()):.2f}",
                "Total_Amount_Rs": f"{grand_total:.2f}",
                "Share_Percentage": "100.00%",
            })

        fields = [
            "Category",
            "Transaction_Count",
            "Paid_Amount_Rs",
            "Unpaid_Amount_Rs",
            "Total_Amount_Rs",
            "Share_Percentage",
        ]
        path = _write_report_csv("expense_category_summary", fields, summary_rows, custom_filename)
        return path, len(filtered), round(grand_total, 2)

    # Detailed expense report
    filtered.sort(key=lambda r: r.get("Date", ""), reverse=True)
    total_amt = sum(parse_safe_float(r.get("Amount", 0)) or 0.0 for r in filtered)
    report_rows = [dict(r) for r in filtered]
    if report_rows:
        report_rows.append({
            "Date": "TOTAL",
            "Category": f"{len(report_rows)} Transactions",
            "Description": "Total Filtered Expenses",
            "Amount": f"{total_amt:.2f}",
            "Payment Status": "-",
            "Due Date": "-",
        })
    fields = DATASET_CONFIG["expenses"]["fieldnames"]
    path = _write_report_csv("household_expenses_report", fields, report_rows, custom_filename)
    return path, len(filtered), round(total_amt, 2)


def generate_reminders_and_renewals_report(
    status_filter="all",
    category_filter="all",
    within_days=None,
    custom_filename=None,
):
    """Generate an enriched Reminder & Subscription CSV report with computed urgency."""
    data, _ = safe_load_all_datasets()
    reminders = data["reminders"]
    today = date.today()

    report_rows = []
    total_amount = 0.0

    for rem in reminders:
        state, days_delta = compute_reminder_state(rem, today)
        if status_filter != "all" and state != status_filter:
            continue
        if category_filter != "all" and rem.get("category") != category_filter:
            continue
        if within_days is not None:
            if rem.get("status") == "done" or days_delta > within_days:
                continue

        amt = parse_safe_float(rem.get("amount", 0)) or 0.0
        total_amount += amt

        if state == "completed":
            urgency = "Completed"
        elif days_delta < 0:
            urgency = f"Overdue by {abs(days_delta)} day(s)"
        elif days_delta == 0:
            urgency = "Due Today"
        else:
            urgency = f"Due in {days_delta} day(s)"

        report_rows.append({
            "reminder_id": rem.get("reminder_id", ""),
            "title": rem.get("title", ""),
            "category": rem.get("category", ""),
            "due_date": rem.get("due_date", ""),
            "frequency": rem.get("frequency", ""),
            "amount_rs": f"{amt:.2f}",
            "raw_status": rem.get("status", ""),
            "computed_status": state,
            "days_remaining": str(days_delta) if state != "completed" else "0",
            "urgency_note": urgency,
        })

    report_rows.sort(key=lambda r: r["due_date"])
    count = len(report_rows)
    if report_rows:
        report_rows.append({
            "reminder_id": "TOTAL",
            "title": f"{count} Reminders",
            "category": "-",
            "due_date": "-",
            "frequency": "-",
            "amount_rs": f"{total_amount:.2f}",
            "raw_status": "-",
            "computed_status": "-",
            "days_remaining": "-",
            "urgency_note": "Total Scheduled Amount",
        })

    fields = [
        "reminder_id",
        "title",
        "category",
        "due_date",
        "frequency",
        "amount_rs",
        "raw_status",
        "computed_status",
        "days_remaining",
        "urgency_note",
    ]
    path = _write_report_csv("reminders_renewals_report", fields, report_rows, custom_filename)
    return path, count, round(total_amount, 2)


def generate_prepaid_analytics_report(
    status_filter="all",
    max_balance_threshold=None,
    custom_filename=None,
):
    """Generate a Prepaid Service & Balance Analytics CSV report."""
    data, _ = safe_load_all_datasets()
    prepaid = data["prepaid"]
    today = date.today()

    report_rows = []
    total_recharged = 0.0
    total_balance = 0.0

    for svc in prepaid:
        status, days_left = compute_prepaid_state(svc, today)
        r_amt = parse_safe_float(svc.get("recharge_amount", 0)) or 0.0
        bal = parse_safe_float(svc.get("balance", 0)) or 0.0
        used_amt = max(0.0, round(r_amt - bal, 2))
        utilization = (used_amt / r_amt * 100.0) if r_amt > 0 else 0.0

        if status_filter != "all" and status.lower() != status_filter.lower():
            continue
        if max_balance_threshold is not None and bal >= max_balance_threshold:
            continue

        total_recharged += r_amt
        total_balance += bal

        report_rows.append({
            "record_id": svc.get("record_id", ""),
            "service_name": svc.get("service_name", ""),
            "service_category": svc.get("service_category", ""),
            "recharge_date": svc.get("recharge_date", ""),
            "expiry_date": svc.get("expiry_date", ""),
            "validity_days": svc.get("validity_days", ""),
            "days_left": str(days_left),
            "validity_status": status,
            "recharge_amount_rs": f"{r_amt:.2f}",
            "remaining_balance_rs": f"{bal:.2f}",
            "amount_used_rs": f"{used_amt:.2f}",
            "utilization_pct": f"{utilization:.1f}%",
        })

    count = len(report_rows)
    if report_rows:
        report_rows.append({
            "record_id": "TOTAL",
            "service_name": f"{count} Services",
            "service_category": "-",
            "recharge_date": "-",
            "expiry_date": "-",
            "validity_days": "-",
            "days_left": "-",
            "validity_status": "-",
            "recharge_amount_rs": f"{total_recharged:.2f}",
            "remaining_balance_rs": f"{total_balance:.2f}",
            "amount_used_rs": f"{max(0.0, total_recharged - total_balance):.2f}",
            "utilization_pct": "-",
        })

    fields = [
        "record_id",
        "service_name",
        "service_category",
        "recharge_date",
        "expiry_date",
        "validity_days",
        "days_left",
        "validity_status",
        "recharge_amount_rs",
        "remaining_balance_rs",
        "amount_used_rs",
        "utilization_pct",
    ]
    path = _write_report_csv("prepaid_analytics_report", fields, report_rows, custom_filename)
    return path, count, round(total_balance, 2)


def generate_upcoming_action_alerts_report(horizon_days=14, custom_filename=None):
    """Generate a unified Action Alert CSV combining overdue/due-soon reminders,
    unpaid household bills, and expiring/low-balance prepaid services.
    """
    data, _ = safe_load_all_datasets()
    today = date.today()
    alerts = []

    # 1. Unpaid household expenses
    for idx, exp in enumerate(data["expenses"], start=1):
        if exp.get("Payment Status", "").lower() == "unpaid":
            due_str = exp.get("Due Date", "")
            due_dt = parse_iso_date(due_str)
            days_gap = (due_dt - today).days if due_dt else 999
            if due_dt is None or days_gap <= horizon_days:
                priority = "HIGH - OVERDUE" if (due_dt and days_gap < 0) else "ACTION NEEDED"
                alerts.append({
                    "priority": priority,
                    "module": "Household Expenses",
                    "item_id": f"EXP-{idx:03d}",
                    "item_name": f"{exp.get('Category', '')}: {exp.get('Description', '')}",
                    "target_date": due_str or "No Due Date Set",
                    "days_until_due": str(days_gap) if due_dt else "N/A",
                    "amount_or_balance_rs": exp.get("Amount", "0.00"),
                    "recommended_action": "Pay pending household bill",
                })

    # 2. Pending reminders due within horizon_days or overdue
    for rem in data["reminders"]:
        if rem.get("status") == "done":
            continue
        due_dt = parse_iso_date(rem.get("due_date", ""))
        if due_dt is None:
            continue
        days_gap = (due_dt - today).days
        if days_gap <= horizon_days:
            priority = "HIGH - OVERDUE" if days_gap < 0 else ("URGENT - TODAY" if days_gap == 0 else "UPCOMING")
            alerts.append({
                "priority": priority,
                "module": "Reminder Centre",
                "item_id": rem.get("reminder_id", ""),
                "item_name": f"{rem.get('title', '')} ({rem.get('category', '')})",
                "target_date": rem.get("due_date", ""),
                "days_until_due": str(days_gap),
                "amount_or_balance_rs": rem.get("amount", "0.00"),
                "recommended_action": "Complete renewal / payment & mark done",
            })

    # 3. Prepaid services expiring within horizon_days or balance < Rs. 50
    for svc in data["prepaid"]:
        exp_dt = parse_iso_date(svc.get("expiry_date", ""))
        bal = parse_safe_float(svc.get("balance", 0)) or 0.0
        days_gap = (exp_dt - today).days if exp_dt else 999
        if days_gap <= horizon_days or bal < 50.0:
            reasons = []
            if days_gap < 0:
                reasons.append("Plan expired")
            elif days_gap <= horizon_days:
                reasons.append(f"Expires in {days_gap} day(s)")
            if bal < 50.0:
                reasons.append(f"Low balance (Rs. {bal:.2f})")
            priority = "HIGH - EXPIRED" if days_gap < 0 else "RECHARGE SOON"
            alerts.append({
                "priority": priority,
                "module": "Prepaid Recharge Centre",
                "item_id": f"PRE-{svc.get('record_id', '')}",
                "item_name": svc.get("service_name", ""),
                "target_date": svc.get("expiry_date", ""),
                "days_until_due": str(days_gap) if exp_dt else "N/A",
                "amount_or_balance_rs": f"{bal:.2f}",
                "recommended_action": " & ".join(reasons),
            })

    fields = [
        "priority",
        "module",
        "item_id",
        "item_name",
        "target_date",
        "days_until_due",
        "amount_or_balance_rs",
        "recommended_action",
    ]
    path = _write_report_csv("upcoming_action_alerts", fields, alerts, custom_filename)
    return path, len(alerts)


def generate_custom_filtered_dataset_export(
    dataset_name,
    column_filters=None,
    selected_columns=None,
    sort_by=None,
    descending=False,
    custom_filename=None,
):
    """Export any dataset with user-chosen filters, selected columns, and sorting."""
    if dataset_name not in DATASET_CONFIG:
        raise ValueError(f"Unknown dataset '{dataset_name}'.")

    records = load_records(dataset_name)
    all_fields = DATASET_CONFIG[dataset_name]["fieldnames"]

    # Filter rows
    filtered = []
    for row in records:
        match = True
        if column_filters:
            for col, keyword in column_filters.items():
                if col in row and keyword:
                    if keyword.lower() not in str(row[col]).lower():
                        match = False
                        break
        if match:
            filtered.append(dict(row))

    # Sort rows
    if sort_by and sort_by in all_fields:
        def sort_key(item):
            val = item.get(sort_by, "")
            num = parse_safe_float(val, allow_zero=True)
            return (0, num) if num is not None else (1, val.lower())

        filtered.sort(key=sort_key, reverse=descending)

    # Project selected columns
    cols = [c for c in (selected_columns or all_fields) if c in all_fields]
    if not cols:
        cols = all_fields

    projected = [{c: row.get(c, "") for c in cols} for row in filtered]
    path = _write_report_csv(f"custom_{dataset_name}_export", cols, projected, custom_filename)
    return path, len(projected)


# ==============================================================================
# 6. DATA BACKUP, INTEGRITY AUDIT & RESTORE TOOLS
# ==============================================================================

def create_full_backup():
    """Create a timestamped backup folder containing all active CSV files."""
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    target_dir = os.path.join(BACKUP_DIR, f"backup_{timestamp}")
    os.makedirs(target_dir, exist_ok=True)

    backed_up = 0
    for name, config in DATASET_CONFIG.items():
        src = config["file_path"]
        if os.path.exists(src):
            shutil.copy2(src, os.path.join(target_dir, os.path.basename(src)))
            backed_up += 1

    return os.path.abspath(target_dir), backed_up


def run_data_integrity_audit():
    """Verify every CSV file's existence, header structure, and row validity."""
    results = []
    for name, config in DATASET_CONFIG.items():
        path = config["file_path"]
        if not os.path.exists(path):
            results.append((name, path, "MISSING (Not yet created)", 0))
            continue
        try:
            rows = load_records(name)
            results.append((name, path, "VALID", len(rows)))
        except Exception as exc:
            results.append((name, path, f"ERROR: {exc}", 0))
    return results


# ==============================================================================
# 7. INTERACTIVE MODULE 5 MENU (ACCESSIBLE, CLEAR & ERROR-FREE)
# ==============================================================================

def _prompt_optional_date(prompt_text):
    while True:
        raw = input(prompt_text).strip()
        if raw == "":
            return None
        parsed = parse_iso_date(raw)
        if parsed is not None:
            return parsed
        print("Invalid date. Please use YYYY-MM-DD format or press Enter to skip.")


def _prompt_optional_float(prompt_text):
    while True:
        raw = input(prompt_text).strip()
        if raw == "":
            return None
        val = parse_safe_float(raw, allow_zero=True)
        if val is not None:
            return val
        print("Invalid amount. Please enter a valid number or press Enter to skip.")


def _prompt_optional_filename():
    raw = input("Enter custom CSV report filename (or press Enter for auto-name): ").strip()
    return raw if raw else None


def _interactive_report_builder():
    """Interactive submenu for generating user-tailored CSV reports."""
    while True:
        print("\n" + "-" * 55)
        print("CUSTOM CSV REPORT GENERATOR")
        print("-" * 55)
        print("1. Unified Financial Ledger Report (All Modules Combined)")
        print("2. Household Expense Report (Detailed / Monthly / Category)")
        print("3. Reminders & Subscriptions Status Report")
        print("4. Prepaid Service & Balance Analytics Report")
        print("5. Upcoming Action Alerts Report (Overdue, Due Soon & Low Balance)")
        print("6. Custom Dataset Query Builder (Pick Table, Filters, Columns & Sort)")
        print("7. Back to Data & Reports Menu")
        print("-" * 55)

        choice = input("Select report type (1-7): ").strip()

        if choice == "7":
            break

        try:
            if choice == "1":
                print("\n--- Unified Financial Ledger Options ---")
                start_dt = _prompt_optional_date("Start date YYYY-MM-DD (Enter for all): ")
                end_dt = _prompt_optional_date("End date YYYY-MM-DD (Enter for all): ")
                src_flt = input("Filter by module name (Enter for all): ").strip() or None
                cat_flt = input("Filter by category keyword (Enter for all): ").strip() or None
                min_amt = _prompt_optional_float("Minimum amount in Rs (Enter for none): ")
                max_amt = _prompt_optional_float("Maximum amount in Rs (Enter for none): ")
                fname = _prompt_optional_filename()

                path, count, total = generate_unified_financial_ledger_report(
                    start_date=start_dt,
                    end_date=end_dt,
                    category_filter=cat_flt,
                    source_filter=src_flt,
                    min_amount=min_amt,
                    max_amount=max_amt,
                    custom_filename=fname,
                )
                print(f"\nReport generated successfully!")
                print(f"Records included: {count} | Total Amount: Rs. {total:.2f}")
                print(f"Saved at: {path}")

            elif choice == "2":
                print("\n--- Household Expense Report Options ---")
                print("1. Detailed Expense List")
                print("2. Category-Wise Spending Breakdown Summary")
                sub = input("Choose report style (1 or 2): ").strip()
                mode = "category_summary" if sub == "2" else "all"

                target_month = None
                while True:
                    m_raw = input("Filter by month YYYY-MM (or press Enter for all months): ").strip()
                    if not m_raw:
                        break
                    target_month = parse_month_string(m_raw)
                    if target_month is not None:
                        break
                    print("Invalid month format. Use YYYY-MM (for example 2026-11).")

                cat_flt = input("Filter by category keyword (Enter for all): ").strip() or None
                st_raw = input("Filter by status: 1=Paid, 2=Unpaid, Enter=All: ").strip()
                status_flt = "Paid" if st_raw == "1" else ("Unpaid" if st_raw == "2" else None)
                fname = _prompt_optional_filename()

                path, count, total = generate_household_expense_report(
                    mode=mode,
                    target_month=target_month,
                    category=cat_flt,
                    status_filter=status_flt,
                    custom_filename=fname,
                )
                print(f"\nHousehold Expense Report generated successfully!")
                print(f"Transactions analyzed: {count} | Total: Rs. {total:.2f}")
                print(f"Saved at: {path}")

            elif choice == "3":
                print("\n--- Reminders & Subscriptions Report Options ---")
                print("Status options: all, overdue, due today, due soon, upcoming, completed")
                st = input("Enter status filter (Enter for 'all'): ").strip().lower() or "all"
                if st not in ("all", "overdue", "due today", "due soon", "upcoming", "completed"):
                    st = "all"

                print(f"Category options: all, {', '.join(REMINDER_CATEGORIES)}")
                cat = input("Enter category filter (Enter for 'all'): ").strip().lower() or "all"
                if cat not in ["all"] + REMINDER_CATEGORIES:
                    cat = "all"

                days_raw = input("Only items due within next N days (Enter for no limit): ").strip()
                within_days = int(days_raw) if days_raw.isdigit() else None
                fname = _prompt_optional_filename()

                path, count, total = generate_reminders_and_renewals_report(
                    status_filter=st,
                    category_filter=cat,
                    within_days=within_days,
                    custom_filename=fname,
                )
                print(f"\nReminders & Renewals Report generated successfully!")
                print(f"Reminders exported: {count} | Scheduled Total: Rs. {total:.2f}")
                print(f"Saved at: {path}")

            elif choice == "4":
                print("\n--- Prepaid Service & Balance Report Options ---")
                print("Status options: all, Active, Expiring soon, Expires today, Expired")
                st = input("Enter status filter (Enter for 'all'): ").strip() or "all"
                thresh = _prompt_optional_float("Only show services with balance below Rs (Enter for all): ")
                fname = _prompt_optional_filename()

                path, count, total_bal = generate_prepaid_analytics_report(
                    status_filter=st,
                    max_balance_threshold=thresh,
                    custom_filename=fname,
                )
                print(f"\nPrepaid Analytics Report generated successfully!")
                print(f"Services included: {count} | Remaining Balance: Rs. {total_bal:.2f}")
                print(f"Saved at: {path}")

            elif choice == "5":
                print("\n--- Upcoming Action Alerts Report ---")
                days_raw = input("Lookahead horizon in days (default 14): ").strip()
                horizon = int(days_raw) if (days_raw.isdigit() and int(days_raw) > 0) else 14
                fname = _prompt_optional_filename()

                path, count = generate_upcoming_action_alerts_report(
                    horizon_days=horizon,
                    custom_filename=fname,
                )
                print(f"\nAction Alerts Report generated successfully!")
                print(f"Total action items flagged: {count}")
                print(f"Saved at: {path}")

            elif choice == "6":
                print("\n--- Custom Dataset Query Builder ---")
                ds_names = list(DATASET_CONFIG.keys())
                for idx, ds in enumerate(ds_names, start=1):
                    print(f"{idx}. {ds} - {DATASET_CONFIG[ds]['description']}")

                ds_choice = input(f"Select dataset (1-{len(ds_names)}): ").strip()
                if not ds_choice.isdigit() or not (1 <= int(ds_choice) <= len(ds_names)):
                    print("Invalid dataset selection.")
                    continue

                selected_ds = ds_names[int(ds_choice) - 1]
                avail_cols = DATASET_CONFIG[selected_ds]["fieldnames"]
                print(f"Available columns: {', '.join(avail_cols)}")

                col_input = input("Enter comma-separated columns to include (Enter for all): ").strip()
                chosen_cols = [c.strip() for c in col_input.split(",") if c.strip()] if col_input else avail_cols

                filters = {}
                while True:
                    f_col = input("Enter a column name to filter on (or press Enter to finish filters): ").strip()
                    if not f_col:
                        break
                    if f_col not in avail_cols:
                        print("Column name not found in this dataset.")
                        continue
                    f_val = input(f"Enter search text for '{f_col}': ").strip()
                    if f_val:
                        filters[f_col] = f_val

                sort_col = input("Enter column name to sort by (Enter for default order): ").strip() or None
                desc = False
                if sort_col in avail_cols:
                    order_in = input("Sort order: 1=Ascending, 2=Descending: ").strip()
                    desc = order_in == "2"

                fname = _prompt_optional_filename()
                path, count = generate_custom_filtered_dataset_export(
                    dataset_name=selected_ds,
                    column_filters=filters,
                    selected_columns=chosen_cols,
                    sort_by=sort_col,
                    descending=desc,
                    custom_filename=fname,
                )
                print(f"\nCustom CSV export generated successfully!")
                print(f"Matching rows exported: {count}")
                print(f"Saved at: {path}")

            else:
                print("Please enter a valid option from 1 to 7.")

        except Exception as exc:
            print(f"Could not generate report due to an unexpected error: {exc}")


def run_module():
    """Main entry point for Module 5 (callable from Module 1 or standalone)."""
    try:
        ensure_storage_ready()
    except OSError as exc:
        print(f"Warning: Could not initialize storage folders: {exc}")

    try:
        while True:
            print("\n" + "=" * 55)
            print("MODULE 5: DATA STORAGE, CSV REPORTS & ERROR HANDLING")
            print("=" * 55)
            print("1. View Unified Live Dashboard (All Modules Summary)")
            print("2. Generate Custom CSV Reports")
            print("3. Run Data Integrity & Schema Validation Audit")
            print("4. Create Full CSV Backup")
            print("5. Initialize / Repair Missing CSV Files")
            print("6. Return to Main Menu")
            print("=" * 55)

            choice = input("Enter your choice (1-6): ").strip()

            if choice == "1":
                display_live_dashboard()
            elif choice == "2":
                _interactive_report_builder()
            elif choice == "3":
                print("\n--- DATA INTEGRITY & SCHEMA AUDIT ---")
                audit_rows = run_data_integrity_audit()
                for ds_name, file_path, status, count in audit_rows:
                    print(f"Dataset: {ds_name:<18} | Records: {count:<4} | Status: {status}")
                    print(f"   File: {os.path.abspath(file_path)}")
            elif choice == "4":
                try:
                    backup_path, files_count = create_full_backup()
                    print(f"\nBackup completed successfully! ({files_count} files backed up)")
                    print(f"Backup location: {backup_path}")
                except OSError as exc:
                    print(f"Backup failed: {exc}")
            elif choice == "5":
                try:
                    ensure_storage_ready()
                    print("\nAll required data folders and CSV headers have been verified and initialized.")
                except OSError as exc:
                    print(f"Initialization failed: {exc}")
            elif choice == "6":
                print("Returning to the main menu.")
                break
            else:
                print("Invalid choice. Please enter a number from 1 to 6.")

    except EOFError:
        print("\nInput stream ended. Exiting Module 5 safely.")
    except KeyboardInterrupt:
        print("\nOperation cancelled by user. Exiting Module 5 safely.")

if __name__ == "__main__":
    run_module()