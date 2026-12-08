
import os
from datetime import date
from dotenv import load_dotenv

load_dotenv()


def get_due_date(task):
    """Convert task due date into a date object."""
    value = task.get("due_date")

    if not value:
        return None

    try:
        return date.fromisoformat(str(value)[:10])
    except (ValueError, TypeError):
        return None


def generate_daily_summary(tasks):
    """Generate an AI or local daily productivity summary."""

    if not tasks:
        return "You have no tasks yet. Add a task to start planning your day."

    completed = [
        task for task in tasks
        if task["status"] == "Completed"
    ]

    pending = [
        task for task in tasks
        if task["status"] != "Completed"
    ]

    total = len(tasks)
    completed_count = len(completed)
    pending_count = len(pending)

    percentage = round((completed_count / total) * 100, 1)

    # Find overdue tasks
    today = date.today()

    overdue = [
        task for task in pending
        if get_due_date(task) and get_due_date(task) < today
    ]

    # Sort pending tasks by priority and deadline
    priority_order = {
        "High": 0,
        "Medium": 1,
        "Low": 2
    }

    pending.sort(
        key=lambda task: (
            priority_order.get(task.get("priority", "Medium"), 1),
            get_due_date(task) or date.max
        )
    )

    # OpenAI summary if API key is available
    api_key = os.getenv("OPENAI_API_KEY")

    if api_key:
        try:
            from openai import OpenAI

            client = OpenAI(api_key=api_key)

            task_details = [
                {
                    "title": task["title"],
                    "priority": task.get("priority", "Medium"),
                    "due_date": task.get("due_date", "Not set")
                }
                for task in pending
            ]

            prompt = f"""
            Create a concise and encouraging daily productivity report.

            Total tasks: {total}
            Completed tasks: {completed_count}
            Pending tasks: {pending_count}
            Completion rate: {percentage}%
            Overdue tasks: {[t["title"] for t in overdue]}
            Pending task details: {task_details}

            Include:
            1. Productivity progress.
            2. The most urgent task to complete first.
            3. Any overdue task warnings.
            4. One practical suggestion for today.

            Use simple and friendly language.
            """

            response = client.chat.completions.create(
                model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
                messages=[
                    {"role": "user", "content": prompt}
                ],
                temperature=0.4
            )

            return response.choices[0].message.content

        except Exception:
            return _fallback(
                completed_count,
                pending,
                overdue,
                percentage
            )

    return _fallback(
        completed_count,
        pending,
        overdue,
        percentage
    )


def _fallback(completed_count, pending, overdue, percentage):

    text = (
        f"📊 Productivity Report\n\n"
        f"Completed tasks: {completed_count}\n"
        f"Pending tasks: {len(pending)}\n"
        f"Completion rate: {percentage}%\n"
    )

    if overdue:
        text += "\n⚠️ Overdue Tasks:\n"

        for task in overdue:
            text += f"- {task['title']}\n"

    if pending:
        urgent = pending[0]

        text += (
            f"\n🎯 Next Priority Task:\n"
            f"{urgent['title']} ({urgent.get('priority', 'Medium')} priority)\n"
        )

        text += "\n💡 Suggestion:\n"
        text += "Focus on completing your highest-priority task first."

    else:
        text += (
            "\n🎉 Excellent work! All tasks are completed.\n"
            "Keep maintaining your productivity!"
        )

    return text
