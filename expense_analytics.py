"""
module 4 - prepaid expense analytics and recharge senter:
The module is designed to make prepaid service management easier by providing a separate interface focused on recharge information, balance monitoring, and service-wise management rather than general reminders.
It allows users to add new prepaid recharge records, view all saved services, check individual service details, identify low-balance services, monitor expiry dates, update balances, and delete existing prepaid records.
The module also uses CSV files to store information permanently, so the data remains available even after the program is closed.
METHODS AND FUNCTIONS USED
1. Importing Modules
The program uses the following Python modules:
csv: Used to read and write prepaid records, recharge history, and payment history in CSV files.
datetime: Used to validate recharge dates, calculate expiry dates, and determine the remaining validity days.
os: Used to check whether CSV files exist before reading them.
math: Used to check whether entered amounts are valid finite numbers.
2. Variables and Data Types
The program uses variables to store service names, recharge dates, recharge amounts, remaining balances, validity days, and expiry dates.
It uses strings for text information, integers for IDs and validity days, and floating-point numbers for recharge amounts and balances.
3. Lists and Dictionaries
Lists are used to store multiple records temporarily while reading from or writing to CSV files.
Dictionaries are used to represent individual prepaid records, recharge transactions, and payment records.
Each dictionary contains related information using keys and values.
4. User-Defined Functions
The program is divided into multiple functions to perform specific operations.
Examples include:
add_prepaid_record(): Adds a new prepaid recharge record.
prepaid_overview(): Displays all prepaid services along with their balances and validity status.
view_service_details(): Allows users to search for a particular prepaid service.
show_low_balance_services(): Identifies services whose remaining balance is below the amount specified by the user.
view_recharge_history(): Displays previous recharge transactions.
view_payment_history(): Displays payment records separately.
expense_balance_summary(): Calculates the total recharge amount and total available balance.
update_service_balance(): Updates the remaining balance of an existing prepaid record.
delete_service_record(): Deletes a selected prepaid record.
run_module(): Displays the main menu and controls the execution of the module.
5. CSV File Handling
The program uses CSV files for permanent data storage.
The following functions are used for storage operations:
read_csv_file(): Reads records from a CSV file.
write_csv_file(): Writes records into a CSV file.
load_prepaid_records(): Loads prepaid service records.
save_prepaid_records(): Saves prepaid service records.
load_recharge_history(): Loads recharge transaction history.
save_recharge_history(): Saves recharge transaction history.
load_payment_history(): Loads payment records.
save_payment_history(): Saves payment records.
These storage functions are kept separate so that they can later be connected to the shared data_manager.py module.
6. Input Validation and Exception Handling
The program validates user inputs to prevent incorrect information from being stored.
get_service_name(): Ensures that the service name is not empty.
get_date(): Validates the recharge date and checks that it is not in the future.
get_positive_amount(): Accepts only valid positive recharge amounts.
get_balance(): Ensures that the remaining balance is not negative or greater than the recharge amount.
get_validity_days(): Accepts only positive whole numbers for validity.
The try-except statements handle errors such as invalid dates, incorrect numbers, and invalid record IDs without abruptly terminating the program.
7. Date and Time Operations
The datetime module is used to calculate the expiry date by adding the validity period to the recharge date.
The get_status() function compares the expiry date with the current date and identifies the service as:
Expired
Expires today
Expiring soon
Active
It also calculates the number of days remaining or the number of days since expiry.
8. Conditional Statements
The program uses if-else statements to check conditions such as whether a record exists, whether a balance is low, whether an entered amount is valid, and whether a service should be updated or deleted.
9. Match-Case Statements
The match-case statement is used in the main menu to execute the appropriate function based on the numeric option selected by the user.
10. Loops
The while loop keeps the main menu running until the user chooses to return to the main menu.
The for loop is used to process prepaid records, recharge transactions, and payment history.
11. Record Identification
The program uses record_id, transaction_id, and payment_id to identify individual records and transactions.
The get_next_id() function generates the next available ID based on the existing records.
12. Built-In Functions and Operators
The program uses functions such as:
input(): Accepts information from the user.
print(): Displays information on the screen.
len(): Checks the number of records.
float(): Converts amount inputs into decimal numbers.
int(): Converts inputs into whole numbers.
round(): Rounds summary amounts to two decimal places.
append(): Adds new records to lists.
remove(): Removes a selected record from a list.
return: Ends a function and returns control to the calling function.
break: Exits the main menu loop.
"""

import csv
import datetime
import math
import os


PREPAID_FILE = "prepaid_records.csv"
RECHARGE_HISTORY_FILE = "recharge_history.csv"
PAYMENT_HISTORY_FILE = "payments.csv"

PREPAID_FIELDS = [
    "record_id",
    "service_name",
    "service_category",
    "recharge_date",
    "recharge_amount",
    "balance",
    "validity_days",
    "expiry_date"
]

