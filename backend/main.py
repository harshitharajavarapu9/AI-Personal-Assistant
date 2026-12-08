
from datetime import date, datetime, timedelta

from fastapi import FastAPI, HTTPException, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, EmailStr

from .database import get_connection
from .auth import (
    register_user,
    login_user,
    verify_access_token,
    change_password
)
from .ai_assistant import generate_daily_summary
from .reminders import get_due_reminders


app = FastAPI(
    title="AI Personal Assistant API",
    description="API for task management and productivity tracking",
    version="1.0"
)

security = HTTPBearer(auto_error=False)


# -----------------------------
# Request Models
# -----------------------------

class UserRegister(BaseModel):
    username: str
    email: EmailStr
    password: str


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class TaskCreate(BaseModel):
    title: str
    description: str = ""
    due_date: str = ""
    importance: str = "Medium"


class TaskUpdate(BaseModel):
    title: str | None = None
    description: str | None = None
    due_date: str | None = None
    priority: str | None = None
    status: str | None = None


class ChangePasswordRequest(BaseModel):
    current_password: str
    new_password: str


# -----------------------------
# Authentication
# -----------------------------

def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security)
):
    if credentials is None:
        raise HTTPException(
            status_code=401,
            detail="Please log in first."
        )

    token_data = verify_access_token(credentials.credentials)

    if not token_data:
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired token. Please log in again."
        )

    conn = get_connection()

    try:
        user = conn.execute(
            "SELECT id, username, email FROM users WHERE id=?",
            (token_data["user_id"],)
        ).fetchone()

        if not user:
            raise HTTPException(
                status_code=401,
                detail="User not found."
            )

        return dict(user)

    finally:
        conn.close()


# -----------------------------
# Home
# -----------------------------

@app.get("/")
def home():
    return {
        "message": "Welcome to AI Personal Assistant API"
    }


@app.get("/health")
def health():
    return {"status": "API is running"}


# -----------------------------
# Register
# -----------------------------

@app.post("/register")
def register(request: UserRegister):
    result = register_user(
        request.username,
        request.email,
        request.password
    )

    if not result["success"]:
        raise HTTPException(
            status_code=400,
            detail=result["message"]
        )

    return result


# -----------------------------
# Login
# -----------------------------

@app.post("/login")
def login(request: UserLogin):
    result = login_user(
        request.email,
        request.password
    )

    if not result["success"]:
        raise HTTPException(
            status_code=401,
            detail=result["message"]
        )

    return result


# -----------------------------
# Current User
# -----------------------------

@app.get("/me")
def get_profile(
    current_user: dict = Depends(get_current_user)
):
    return current_user


# -----------------------------
# Change Password
# -----------------------------

@app.post("/change-password")
def change_user_password(
    request: ChangePasswordRequest,
    current_user: dict = Depends(get_current_user)
):
    result = change_password(
        current_user["id"],
        request.current_password,
        request.new_password
    )

    if not result["success"]:
        raise HTTPException(
            status_code=400,
            detail=result["message"]
        )

    return result


# -----------------------------
# Get Tasks
# -----------------------------

@app.get("/tasks")
def get_tasks(
    current_user: dict = Depends(get_current_user)
):
    conn = get_connection()

    try:
        tasks = conn.execute(
            """
            SELECT * FROM tasks
            WHERE user_id=?
            ORDER BY id DESC
            """,
            (current_user["id"],)
        ).fetchall()

        return [dict(task) for task in tasks]

    finally:
        conn.close()


# -----------------------------
# Add Task
# -----------------------------

