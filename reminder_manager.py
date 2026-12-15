"""Renewal Alert Module 3: Reminder Centre.

Module 5 contract: load_records("reminders"), append_record("reminders", row),
and optional save_records("reminders", rows). Without save_records, updates
rewrite data/reminders.csv. Module 5 must use that same file for this fallback.
If data_manager is present but fails or does not match this interface, this
module uses data/reminders.csv directly for the rest of the run and says so.
The seven CSV columns and main.py entry point run_module() stay unchanged.
"""

import calendar
import csv
import math
import os
import tempfile
from datetime import date, datetime

try:
    import data_manager
except ModuleNotFoundError as error:
    if error.name != "data_manager":
        raise
    data_manager = None

data_manager_failed = False

DATA_DIR = "data"
CSV_FILE = os.path.join(DATA_DIR, "reminders.csv")
CSV_HEADER = [
    "reminder_id", "title", "category", "due_date",
    "frequency", "amount", "status",
]
CATEGORIES = ["subscription", "mobile recharge", "dth recharge", "personal"]
FREQUENCIES = ["one-time", "monthly", "yearly"]
DATE_FORMAT = "%Y-%m-%d"
UPCOMING_DAYS = 7


def run_module():
    """Return to main.py on exit or interrupted input."""
    actions = {
        "1": add_reminder, "2": browse_reminders, "3": check_due_reminders,
        "4": mark_completed, "5": edit_reminder, "6": delete_reminder,
    }
    try:
        while True:
            print("\nReminder Centre")
            show_summary()
            print("1. Add reminder")
            print("2. View, filter and sort reminders")
            print("3. Check overdue and next 7 days")
            print("4. Mark reminder as completed")
            print("5. Edit reminder")
            print("6. Delete reminder")
            print("7. Back to main menu")
            choice = input("Choice: ").strip()
            if choice == "7":
                break
            if choice in actions:
                actions[choice]()
            else:
                print("Invalid choice.")
    except EOFError:
        print("\nInput ended. Returning to the main menu.")
    except KeyboardInterrupt:
        print("\nCancelled. Returning to the main menu.")


def reminder_status(record, today=None):
    if record["status"] == "done":
        return "completed"
    days = (parse_date(record["due_date"]) - (today or date.today())).days
    if days < 0:
        return "overdue"
    return "due today" if days == 0 else "upcoming"


def show_summary():
    records = load_all()
    if records is None:
        print("Reminder counts unavailable. Storage could not be read.")
        return
    statuses = [reminder_status(record) for record in records]
    counts = (f"{label.capitalize()}: {statuses.count(label)}"
              for label in ["overdue", "due today", "upcoming", "completed"])
    pending_total = sum(
        float(record["amount"])
        for record in records
        if record.get("status") != "done"
    )
    print("  ".join(counts) + f" | Pending Total: Rs {pending_total:.2f}")


def browse_reminders():
    records = load_all()
    if not records:
        if records == []:
            print("No reminders found.")
        return
    status = read_choice("View status:",
                         ["all", "overdue", "due today", "upcoming", "completed"])
    category = read_choice("Filter category:", ["all"] + CATEGORIES)
    frequency = read_choice("Filter frequency:", ["all"] + FREQUENCIES)
    query = input("Search title or id (Enter for all): ").strip().casefold()
    order = read_choice("Sort by:", ["due date, earliest first",
                        "due date, latest first", "title", "amount, lowest first"])
    records = [record for record in records
               if (status == "all" or reminder_status(record) == status)
               and (category == "all" or record["category"] == category)
               and (frequency == "all" or record["frequency"] == frequency)
               and (not query or query in record["title"].casefold()
                    or query in record["reminder_id"].casefold())]
    if not records:
        print("No reminders match these filters.")
        return
    if order == "title":
        key = lambda record: record["title"].casefold()
    elif order == "amount, lowest first":
        key = lambda record: float(record["amount"])
    else:
        key = lambda record: record["due_date"]
    print_records(sorted(records, key=key,
                         reverse=order == "due date, latest first"), with_days=True)


def select_record(records):
    for index, record in enumerate(records, start=1):
        print(f"{index}. {format_record(record, with_days=True)}")
    value = input("Reminder number (0 to cancel): ").strip()
    while not value.isascii() or not value.isdigit() or int(value) > len(records):
        value = input(f"Enter a number from 0 to {len(records)}: ").strip()
    return records[int(value) - 1] if int(value) else None


