
from datetime import date


def get_due_reminders(tasks):
    """Return reminders for overdue, today's and upcoming tasks."""

    reminders = []
    today = date.today()

    for task in tasks:

        # Ignore completed tasks
        if task.get("status") == "Completed":
            continue

        due_date = task.get("due_date")

        if not due_date:
            continue

        try:
            due = date.fromisoformat(str(due_date)[:10])
        except (ValueError, TypeError):
            continue

        days_left = (due - today).days

        if days_left < 0:
            message = f"Overdue by {abs(days_left)} day(s)"

        elif days_left == 0:
            message = "Due today"

        elif days_left == 1:
            message = "Due tomorrow"

        elif days_left <= 7:
            message = f"Due in {days_left} days"

        else:
            continue

        reminders.append({
            "id": task["id"],
            "title": task["title"],
            "due_date": str(due),
            "message": message
        })

    # Show most urgent reminders first
    reminders.sort(
        key=lambda item: (
            date.fromisoformat(item["due_date"])
        )
    )

    return reminders
