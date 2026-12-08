
from datetime import date

def calculate_priority(due_date: str, importance: str = "Medium") -> str:
    """Calculate task priority using importance and due date."""

    importance = (importance or "Medium").capitalize()

    # Initial score based on importance
    score = {
        "Low": 0,
        "Medium": 1,
        "High": 2
    }.get(importance, 1)

    # Increase priority based on deadline
    if due_date:
        try:
            due = date.fromisoformat(due_date)
            days_left = (due - date.today()).days

            if days_left <= 0:
                score += 3
            elif days_left <= 2:
                score += 2
            elif days_left <= 7:
                score += 1

        except (ValueError, TypeError):
            pass

    # Final priority
    if score >= 3:
        return "High"
    elif score >= 1:
        return "Medium"
    else:
        return "Low"