def edit_reminder():
    records = load_all()
    if not records:
        if records == []:
            print("No reminders to edit.")
        return
    record = select_record(records)
    if record is None:
        print("Edit cancelled.")
        return
    field = read_choice("Field to edit:",
                        ["title", "category", "due date", "frequency", "amount", "cancel"])
    if field == "cancel":
        print("Edit cancelled.")
        return
    if field == "title":
        value = input("New title: ").strip()
        if not value:
            print("Title cannot be empty. Reminder not changed.")
            return
    elif field == "category":
        value = read_choice("New category:", CATEGORIES)
    elif field == "frequency":
        value = read_choice("New frequency:", FREQUENCIES)
    elif field == "due date":
        value = read_date("New due date (YYYY-MM-DD): ")
        if value is None:
            return
        value = value.isoformat()
    else:
        value = read_amount("New amount in Rs (0 if none): ")
        if value is None:
            return
    record[field.replace(" ", "_")] = value
    print("Updated reminder preview:")
    print_records([record], with_days=True)
    if read_choice("Save changes?", ["yes", "no"]) == "no":
        print("Edit cancelled. No changes saved.")
        return
    if store_all(records):
        print(f"Reminder {record['reminder_id']} updated.")
        if record["status"] == "done":
            print("Only this completed record changed, not any next occurrence.")


def delete_reminder():
    records = load_all()
    if not records:
        if records == []:
            print("No reminders to delete.")
        return
    record = select_record(records)
    if record is None:
        print("Delete cancelled.")
        return
    print(f"Delete only reminder {record['reminder_id']}: {record['title']}")
    print("This cannot be undone. Other occurrences will stay unchanged.")
    if read_choice("Confirm deletion?", ["no", "yes"]) == "no":
        print("Delete cancelled.")
        return
    records.remove(record)
    if store_all(records):
        print(f"Reminder {record['reminder_id']} deleted.")


def add_reminder():
    title = input("Title: ").strip()
    if not title:
        print("Title cannot be empty. Reminder not added.")
        return
    category = read_choice("Category:", CATEGORIES)
    due_date = read_date("Due date (YYYY-MM-DD, for example 2026-11-30): ")
    if due_date is None:
        return
    frequency = read_choice("Frequency:", FREQUENCIES)
    amount = read_amount("Amount in Rs (0 if none): ")
    if amount is None:
        return
    records = load_all()
    if records is None:
        return
    record = {
        "reminder_id": next_id(records),
        "title": title,
        "category": category,
        "due_date": due_date.isoformat(),
        "frequency": frequency,
        "amount": amount,
        "status": "pending",
    }
    if save_record(record):
        print(f"Reminder added with id {record['reminder_id']}.")


def view_reminders():
    records = load_all()
    if records is None:
        return
    if not records:
        print("No reminders found.")
        return
    print_records(records, with_days=True)


def check_due_reminders():
    """Split pending reminders into overdue, due today and due soon."""
    today = date.today()
    records = load_all()
    if records is None:
        return
    overdue = []
    due_today = []
    upcoming = []
    for record in records:
        if record.get("status") == "done":
            continue
        due = parse_date(record.get("due_date", ""))
        if due is None:
            continue
        days = (due - today).days
        if days < 0:
            overdue.append(record)
        elif days == 0:
            due_today.append(record)
        elif days <= UPCOMING_DAYS:
            upcoming.append(record)
    if overdue:
        print("\nOverdue:")
        print_records(overdue, with_days=True)
    if due_today:
        print("\nDue today:")
        print_records(due_today, with_days=True)
    if upcoming:
        print(f"\nDue in the next {UPCOMING_DAYS} days:")
        print_records(upcoming, with_days=True)
    if not overdue and not due_today and not upcoming:
        print("Nothing overdue or due soon.")


def mark_completed():
    """Complete a pending reminder and schedule its next occurrence."""
    records = load_all()
    if records is None:
        return
    pending = [record for record in records if record.get("status") != "done"]
    if not pending:
        print("No pending reminders to complete.")
        return
    print("Pending reminders:")
    record = select_record(pending)
    if record is None:
        print("Completion cancelled.")
        return
    follow_up = None
    due = parse_date(record["due_date"])
    if record["frequency"] in ("monthly", "yearly"):
        follow_due = next_due_date(due, record["frequency"], date.today())
        if follow_due is None:
            print("Next due date exceeds year 9999. Reminder not changed.")
            return
        follow_up = dict(record)
        follow_up["reminder_id"] = next_id(records)
        follow_up["due_date"] = follow_due.isoformat()
        follow_up["status"] = "pending"
        records.append(follow_up)
    record["status"] = "done"
    if store_all(records):
        print(f"Reminder {record['reminder_id']} marked as completed.")
        if follow_up is not None:
            print(f"Next {record['frequency']} reminder {follow_up['reminder_id']}"
                  f" due {follow_up['due_date']}.")


