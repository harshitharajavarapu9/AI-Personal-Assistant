
from .database import get_connection
from .priority import calculate_priority
from datetime import date, datetime, timedelta


def list_tasks():
    with get_connection() as conn:
        rows = conn.execute("""
            SELECT * FROM tasks
            ORDER BY CASE priority
                WHEN 'High' THEN 1
                WHEN 'Medium' THEN 2
                ELSE 3
            END,
            CASE status
                WHEN 'Pending' THEN 1
                ELSE 2
            END, due_date
        """).fetchall()

        return [dict(row) for row in rows]


def create_task(data):
    priority = calculate_priority(
        data.get("due_date", ""),
        data.get("priority", "Medium")
    )

    with get_connection() as conn:
        cur = conn.execute(
            """INSERT INTO tasks
            (title, description, due_date, priority, status)
            VALUES (?, ?, ?, ?, ?)""",
            (
                data["title"],
                data.get("description", ""),
                data.get("due_date", ""),
                priority,
                data.get("status", "Pending")
            )
        )

        conn.commit()

        row = conn.execute(
            "SELECT * FROM tasks WHERE id=?",
            (cur.lastrowid,)
        ).fetchone()

        return dict(row)


def update_task(task_id, data):
    allowed = {
        "title", "description", "due_date",
        "priority", "status"
    }

    fields = {
        k: v for k, v in data.items()
        if k in allowed
    }

    if "due_date" in fields or "priority" in fields:
        current = next(
            (t for t in list_tasks() if t["id"] == task_id),
            None
        )

        if current:
            fields["priority"] = calculate_priority(
                fields.get("due_date", current["due_date"]),
                fields.get("priority", current["priority"])
            )

    if not fields:
        return next(
            (t for t in list_tasks() if t["id"] == task_id),
            None
        )

    assignments = ", ".join(
        f"{key}=?" for key in fields
    )

    with get_connection() as conn:
        conn.execute(
            f"UPDATE tasks SET {assignments} WHERE id=?",
            (*fields.values(), task_id)
        )

        conn.commit()

        row = conn.execute(
            "SELECT * FROM tasks WHERE id=?",
            (task_id,)
        ).fetchone()

        return dict(row) if row else None


def delete_task(task_id):
    with get_connection() as conn:
        cur = conn.execute(
            "DELETE FROM tasks WHERE id=?",
            (task_id,)
        )

        conn.commit()
        return cur.rowcount > 0


def daily_summary(tasks):
    total = len(tasks)

    completed = sum(
        t["status"] == "Completed" for t in tasks
    )

    pending = total - completed
    overdue = 0

    for task in tasks:
        if task["status"] != "Completed" and task.get("due_date"):
            try:
                overdue += (
                    date.fromisoformat(task["due_date"]) < date.today()
                )
            except ValueError:
                pass

    return {
        "total": total,
        "completed": completed,
        "pending": pending,
        "overdue": overdue,
        "completion_rate": round(
            completed / total * 100, 1
        ) if total else 0
    }


def weekly_report():
    """Generate a report for tasks created in the last 7 days."""

    today = date.today()
    week_start = today - timedelta(days=6)

    with get_connection() as conn:
        rows = conn.execute("""
            SELECT * FROM tasks
            WHERE date(created_at) BETWEEN ? AND ?
            ORDER BY created_at DESC
        """, (
            week_start.isoformat(),
            today.isoformat()
        )).fetchall()

    tasks = [dict(row) for row in rows]

    total = len(tasks)

    completed_tasks = [
        t for t in tasks
        if t["status"] == "Completed"
    ]

    pending_tasks = [
        t for t in tasks
        if t["status"] != "Completed"
    ]

    completed = len(completed_tasks)
    pending = len(pending_tasks)

    percentage = round(
        completed / total * 100, 1
    ) if total else 0

    return {
        "week_start": week_start.isoformat(),
        "week_end": today.isoformat(),
        "total": total,
        "completed": completed,
        "pending": pending,
        "completion_rate": percentage,
        "completed_tasks": [
            t["title"] for t in completed_tasks
        ]
    }
