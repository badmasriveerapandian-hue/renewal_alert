import csv
import os
from datetime import datetime, date
from collections import defaultdict
EXPENSES_FILE = "household_expenses.csv"
FIELDNAMES = [
    "Date",
    "Category",
    "Description",
    "Amount",
    "Payment Status",
    "Due Date"
]
CATEGORIES = [
    "Milk and Dairy",
    "Gas Cylinder",
    "Electricity",
    "Water",
    "Groceries",
    "Rent",
    "Internet and Telephone",
    "Household Maintenance",
    "Other Household Expenses"
]


def create_file():
    if not os.path.exists(EXPENSES_FILE):
        with open(EXPENSES_FILE, "w", newline="", encoding="utf-8") as file:
            writer = csv.DictWriter(file, fieldnames=FIELDNAMES)
            writer.writeheader()


def read_expenses():
    create_file()
    with open(EXPENSES_FILE, "r", newline="", encoding="utf-8") as file:
        reader = csv.DictReader(file)
        return list(reader)


def save_expenses(expenses):
    create_file()
    with open(EXPENSES_FILE, "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=FIELDNAMES)
        writer.writeheader()
        writer.writerows(expenses)


def get_valid_date(prompt, allow_blank=False):
    while True:
        value = input(prompt).strip()
        if allow_blank and value == "":
            return ""
        try:
            datetime.strptime(value, "%Y-%m-%d")
            return value
        except ValueError:
            print("Please enter the date in YYYY-MM-DD format.")


def get_valid_amount(prompt):
    while True:
        value = input(prompt).strip()
        try:
            amount = float(value)
            if amount <= 0:
                print("Amount must be greater than zero.")
            else:
                return round(amount, 2)
        except ValueError:
            print("Please enter a valid number.")


def choose_category():
    print("\n===== EXPENSE CATEGORIES =====")
    for number, category in enumerate(CATEGORIES, start=1):
        print(str(number) + ". " + category)
    while True:
        choice = input("Select expense category: ").strip()
        if choice.isdigit():
            choice = int(choice)
            if 1 <= choice <= len(CATEGORIES):
                return CATEGORIES[choice - 1]
        print("Invalid choice. Please select a number from the list.")


def choose_payment_status():
    print("\n1. Paid")
    print("2. Unpaid")
    while True:
        choice = input("Select payment status: ").strip()
        if choice == "1":
            return "Paid"
        elif choice == "2":
            return "Unpaid"
        print("Please select 1 or 2.")


def get_category_description_prompt(category):
    prompts = {
        "Milk and Dairy": "Enter milk or dairy details, such as quantity or supplier: ",
        "Gas Cylinder": "Enter gas cylinder details or supplier name: ",
        "Electricity": "Enter electricity bill details or billing period: ",
        "Water": "Enter water bill details or billing period: ",
        "Groceries": "Enter grocery items or shopping details: ",
        "Rent": "Enter the rental month or other rent details: ",
        "Internet and Telephone": "Enter internet or telephone bill details: ",
        "Household Maintenance": "Enter maintenance or repair details: ",
        "Other Household Expenses": "Enter expense description: "
    }
    return prompts.get(category, "Enter expense description: ")


def get_category_date_prompt(category):
    prompts = {
        "Milk and Dairy": "Enter the purchase date (YYYY-MM-DD): ",
        "Gas Cylinder": "Enter the purchase date (YYYY-MM-DD): ",
        "Electricity": "Enter the bill date (YYYY-MM-DD): ",
        "Water": "Enter the bill date (YYYY-MM-DD): ",
        "Groceries": "Enter the shopping date (YYYY-MM-DD): ",
        "Rent": "Enter the rent payment date (YYYY-MM-DD): ",
        "Internet and Telephone": "Enter the bill date (YYYY-MM-DD): ",
        "Household Maintenance": "Enter the expense date (YYYY-MM-DD): ",
        "Other Household Expenses": "Enter the expense date (YYYY-MM-DD): "
    }
    return prompts.get(category, "Enter expense date (YYYY-MM-DD): ")


def add_expense():
    print("\n===== ADD HOUSEHOLD EXPENSE =====")
    print("Let's record your household expense.")
    category = choose_category()
    date_prompt = get_category_date_prompt(category)
    expense_date = get_valid_date(date_prompt)
    description_prompt = get_category_description_prompt(category)
    description = input(description_prompt).strip()
    while description == "":
        print("Description cannot be empty. Please enter the details.")
        description = input(description_prompt).strip()
    amount = get_valid_amount("Enter the total amount in rupees: ")
    payment_status = choose_payment_status()
    due_date = ""
    if payment_status == "Unpaid":
        due_date = get_valid_date(
            "Enter the payment due date (YYYY-MM-DD), or press Enter to skip: ",
            allow_blank=True
        )
    expense = {
        "Date": expense_date,
        "Category": category,
        "Description": description,
        "Amount": format(amount, ".2f"),
        "Payment Status": payment_status,
        "Due Date": due_date
    }
    with open(EXPENSES_FILE, "a", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=FIELDNAMES)
        writer.writerow(expense)
    print("\nGreat! Your household expense has been saved successfully.")
    print("Category:", category)
    print("Description:", description)
    print("Amount: Rs.", format(amount, ".2f"))
    print("Payment status:", payment_status)
    if payment_status == "Unpaid" and due_date:
        print("Payment due date:", due_date)
        print("Reminder: Please make the payment before the due date.")
    elif payment_status == "Unpaid":
        print("Remember to complete this payment later.")
    else:
        print("Payment recorded as completed.")


def display_expense(row, number=None):
    if number is not None:
        print("\nExpense", number)
    print("Date:", row.get("Date", ""))
    print("Category:", row.get("Category", ""))
    print("Description:", row.get("Description", ""))
    print("Amount: Rs.", row.get("Amount", ""))
    print("Payment status:", row.get("Payment Status", ""))
    if row.get("Due Date", ""):
        print("Due date:", row.get("Due Date", ""))


def view_expense_history():
    print("\n===== EXPENSE HISTORY =====")
    expenses = read_expenses()
    if not expenses:
        print("Your expense history is empty.")
        print("Add your first household expense to get started.")
        return
    expenses.sort(key=lambda row: row.get("Date", ""), reverse=True)

    for number, expense in enumerate(expenses, start=1):
        display_expense(expense, number)
    print("\nTotal expense records:", len(expenses))


def edit_or_delete_expense():
    print("\n===== EDIT OR DELETE EXPENSE =====")
    expenses = read_expenses()
    if not expenses:
        print("No expenses available to edit or delete.")
        return

    expenses.sort(key=lambda row: row.get("Date", ""), reverse=True)
    for number, row in enumerate(expenses, start=1):
        print(
            f"{number}. {row.get('Date', '')} | {row.get('Category', '')} | "
            f"{row.get('Description', '')} | Rs. {row.get('Amount', '')} | "
            f"{row.get('Payment Status', '')}"
        )

    choice = input(f"\nSelect expense number (1-{len(expenses)}) or 0 to cancel: ").strip()
    if not choice.isdigit():
        print("Invalid selection.")
        return
    idx = int(choice)
    if idx == 0:
        print("Cancelled.")
        return
    if not (1 <= idx <= len(expenses)):
        print("Selection out of range.")
        return

    selected = expenses[idx - 1]
    display_expense(selected, idx)

    print("\n1. Edit description or amount")
    print("2. Toggle payment status (Paid / Unpaid)")
    print("3. Delete expense")
    print("4. Cancel")
    action = input("Choose an action: ").strip()

    if action == "1":
        new_desc = input(f"New description (Enter to keep '{selected.get('Description', '')}'): ").strip()
        if new_desc:
            selected["Description"] = new_desc
        new_amt_raw = input(f"New amount in Rs (Enter to keep {selected.get('Amount', '')}): ").strip()
        if new_amt_raw:
            try:
                val = float(new_amt_raw)
                if val <= 0:
                    print("Amount must be greater than zero. Edit cancelled.")
                    return
                selected["Amount"] = format(round(val, 2), ".2f")
            except ValueError:
                print("Invalid amount. Edit cancelled.")
                return
        save_expenses(expenses)
        print("Expense updated successfully.")

    elif action == "2":
        current_status = selected.get("Payment Status", "Unpaid")
        selected["Payment Status"] = "Paid" if current_status.lower() == "unpaid" else "Unpaid"
        if selected["Payment Status"] == "Paid":
            selected["Due Date"] = ""
        save_expenses(expenses)
        print("Payment status updated to:", selected["Payment Status"])

    elif action == "3":
        confirm = input("Are you sure you want to delete this expense? (y/n): ").strip().lower()
        if confirm == "y":
            expenses.pop(idx - 1)
            save_expenses(expenses)
            print("Expense deleted.")
        else:
            print("Deletion cancelled.")

    else:
        print("Cancelled.")


def get_month_expenses(year, month):
    expenses = read_expenses()
    selected = []
    for expense in expenses:
        try:
            expense_date = datetime.strptime(
                expense.get("Date", ""), "%Y-%m-%d"
            )
            if expense_date.year == year and expense_date.month == month:
                selected.append(expense)
        except ValueError:
            continue
    return selected


def calculate_total(expenses):
    total = 0.0
    for expense in expenses:
        try:
            total += float(expense.get("Amount", 0))
        except (ValueError, TypeError):
            continue
    return total


def monthly_summary():
    print("\n===== MONTHLY EXPENSE SUMMARY =====")
    today = date.today()
    expenses = get_month_expenses(today.year, today.month)
    print("Month:", today.strftime("%B %Y"))

    if not expenses:
        print("No expenses recorded for this month yet.")
        print("Your monthly summary will appear after you add expenses.")
        return
    paid_expenses = [
        row for row in expenses
        if row.get("Payment Status", "").lower() == "paid"
    ]
    unpaid_expenses = [
        row for row in expenses
        if row.get("Payment Status", "").lower() == "unpaid"
    ]

    total = calculate_total(expenses)
    paid_total = calculate_total(paid_expenses)
    unpaid_total = calculate_total(unpaid_expenses)
    print("\nTotal household expenses: Rs.", format(total, ".2f"))
    print("Paid expenses: Rs.", format(paid_total, ".2f"))
    print("Unpaid expenses: Rs.", format(unpaid_total, ".2f"))
    print("\nPaid transactions:", len(paid_expenses))
    print("Unpaid transactions:", len(unpaid_expenses))
    print("Total transactions:", len(expenses))


def category_wise_breakdown():
    print("\n===== CATEGORY-WISE SPENDING =====")
    today = date.today()
    expenses = get_month_expenses(today.year, today.month)
    if not expenses:
        print("No expenses recorded for this month yet.")
        return
    category_totals = defaultdict(float)
    for expense in expenses:
        category = expense.get(
            "Category", "Other Household Expenses"
        )
        try:
            category_totals[category] += float(
                expense.get("Amount", 0)
            )
        except (ValueError, TypeError):
            continue
    grand_total = sum(category_totals.values())
    print("Month:", today.strftime("%B %Y"))
    print("\nYour spending by category:")
    for category in sorted(category_totals):
        cat_amt = category_totals[category]
        share = (cat_amt / grand_total * 100) if grand_total > 0 else 0
        print(
            f"{category}: Rs. {format(cat_amt, '.2f')} ({format(share, '.1f')}%)"
        )
    print(
        "\nTotal household spending: Rs.",
        format(grand_total, ".2f")
    )


def ask_month(prompt):
    while True:
        value = input(prompt).strip()

        try:
            return datetime.strptime(value, "%Y-%m")
        except ValueError:
            print(
                "Please enter the month in YYYY-MM format, "
                "for example 2026-11."
            )


def monthly_comparison():
    print("\n===== MONTHLY SPENDING COMPARISON =====")

    current_month = ask_month("Enter current month (YYYY-MM): ")
    previous_month = ask_month("Enter previous month (YYYY-MM): ")

    current_expenses = get_month_expenses(
        current_month.year, current_month.month
    )
    previous_expenses = get_month_expenses(
        previous_month.year, previous_month.month
    )
    current_total = calculate_total(current_expenses)
    previous_total = calculate_total(previous_expenses)
    print("\n", current_month.strftime("%B %Y"))
    print("Total: Rs.", format(current_total, ".2f"))

    print("\n", previous_month.strftime("%B %Y"))
    print("Total: Rs.", format(previous_total, ".2f"))
    difference = current_total - previous_total
    print("\nDifference: Rs.", format(abs(difference), ".2f"))
    if difference > 0:
        print("Spending increased compared with the previous month.")
        if previous_total > 0:
            percentage = (difference / previous_total) * 100
            print("Increase:", format(percentage, ".2f"), "%")
    elif difference < 0:
        print("Spending decreased compared with the previous month.")
        if previous_total > 0:
            percentage = (abs(difference) / previous_total) * 100
            print("Decrease:", format(percentage, ".2f"), "%")
    else:
        print("Spending remained the same.")


def show_categories():
    print("\n===== AVAILABLE EXPENSE CATEGORIES =====")
    for number, category in enumerate(CATEGORIES, start=1):
        print(str(number) + ". " + category)


def show_menu():
    print("\n========== HOUSEHOLD EXPENSE MANAGER ==========")
    print("1. Add Household Expense")
    print("2. View Expense History")
    print("3. Monthly Expense Summary")
    print("4. Category-wise Spending")
    print("5. Compare Monthly Spending")
    print("6. View Expense Categories")
    print("7. Edit or Delete Expense")
    print("0. Exit")
    print("===============================================")


def main():
    try:
        create_file()
    except (OSError, ValueError) as error:
        print("Unable to prepare the expense file:", error)
        return

    print("\nWelcome to the Household Expense Manager!")
    print("Your household expense records are ready.")
    print("Data file:", os.path.abspath(EXPENSES_FILE))

    while True:
        show_menu()
        choice = input("Enter your choice: ").strip()

        if choice == "1":
            add_expense()

        elif choice == "2":
            view_expense_history()

        elif choice == "3":
            monthly_summary()

        elif choice == "4":
            category_wise_breakdown()

        elif choice == "5":
            monthly_comparison()

        elif choice == "6":
            show_categories()

        elif choice == "7":
            edit_or_delete_expense()

        elif choice == "0":
            print("\nThank you for using Household Expense Manager.")
            print("Have a great day!")
            break

        else:
            print(
                "Invalid choice. Please select a number "
                "from 0 to 7."
            )


if __name__ == "__main__":
    main()