def read_choice(label, options):
    """Show numbered options and accept a number or the full name."""
    print(label)
    for index, option in enumerate(options, start=1):
        print(f"{index}. {option}")
    while True:
        value = input("Choice: ").strip().lower()
        if value.isascii() and value.isdigit() and 1 <= int(value) <= len(options):
            return options[int(value) - 1]
        if value in options:
            return value
        print(f"Enter a number from 1 to {len(options)}.")


def read_date(prompt):
    value = parse_date(input(prompt).strip())
    if value is None:
        print("Invalid date. Use YYYY-MM-DD, for example 2026-11-30.")
    return value


def read_amount(prompt):
    """Accept a finite, non-negative amount, including zero."""
    try:
        amount = float(input(prompt).strip())
        if not math.isfinite(amount) or amount < 0:
            raise ValueError
        return "%.2f" % amount
    except ValueError:
        print("Invalid amount. Enter a finite number of 0 or more.")
        return None


def parse_date(raw):
    """Return a date for a YYYY-MM-DD string, or None if invalid."""
    try:
        parsed = datetime.strptime(raw, DATE_FORMAT).date()
        return parsed if raw == parsed.isoformat() else None
    except (ValueError, TypeError):
        return None


def next_due_date(due, frequency, today=None):
    """Advance once, or skip missed dates when today is supplied."""
    if frequency not in ("monthly", "yearly"):
        return None
    today = today or due
    if frequency == "monthly":
        steps = max(1, (today.year - due.year) * 12 + today.month - due.month)
    else:
        steps = max(1, today.year - due.year)
    while True:
        months = steps if frequency == "monthly" else steps * 12
        year, month = divmod(due.year * 12 + due.month - 1 + months, 12)
        month += 1
        if year > 9999:
            return None
        candidate = date(year, month,
                         min(due.day, calendar.monthrange(year, month)[1]))
        if candidate > today:
            return candidate
        steps += 1


def days_label(days):
    """Describe a signed day gap, like 'overdue by 3 days'."""
    if days < 0:
        count = -days
        return f"overdue by {count} day" + ("s" if count != 1 else "")
    if days == 0:
        return "due today"
    return f"due in {days} day" + ("s" if days != 1 else "")


def validate_records(records):
    """Reject damaged rows instead of treating a failed load as empty."""
    if not isinstance(records, list):
        raise ValueError("Expected a list of reminder records.")
    ids = set()
    for record in records:
        if not isinstance(record, dict) or set(record) != set(CSV_HEADER):
            raise ValueError("Reminder columns do not match the agreed CSV format.")
        if any(not isinstance(record[key], str) or not record[key].strip()
               for key in CSV_HEADER):
            raise ValueError("A reminder row has missing or invalid fields.")
        identifier = record["reminder_id"]
        if (not identifier.startswith("R") or not identifier[1:].isascii()
                or not identifier[1:].isdigit() or identifier in ids):
            raise ValueError("Reminder ids must be unique and use R followed by digits.")
        ids.add(identifier)
        if (record["category"] not in CATEGORIES
                or record["frequency"] not in FREQUENCIES
                or record["status"] not in ("pending", "done")
                or parse_date(record["due_date"]) is None):
            raise ValueError("A reminder has an invalid category, frequency, status or date.")
        amount = float(record["amount"])
        if not math.isfinite(amount) or amount < 0:
            raise ValueError("Amounts must be finite numbers of 0 or more.")
    return records


def load_all():
    """Return records, [] for a new file, or None when loading fails."""
    global data_manager_failed
    if data_manager is not None and not data_manager_failed:
        try:
            rows = data_manager.load_records("reminders")
            return [dict(row) for row in validate_records(rows)]
        except FileNotFoundError:
            return []
        except (AttributeError, TypeError):
            data_manager_failed = True
            print("Data manager does not match the agreed interface, "
                  "so reminders are kept in data/reminders.csv instead.")
        except PermissionError:
            print("Could not load reminders: permission denied.")
            return None
        except UnicodeDecodeError:
            print("Could not load reminders: the file is not valid UTF-8 text.")
            return None
        except (csv.Error, ValueError) as error:
            print(f"Could not load reminders: invalid data ({error}).")
            return None
        except OSError:
            print("Could not load reminders: a file operation failed.")
            return None
    try:
        with open(CSV_FILE, newline="", encoding="utf-8") as handle:
            reader = csv.DictReader(handle, strict=True)
            if reader.fieldnames is None:
                return []
            if reader.fieldnames != CSV_HEADER:
                raise ValueError("CSV header does not match the agreed format.")
            return validate_records(list(reader))
    except FileNotFoundError:
        return []
    except PermissionError:
        print("Could not load reminders: permission denied.")
    except UnicodeDecodeError:
        print("Could not load reminders: the file is not valid UTF-8 text.")
    except (csv.Error, ValueError) as error:
        print(f"Could not load reminders: invalid data ({error}).")
    except OSError:
        print("Could not load reminders: a file operation failed.")
    return None