@app.post("/tasks")
def create_task(
    task: TaskCreate,
    current_user: dict = Depends(get_current_user)
):
    if not task.title.strip():
        raise HTTPException(
            status_code=400,
            detail="Task title cannot be empty."
        )

    if task.importance not in ["Low", "Medium", "High"]:
        raise HTTPException(
            status_code=400,
            detail="Importance must be Low, Medium, or High."
        )

    if task.due_date:
        try:
            date.fromisoformat(task.due_date)
        except ValueError:
            raise HTTPException(
                status_code=400,
                detail="Invalid due date. Use YYYY-MM-DD."
            )

    conn = get_connection()

    try:
        cursor = conn.execute(
            """
            INSERT INTO tasks
            (title, description, due_date, priority, status, user_id)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                task.title.strip(),
                task.description,
                task.due_date,
                task.importance,
                "Pending",
                current_user["id"]
            )
        )

        conn.commit()

        return {
            "message": "Task added successfully!",
            "task_id": cursor.lastrowid
        }

    finally:
        conn.close()


# -----------------------------
# Update Task
# -----------------------------

@app.put("/tasks/{task_id}")
def update_task(
    task_id: int,
    task: TaskUpdate,
    current_user: dict = Depends(get_current_user)
):
    allowed_fields = {
        "title",
        "description",
        "due_date",
        "priority",
        "status"
    }

    updates = task.model_dump(exclude_unset=True)

    if not updates:
        raise HTTPException(
            status_code=400,
            detail="No fields provided for update."
        )

    if "title" in updates and not updates["title"].strip():
        raise HTTPException(
            status_code=400,
            detail="Task title cannot be empty."
        )

    if "priority" in updates and updates["priority"] not in [
        "Low", "Medium", "High"
    ]:
        raise HTTPException(
            status_code=400,
            detail="Invalid priority."
        )

    if "status" in updates and updates["status"] not in [
        "Pending", "Completed"
    ]:
        raise HTTPException(
            status_code=400,
            detail="Invalid status."
        )

    if "due_date" in updates and updates["due_date"]:
        try:
            date.fromisoformat(updates["due_date"])
        except ValueError:
            raise HTTPException(
                status_code=400,
                detail="Invalid due date."
            )

    fields = [
        field for field in updates
        if field in allowed_fields
    ]

    values = [updates[field] for field in fields]

    set_clause = ", ".join(
        f"{field}=?" for field in fields
    )

    conn = get_connection()

    try:
        cursor = conn.execute(
            f"""
            UPDATE tasks
            SET {set_clause}
            WHERE id=? AND user_id=?
            """,
            values + [task_id, current_user["id"]]
        )

        conn.commit()

        if cursor.rowcount == 0:
            raise HTTPException(
                status_code=404,
                detail="Task not found."
            )

        return {
            "message": "Task updated successfully!"
        }

    finally:
        conn.close()


# -----------------------------
# Delete Task
# -----------------------------

@app.delete("/tasks/{task_id}")
def delete_task(
    task_id: int,
    current_user: dict = Depends(get_current_user)
):
    conn = get_connection()

    try:
        cursor = conn.execute(
            """
            DELETE FROM tasks
            WHERE id=? AND user_id=?
            """,
            (task_id, current_user["id"])
        )

        conn.commit()

        if cursor.rowcount == 0:
            raise HTTPException(
                status_code=404,
                detail="Task not found."
            )

        return {
            "message": "Task deleted successfully!"
        }

    finally:
        conn.close()


# -----------------------------
# Daily Summary
# -----------------------------

@app.get("/summary")
def daily_summary(
    current_user: dict = Depends(get_current_user)
):
    conn = get_connection()

    try:
        rows = conn.execute(
            """
            SELECT * FROM tasks
            WHERE user_id=?
            """,
            (current_user["id"],)
        ).fetchall()

        tasks = [dict(row) for row in rows]

        total = len(tasks)
        completed = sum(
            1 for task in tasks
            if task["status"] == "Completed"
        )
        pending = total - completed

        completion_rate = (
            round((completed / total) * 100, 1)
            if total else 0
        )

        summary = generate_daily_summary(tasks)

        return {
            "total_tasks": total,
            "completed_tasks": completed,
            "pending_tasks": pending,
            "completion_rate": completion_rate,
            "summary": summary
        }

    finally:
        conn.close()


# -----------------------------
# Reminders
# -----------------------------

@app.get("/reminders")
def reminders(
    current_user: dict = Depends(get_current_user)
):
    conn = get_connection()

    try:
        rows = conn.execute(
            """
            SELECT * FROM tasks
            WHERE user_id=?
            """,
            (current_user["id"],)
        ).fetchall()

        tasks = [dict(row) for row in rows]

        return get_due_reminders(tasks)

    finally:
        conn.close()


# -----------------------------
# Weekly Report
# -----------------------------

@app.get("/weekly-report")
def weekly_report(
    current_user: dict = Depends(get_current_user)
):
    today = datetime.now()
    week_ago = today - timedelta(days=7)

    conn = get_connection()

    try:
        rows = conn.execute(
            """
            SELECT * FROM tasks
            WHERE user_id=?
            AND created_at >= ?
            """,
            (
                current_user["id"],
                week_ago.strftime("%Y-%m-%d %H:%M:%S")
            )
        ).fetchall()

        tasks = [dict(row) for row in rows]

        total = len(tasks)

        completed = sum(
            1 for task in tasks
            if task["status"] == "Completed"
        )

        pending = total - completed

        rate = (
            round((completed / total) * 100, 1)
            if total else 0
        )

        return {
            "period": "Last 7 days",
            "total_tasks": total,
            "completed_tasks": completed,
            "pending_tasks": pending,
            "completion_rate": rate
        }

    finally:
        conn.close()