HISTORY_FIELDS = [
    "transaction_id",
    "service_name",
    "recharge_date",
    "recharge_amount"
]

PAYMENT_FIELDS = [
    "payment_id",
    "date",
    "category",
    "description",
    "amount"
]


def read_csv_file(file_name):
    records = []

    if not os.path.exists(file_name):
        return records

    try:
        with open(file_name, "r", newline="", encoding="utf-8") as file:
            reader = csv.DictReader(file)

            for row in reader:
                records.append(row)

    except (OSError, csv.Error):
        print("Unable to read", file_name)

    return records


def write_csv_file(file_name, field_names, records):
    try:
        with open(file_name, "w", newline="", encoding="utf-8") as file:
            writer = csv.DictWriter(file, fieldnames=field_names)
            writer.writeheader()
            writer.writerows(records)

        return True

    except (OSError, csv.Error):
        print("Unable to save data in", file_name)
        return False


def load_prepaid_records():
    return read_csv_file(PREPAID_FILE)


def save_prepaid_records(records):
    return write_csv_file(PREPAID_FILE, PREPAID_FIELDS, records)


def load_recharge_history():
    return read_csv_file(RECHARGE_HISTORY_FILE)


def save_recharge_history(records):
    return write_csv_file(RECHARGE_HISTORY_FILE, HISTORY_FIELDS, records)


def load_payment_history():
    return read_csv_file(PAYMENT_HISTORY_FILE)


def save_payment_history(records):
    return write_csv_file(PAYMENT_HISTORY_FILE, PAYMENT_FIELDS, records)


def get_next_id(records, field_name):
    highest_id = 0

    for record in records:
        try:
            current_id = int(record[field_name])

            if current_id > highest_id:
                highest_id = current_id

        except (ValueError, KeyError):
            pass

    return highest_id + 1


def get_service_category():
    print("\nChoose the subscription / recharge category:")
    print("1. Mobile prepaid recharge")
    print("2. Mobile data pack")
    print("3. DTH / television recharge")
    print("4. Broadband / internet")
    print("5. Other prepaid service")

    categories = {
        "1": "Mobile Prepaid",
        "2": "Mobile Data Pack",
        "3": "DTH / Television",
        "4": "Broadband / Internet",
        "5": "Other Prepaid Service"
    }

    while True:
        choice = input("Enter category number (1-5): ").strip()

        if choice in categories:
            category = categories[choice]
            print("\nCategory selected:", category)

            if choice == "1":
                print("Enter the mobile operator and phone number label, if useful.")
            elif choice == "2":
                print("Enter the data-pack provider or plan name.")
            elif choice == "3":
                print("Enter the DTH provider or subscriber label.")
            elif choice == "4":
                print("Enter the internet provider or connection name.")
            else:
                print("Enter a clear name for this prepaid service.")

            return category

        print("Please select a category from 1 to 5.")


def get_service_name():
    while True:
        service_name = input("Enter service / provider name: ").strip()

        if service_name == "":
            print("Service name cannot be empty.")

        else:
            return service_name


def get_date(prompt):
    while True:
        date_text = input(prompt).strip()

        try:
            date_object = datetime.datetime.strptime(
                date_text, "%Y-%m-%d"
            ).date()

            if date_object > datetime.date.today():
                print("Recharge date cannot be in the future.")

            else:
                return date_text, date_object

        except ValueError:
            print("Enter a valid date in YYYY-MM-DD format.")


def get_positive_amount(prompt):
    while True:
        try:
            amount = float(input(prompt))

            if not math.isfinite(amount) or amount <= 0:
                print("Enter a finite amount greater than zero.")

            else:
                return amount

        except ValueError:
            print("Enter a valid number.")


def get_balance(recharge_amount):
    while True:
        try:
            balance = float(input("Enter remaining balance in Rs: "))

            if not math.isfinite(balance):
                print("Enter a valid balance amount.")

            elif balance < 0:
                print("Balance cannot be negative.")

            elif balance > recharge_amount:
                print("Balance cannot be greater than recharge amount.")

            else:
                return balance

        except ValueError:
            print("Enter a valid number.")


def get_validity_days():
    while True:
        try:
            days = int(input("Enter the plan validity in whole days: "))

            if days <= 0:
                print("Validity must be greater than zero.")

            else:
                return days

        except ValueError:
            print("Enter a whole number of days.")


def get_expiry_date():
    while True:
        date_text = input(
            "Enter the service expiry date (YYYY-MM-DD): "
        ).strip()

        try:
            expiry_date = datetime.datetime.strptime(
                date_text, "%Y-%m-%d"
            ).date()

            if expiry_date < datetime.date.today():
                print("Expiry date cannot be earlier than today for a new record.")
            else:
                return date_text, expiry_date

        except ValueError:
            print("Enter a valid date in YYYY-MM-DD format.")