def use_manager(method, record_or_records):
    """Save through the data manager; False means the caller uses the CSV.

    A data manager that fails or does not match the agreed interface is
    skipped for the rest of this run, with one printed note.
    """
    global data_manager_failed
    if data_manager is None or data_manager_failed:
        return False
    if method == "save_records" and not hasattr(data_manager, "save_records"):
        return False
    try:
        result = getattr(data_manager, method)("reminders", record_or_records)
    except (AttributeError, TypeError):
        print("Data manager does not match the agreed interface, "
              "so reminders are kept in data/reminders.csv instead.")
    else:
        if result is not False:
            return True
        print("Data manager could not save, "
              "so reminders are kept in data/reminders.csv instead.")
    data_manager_failed = True
    return False


def save_record(record):
    """Return True after saving, or False after a reported failure."""
    try:
        validate_records([record])
        if use_manager("append_record", record):
            return True
        records = load_all()
        if records is None:
            return False
        validate_records(records + [record])
        os.makedirs(DATA_DIR, exist_ok=True)
        needs_header = (not os.path.exists(CSV_FILE)
                        or os.path.getsize(CSV_FILE) == 0)
        with open(CSV_FILE, "a", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=CSV_HEADER)
            if needs_header:
                writer.writeheader()
            writer.writerow(record)
        return True
    except FileNotFoundError:
        print("Could not save reminder: the storage path was not found.")
    except PermissionError:
        print("Could not save reminder: permission denied.")
    except UnicodeError:
        print("Could not save reminder: invalid text encoding.")
    except (csv.Error, ValueError) as error:
        print(f"Could not save reminder: invalid data ({error}).")
    except (AttributeError, TypeError):
        print("Could not save reminder: incompatible data manager interface.")
    except OSError:
        print("Could not save reminder: a file operation failed.")
    return False


def store_all(records):
    """Rewrite every record; used when existing records change."""
    try:
        validate_records(records)
        if use_manager("save_records", records):
            return True
        folder = os.path.dirname(os.path.abspath(CSV_FILE))
        os.makedirs(folder, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=folder) as temporary:
            path = os.path.join(temporary, "reminders.csv")
            with open(path, "w", newline="", encoding="utf-8") as handle:
                writer = csv.DictWriter(handle, fieldnames=CSV_HEADER)
                writer.writeheader()
                writer.writerows(records)
            os.replace(path, CSV_FILE)
        return True
    except FileNotFoundError:
        print("Could not update reminders: the storage path was not found.")
    except PermissionError:
        print("Could not update reminders: permission denied.")
    except UnicodeError:
        print("Could not update reminders: invalid text encoding.")
    except (csv.Error, ValueError) as error:
        print(f"Could not update reminders: invalid data ({error}).")
    except (AttributeError, TypeError):
        print("Could not update reminders: incompatible data manager interface.")
    except OSError:
        print("Could not update reminders: a file operation failed.")
    return False


def next_id(records):
    """Return the next reminder id like R004."""
    highest = 0
    for record in records:
        raw = record.get("reminder_id", "")
        if raw.startswith("R") and raw[1:].isdigit():
            highest = max(highest, int(raw[1:]))
    return f"R{highest + 1:03d}"


def format_record(record, with_days=False):
    """One line per reminder, like R001 | Gym | ... | Rs 499.00 | pending."""
    status = "completed" if record.get("status") == "done" else "pending"
    line = (f"{record.get('reminder_id', '-')} | {record.get('title', '-')} | "
            f"{record.get('category', '-')} | due {record.get('due_date', '-')} | "
            f"{record.get('frequency', '-')} | Rs {record.get('amount', '-')} | {status}")
    if with_days and status != "completed":
        due = parse_date(record.get("due_date", ""))
        if due is not None:
            line += f" | {days_label((due - date.today()).days)}"
    return line


def print_records(records, with_days=False):
    for record in records:
        print(format_record(record, with_days))


if __name__ == "__main__":
    run_module()