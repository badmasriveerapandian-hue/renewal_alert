from datetime import date
import household_tracker
import reminder_manager
import expense_analytics
import data_manager


def display_welcome():
    """Display the welcome message."""
    print("\n" + "=" * 50)
    print("WELCOME TO RENEWAL ALERT!")
    print("=" * 50)
    print("Your Personal Reminder and Expense Manager")
    print("\nKeep track of your household expenses,")
    print("subscriptions, prepaid balances and reminders.")
    print("\nEverything you need, all in one place!")
    print("=" * 50)


def display_startup_alerts():
    """Show a quick summary of urgent items on startup."""
    summary = data_manager.get_unified_dashboard_data()
    today_str = summary["as_of_date"]

    rem = summary["reminders"]
    exp = summary["expenses"]
    prep = summary["prepaid"]

    print(f"\n--- Quick Alert Check ({today_str}) ---")
    print(f"Reminders : {rem['overdue_count']} overdue | {rem['due_soon_count']} due today / next 7 days")
    print(f"Bills     : {exp['unpaid_count']} unpaid (Rs. {exp['unpaid_total']:.2f})")
    print(f"Prepaid   : {prep['expiring_or_expired_count']} expiring/expired | {prep['low_balance_count']} low balance (< Rs. 50)")


def display_menu():
    """Display the main menu."""
    print("\nMAIN MENU")
    print("-" * 50)
    print("1. Household Expenses")
    print("2. Subscriptions and Personal Reminders")
    print("3. Prepaid Balance and Expense Analytics")
    print("4. View Unified Dashboard")
    print("5. Data Management, Reports and Backup")
    print("6. Exit")
    print("-" * 50)
    print("You can enter a menu number or a menu name.")
    print("For example: 1 or household")
    print("-" * 50)


def get_user_choice():
    """Get and normalize the user's menu choice."""
    choice = input("\nWhat would you like to do? ").strip().lower()
    menu_aliases = {
        "1": "1",
        "household": "1",
        "expenses": "1",
        "2": "2",
        "reminders": "2",
        "subscriptions": "2",
        "3": "3",
        "prepaid": "3",
        "analytics": "3",
        "4": "4",
        "dashboard": "4",
        "5": "5",
        "data": "5",
        "reports": "5",
        "backup": "5",
        "6": "6",
        "exit": "6",
        "quit": "6",
    }
    return menu_aliases.get(choice, choice)


def process_choice(choice):
    """Open the selected module."""
    if choice == "1":
        print("\nOpening Household Expenses...")
        household_tracker.main()
    elif choice == "2":
        print("\nOpening Subscriptions and Personal Reminders...")
        reminder_manager.run_module()
    elif choice == "3":
        print("\nOpening Prepaid Balance and Expense Analytics...")
        expense_analytics.run_module()
    elif choice == "4":
        print("\nOpening your Unified Dashboard...")
        data_manager.display_live_dashboard()
    elif choice == "5":
        print("\nOpening Data Management, Reports and Backup...")
        data_manager.run_module()
    elif choice == "6":
        print("\nThank you for using Renewal Alert!")
        print("We hope to help you stay organized.")
        print("Have a wonderful day!")
        return False
    else:
        print("\nSorry, that choice was not recognized.")
        print("Please enter a number from 1 to 6,")
        print("or type a menu name such as dashboard.")
    return True


def main():
    """Main application controller."""
    try:
        data_manager.ensure_storage_ready()
        print(f"\nApplication storage is ready ({date.today().isoformat()}).")
    except (OSError, ValueError) as error:
        print("\nWarning: Some storage files could not be initialized.")
        print("Details:", error)
        print("You can still try opening the application modules.")

    display_welcome()
    display_startup_alerts()

    while True:
        display_menu()
        user_choice = get_user_choice()
        should_continue = process_choice(user_choice)
        if not should_continue:
            break
        print("\nReturning to the main menu...")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\nApplication interrupted.")
        print("Thank you for using Renewal Alert!")
    except EOFError:
        print("\n\nInput was closed. Thank you for using Renewal Alert!")