def get_status(expiry_date):
    today = datetime.date.today()
    days_left = (expiry_date - today).days

    if days_left < 0:
        status = "Expired"

    elif days_left == 0:
        status = "Expires today"

    elif days_left <= 7:
        status = "Expiring soon"

    else:
        status = "Active"

    return status, days_left


def show_service_record(record):
    expiry_date = datetime.datetime.strptime(
        record["expiry_date"], "%Y-%m-%d"
    ).date()

    status, days_left = get_status(expiry_date)

    print("\nRecord ID:", record["record_id"])
    print("Category:", record.get("service_category", "Prepaid Service"))
    print("Service:", record["service_name"])
    print("Recharge date:", record["recharge_date"])
    print("Recharge amount: Rs.", record["recharge_amount"])
    print("Remaining balance: Rs.", record["balance"])
    print("Expiry date:", record["expiry_date"])
    print("Validity status:", status)

    if days_left >= 0:
        print("Days remaining:", days_left)

    else:
        print("Days expired:", abs(days_left))


def add_prepaid_record():
    print("\n--- New Prepaid Recharge ---")

    records = load_prepaid_records()
    recharge_history = load_recharge_history()
    payments = load_payment_history()

    service_category = get_service_category()
    service_name = get_service_name()

    print("\n--- Recharge Date ---")
    print("Enter the date on which this recharge / subscription was purchased.")
    recharge_date, recharge_date_object = get_date(
        "Recharge date (YYYY-MM-DD): "
    )

    recharge_amount = get_positive_amount(
        "Enter recharge amount in Rs: "
    )

    balance = get_balance(recharge_amount)

    print("\n--- Validity / Expiry Details ---")
    print("Choose the validity period of your recharge:")
    print("1. 28 days")
    print("2. 56 days")
    print("3. 84 days")
    print("4. Others - Enter custom validity")
    print("5. Enter exact expiry date")

    while True:
        expiry_choice = input("Select an option (1-5): ").strip()

        if expiry_choice == "1":
            validity_days = 28

        elif expiry_choice == "2":
            validity_days = 56

        elif expiry_choice == "3":
            validity_days = 84

        elif expiry_choice == "4":
            print("\n--- Custom Validity Period ---")
            print("Enter the validity period in days.")
            print("This option supports any duration, including")
            print("90, 180, 365 days or more.")

            validity_days = get_validity_days()

        elif expiry_choice == "5":
            expiry_date, expiry_date_object = get_expiry_date()

            validity_days = (
                expiry_date_object - recharge_date_object
            ).days

            if validity_days <= 0:
                print("Expiry date must be after the recharge date.")
                continue

            break

        else:
            print("Please select a valid option from 1 to 5.")
            continue

        expiry_date_object = recharge_date_object + datetime.timedelta(
            days=validity_days
        )

        expiry_date = expiry_date_object.strftime("%Y-%m-%d")

        break

    record = {
        "record_id": str(get_next_id(records, "record_id")),
        "service_name": service_name,
        "service_category": service_category,
        "recharge_date": recharge_date,
        "recharge_amount": str(recharge_amount),
        "balance": str(balance),
        "validity_days": str(validity_days),
        "expiry_date": expiry_date
    }

    records.append(record)

    history_record = {
        "transaction_id": str(
            get_next_id(recharge_history, "transaction_id")
        ),
        "service_name": service_name,
        "recharge_date": recharge_date,
        "recharge_amount": str(recharge_amount)
    }

    recharge_history.append(history_record)

    payment_record = {
        "payment_id": str(get_next_id(payments, "payment_id")),
        "date": recharge_date,
        "category": service_category + " Recharge",
        "description": service_name,
        "amount": str(recharge_amount)
    }

    payments.append(payment_record)

    prepaid_saved = save_prepaid_records(records)
    history_saved = save_recharge_history(recharge_history)
    payments_saved = save_payment_history(payments)

    if prepaid_saved and history_saved and payments_saved:
        print("\nRecharge record saved successfully.")

    else:
        print("\nSome data could not be saved. Please check the CSV files.")


def prepaid_overview():
    print("\n--- Prepaid Balance Overview ---")

    records = load_prepaid_records()

    if len(records) == 0:
        print("No prepaid services have been saved.")
        return

    for record in records:
        show_service_record(record)


def find_service_records(service_name, records):
    matches = []

    for record in records:
        if record["service_name"].lower() == service_name.lower():
            matches.append(record)

    return matches


def view_service_details():
    print("\n--- Find a Prepaid Service ---")

    records = load_prepaid_records()

    if len(records) == 0:
        print("No prepaid services have been saved.")
        return

    service_name = get_service_name()
    matches = find_service_records(service_name, records)

    if len(matches) == 0:
        print("No matching service was found.")
        return

    for record in matches:
        show_service_record(record)


