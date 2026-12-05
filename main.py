from pathlib import Path
import sys

from analytics import ProductivityAnalyzer
from seed_data import seed_sample_tasks
from storage import DEFAULT_DATA_FILE, StorageError, TaskStorage, ValidationError
from visualizer import generate_dashboard


def print_tasks(tasks: list[dict]) -> None:
    if not tasks:
        print("No matching tasks found.")
        return
    print("\nID | Status      | Pri | Est  | Act  | Category      | Title")
    print("-" * 76)
    for t in tasks:
        act = str(t["actual_minutes"]) if t.get("actual_minutes") is not None else "-"
        print(
            f"{t['id']:<2} | {t['status']:<11} | {t['priority']:<3} | "
            f"{t['est_minutes']:<4} | {act:<4} | {str(t['category'])[:13]:<13} | {t['title']}"
        )
    print()


def prompt_int(label: str) -> int:
    raw = input(label).strip()
    try:
        return int(raw)
    except ValueError as exc:
        raise ValidationError("Please enter a valid whole number.") from exc


def prompt_optional_int(label: str) -> int | None:
    raw = input(label).strip()
    if raw == "":
        return None
    try:
        return int(raw)
    except ValueError as exc:
        raise ValidationError("Please enter a valid whole number or leave blank.") from exc


def run_menu(storage: TaskStorage) -> None:
    while True:
        print("=== Task & Productivity Tracker ===")
        print("1. Add Task")
        print("2. Display All Tasks")
        print("3. Search Tasks")
        print("4. Update Task")
        print("5. Delete Task")
        print("6. Run Productivity Analytics")
        print("7. Generate Visual Dashboard")
        print("8. Load Sample Data")
        print("0. Exit")

        choice = input("Select an option: ").strip()

        try:
            if choice == "1":
                title = input("Title: ")
                category = input("Category [General]: ") or "General"
                priority = prompt_int("Priority (1-5): ")
                est = prompt_int("Estimated minutes: ")
                task = storage.add_task(title, category, priority, est)
                print(f"Added task #{task['id']}: {task['title']}\n")

            elif choice == "2":
                print_tasks(storage.list_tasks())

            elif choice == "3":
                kw = input("Keyword (optional): ")
                cat = input("Category filter (optional): ").strip() or None
                st = input("Status filter TODO/IN_PROGRESS/DONE (optional): ").strip() or None
                print_tasks(storage.search_tasks(keyword=kw, category=cat, status=st))

            elif choice == "4":
                task_id = prompt_int("Task ID to update: ")
                title = input("New title (blank to keep): ").strip()
                category = input("New category (blank to keep): ").strip()
                priority = prompt_optional_int("New priority 1-5 (blank to keep): ")
                status = input("New status TODO/IN_PROGRESS/DONE (blank to keep): ").strip()
                est = prompt_optional_int("New estimated minutes (blank to keep): ")
                act = prompt_optional_int("New actual minutes (blank to keep): ")
                updated = storage.update_task(
                    task_id=task_id,
                    title=title if title else None,
                    category=category if category else None,
                    priority=priority,
                    status=status if status else None,
                    est_minutes=est,
                    actual_minutes=act,
                )
                print(f"Updated task #{updated['id']} ({updated['status']}).\n")

            elif choice == "5":
                task_id = prompt_int("Task ID to delete: ")
                removed = storage.delete_task(task_id)
                print(f"Deleted task #{removed['id']}: {removed['title']}\n")

            elif choice == "6":
                analyzer = ProductivityAnalyzer(storage.list_tasks())
                summary = analyzer.get_summary()
                print("\n--- Productivity Summary ---")
                for k, v in summary.items():
                    print(f"{k}: {v}")
                cat_df = analyzer.get_category_breakdown()
                if not cat_df.empty:
                    print("\n--- Category Breakdown ---")
                    print(cat_df.to_string(index=False))
                print()

            elif choice == "7":
                analyzer = ProductivityAnalyzer(storage.list_tasks())
                out = generate_dashboard(
                    analyzer.df,
                    analyzer.get_daily_trends(),
                    analyzer.get_category_breakdown(),
                    Path("reports/productivity_dashboard.png"),
                )
                print(f"Dashboard saved at: {out}\n")

            elif choice == "8":
                tasks = seed_sample_tasks(storage.file_path)
                print(f"Loaded {len(tasks)} sample tasks into {storage.file_path}\n")

            elif choice == "0":
                print("Exiting.")
                break

            else:
                print("Invalid option. Choose between 0 and 8.\n")

        except (ValidationError, KeyError, StorageError, ValueError) as exc:
            print(f"Error: {exc}\n")


if __name__ == "__main__":
    try:
        run_menu(TaskStorage(DEFAULT_DATA_FILE))
    except KeyboardInterrupt:
        print("\nInterrupted by user.")
        sys.exit(0)