def show_low_balance_services():
    print("\n--- Low Balance Services ---")

    records = load_prepaid_records()

    if len(records) == 0:
        print("No prepaid services have been saved.")
        return

    try:
        limit = float(input("Show services with balance below Rs: "))

        if not math.isfinite(limit) or limit < 0:
            print("Enter a valid non-negative balance limit.")
            return

    except ValueError:
        print("Enter a valid balance amount.")
        return

    found = False

    for record in records:
        if float(record["balance"]) < limit:
            show_service_record(record)
            found = True

    if not found:
        print("No services were found below that balance.")


def view_recharge_history():
    print("\n--- Recharge History ---")

    history = load_recharge_history()

    if len(history) == 0:
        print("No recharge transactions have been recorded.")
        return

    for transaction in history:
        print("\nTransaction ID:", transaction["transaction_id"])
        print("Service:", transaction["service_name"])
        print("Recharge date:", transaction["recharge_date"])
        print("Recharge amount: Rs.", transaction["recharge_amount"])


def view_payment_history():
    print("\n--- Payment History ---")

    payments = load_payment_history()

    if len(payments) == 0:
        print("No payment transactions have been recorded.")
        return

    for payment in payments:
        print("\nPayment ID:", payment["payment_id"])
        print("Date:", payment["date"])
        print("Category:", payment["category"])
        print("Description:", payment["description"])
        print("Amount: Rs.", payment["amount"])


def expense_balance_summary():
    print("\n--- Recharge and Balance Summary ---")

    records = load_prepaid_records()

    total_recharge_amount = 0
    total_balance = 0

    for record in records:
        total_recharge_amount += float(record["recharge_amount"])
        total_balance += float(record["balance"])

    print(
        "Total recorded recharge amount: Rs.",
        round(total_recharge_amount, 2)
    )

    print(
        "Total available balance: Rs.",
        round(total_balance, 2)
    )

    if len(records) == 0:
        print("No prepaid records are available for the summary.")


def update_service_balance():
    print("\n--- Update Prepaid Balance ---")

    records = load_prepaid_records()

    if len(records) == 0:
        print("No prepaid records have been saved.")
        return

    try:
        record_id = int(input("Enter record ID to update: "))

    except ValueError:
        print("Enter a valid record ID.")
        return

    for record in records:
        if int(record["record_id"]) == record_id:
            recharge_amount = float(record["recharge_amount"])
            new_balance = get_balance(recharge_amount)

            record["balance"] = str(new_balance)

            if save_prepaid_records(records):
                print("Balance updated successfully.")

            return

    print("Record ID not found.")


def delete_service_record():
    print("\n--- Delete Prepaid Record ---")

    records = load_prepaid_records()

    if len(records) == 0:
        print("No prepaid records have been saved.")
        return

    try:
        record_id = int(input("Enter record ID to delete: "))

    except ValueError:
        print("Enter a valid record ID.")
        return

    for record in records:
        if int(record["record_id"]) == record_id:
            print("Selected service:", record["service_name"])

            confirm = input(
                "Delete this prepaid record? (y/n): "
            ).strip().lower()

            if confirm == "y":
                records.remove(record)

                if save_prepaid_records(records):
                    print("Prepaid record deleted.")

            else:
                print("Deletion cancelled.")

            return

    print("Record ID not found.")


def run_module():
    print("\n====================================")
    print("   WELCOME TO PREPAID RECHARGE CENTRE")
    print("====================================")
    print("Manage prepaid services, recharge details,")
    print("balances, payment history and expiry dates.")
    print("Choose an option below to get started.")

    while True:
        print("\n====================================")
        print("       PREPAID RECHARGE CENTRE")
        print("====================================")

        print("1. Add New Recharge")
        print("2. Prepaid Balance Overview")
        print("3. Find Service and View Details")
        print("4. Identify Low-Balance Services")
        print("5. View Recharge History")
        print("6. View Payment History")
        print("7. Recharge and Balance Summary")
        print("8. Update Existing Service Balance")
        print("9. Delete Prepaid Record")
        print("10. Return to Main Menu")

        choice = input("\nSelect an option: ").strip()

        match choice:
            case "1":
                add_prepaid_record()

            case "2":
                prepaid_overview()

            case "3":
                view_service_details()

            case "4":
                show_low_balance_services()

            case "5":
                view_recharge_history()

            case "6":
                view_payment_history()

            case "7":
                expense_balance_summary()

            case "8":
                update_service_balance()

            case "9":
                delete_service_record()

            case "10":
                print("Returning to the main menu.")
                break

            case _:
                print("That option is not available.")
                print("Please enter a number from 1 to 10 shown in the menu.")


if __name__ == "__main__":
    run_module()