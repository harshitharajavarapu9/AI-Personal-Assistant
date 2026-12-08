
import os
import calendar
import csv
import io

from datetime import date

import requests
import streamlit as st
import plotly.graph_objects as go


# --------------------------------------------------
# PAGE CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="AI Personal Assistant",
    page_icon="🤖",
    layout="wide"
)

API_URL = os.getenv(
    "API_URL",
    "http://127.0.0.1:8000"
)


# --------------------------------------------------
# SESSION STATE
# --------------------------------------------------

if "access_token" not in st.session_state:
    st.session_state.access_token = None

if "user" not in st.session_state:
    st.session_state.user = None


# --------------------------------------------------
# API REQUEST FUNCTION
# --------------------------------------------------

def api_request(method, endpoint, data=None):

    headers = {}

    token = st.session_state.get("access_token")

    if token:
        headers["Authorization"] = f"Bearer {token}"

    try:

        response = requests.request(
            method,
            f"{API_URL}{endpoint}",
            json=data,
            headers=headers,
            timeout=15
        )

        if response.status_code == 401:

            if endpoint in ["/login", "/register"]:

                try:
                    message = response.json().get(
                        "detail",
                        "Invalid login details."
                    )
                except Exception:
                    message = "Login failed."

                st.error(str(message))
                return None

            if token:

                st.session_state.access_token = None
                st.session_state.user = None

                st.error(
                    "Your session has expired. "
                    "Please log in again."
                )

                st.rerun()

            st.error("Please log in to continue.")
            return None

        if not response.ok:

            try:
                message = response.json().get(
                    "detail",
                    response.text
                )
            except Exception:
                message = response.text

            st.error(f"Error: {message}")
            return None

        if response.status_code == 204 or not response.text:
            return {}

        return response.json()

    except requests.exceptions.ConnectionError:

        st.error(
            "Cannot connect to backend. "
            "Please start the FastAPI server."
        )

        return None

    except requests.exceptions.Timeout:

        st.error("Server response timed out.")
        return None

    except Exception as error:

        st.error(f"Something went wrong: {error}")
        return None


# --------------------------------------------------
# LOGIN AND REGISTER
# --------------------------------------------------

def login_page():

    st.title("🤖 AI Personal Assistant")

    st.write(
        "Plan your day and improve your productivity."
    )

    st.divider()

    login_tab, register_tab = st.tabs(
        ["🔐 Login", "📝 Register"]
    )

    # LOGIN
    with login_tab:

        st.subheader("Login to Your Account")

        with st.form("login_form"):

            email = st.text_input("Email Address")

            password = st.text_input(
                "Password",
                type="password"
            )

            login_button = st.form_submit_button(
                "Login",
                use_container_width=True
            )

        if login_button:

            if not email or not password:

                st.warning(
                    "Please enter email and password."
                )

            else:

                result = api_request(
                    "POST",
                    "/login",
                    {
                        "email": email,
                        "password": password
                    }
                )

                if result and result.get("access_token"):

                    st.session_state.access_token = (
                        result["access_token"]
                    )

                    st.session_state.user = result.get(
                        "user",
                        {}
                    )

                    st.success("Login successful!")
                    st.rerun()

    # REGISTER
    with register_tab:

        st.subheader("Create a New Account")

        with st.form("register_form"):

            username = st.text_input("Username")

            reg_email = st.text_input("Email Address")

            reg_password = st.text_input(
                "Password",
                type="password"
            )

            confirm_password = st.text_input(
                "Confirm Password",
                type="password"
            )

            register_button = st.form_submit_button(
                "Register",
                use_container_width=True
            )

        if register_button:

            if not username or not reg_email or not reg_password:

                st.warning("Please fill in all fields.")

            elif len(reg_password) < 8:

                st.warning(
                    "Password must contain at least 8 characters."
                )

            elif reg_password != confirm_password:

                st.error("Passwords do not match.")

            else:

                result = api_request(
                    "POST",
                    "/register",
                    {
                        "username": username,
                        "email": reg_email,
                        "password": reg_password
                    }
                )

                if result and result.get("success"):

                    st.success(
                        "Registration successful! Please log in."
                    )


# --------------------------------------------------
# CHANGE PASSWORD
# --------------------------------------------------

def change_password_page():

    st.title("🔑 Change Password")

    with st.form("change_password_form"):

        current_password = st.text_input(
            "Current Password",
            type="password"
        )

        new_password = st.text_input(
            "New Password",
            type="password"
        )

        confirm_password = st.text_input(
            "Confirm New Password",
            type="password"
        )

        submit = st.form_submit_button(
            "Update Password"
        )

    if submit:

        if not current_password or not new_password:

            st.warning("Please fill in all fields.")

        elif len(new_password) < 8:

            st.warning(
                "Password must contain at least 8 characters."
            )

        elif new_password != confirm_password:

            st.error("New passwords do not match.")

        else:

            result = api_request(
                "POST",
                "/change-password",
                {
                    "current_password": current_password,
                    "new_password": new_password
                }
            )

            if result and result.get("success"):

                st.success(
                    "Password changed successfully!"
                )

    if st.button("⬅ Back to Dashboard"):
        st.rerun()


# --------------------------------------------------
# DASHBOARD
# --------------------------------------------------

def dashboard():

    user = st.session_state.get("user") or {}

    username = user.get("username", "User")

    st.sidebar.title("🤖 AI Assistant")

    st.sidebar.write(
        f"Welcome, **{username}**!"
    )

    page = st.sidebar.radio(
        "Navigation",
        ["Dashboard", "Change Password"]
    )

    st.sidebar.divider()

    if st.sidebar.button(
        "🚪 Logout",
        use_container_width=True
    ):

        st.session_state.access_token = None
        st.session_state.user = None

        st.rerun()

    if page == "Change Password":

        change_password_page()
        return

    # --------------------------------------------------
    # DASHBOARD DATA
    # --------------------------------------------------

    st.title("🤖 AI Personal Assistant")

    st.write(
        "Plan your day, prioritize tasks "
        "and understand your productivity."
    )

    tasks_data = api_request(
        "GET",
        "/tasks"
    )

    if tasks_data is None:
        return

    tasks = (
        tasks_data
        if isinstance(tasks_data, list)
        else tasks_data.get("tasks", [])
    )

    summary_data = api_request(
        "GET",
        "/summary"
    )

    reminders_data = api_request(
        "GET",
        "/reminders"
    )

    reminders = (
        reminders_data
        if isinstance(reminders_data, list)
        else (reminders_data or {}).get("reminders", [])
    )

    # --------------------------------------------------
    # DASHBOARD OVERVIEW
    # --------------------------------------------------

    total = len(tasks)

    completed = [
        task for task in tasks
        if task.get("status") == "Completed"
    ]

    pending = [
        task for task in tasks
        if task.get("status") != "Completed"
    ]

    completed_count = len(completed)

    pending_count = len(pending)

    completion_rate = (
        round(completed_count / total * 100, 1)
        if total else 0
    )

    # Count overdue pending tasks and high-priority pending tasks.
    overdue_tasks = []

    for task in pending:
        task_due_date = task.get("due_date")

        if not task_due_date:
            continue

        try:
            parsed_due_date = date.fromisoformat(
                str(task_due_date)[:10]
            )

            if parsed_due_date < date.today():
                overdue_tasks.append(task)

        except (ValueError, TypeError):
            continue

    overdue_count = len(overdue_tasks)

    high_priority_pending = [
        task for task in pending
        if str(task.get("priority", "Medium")).lower() == "high"
    ]

    high_priority_count = len(high_priority_pending)

    st.subheader("📊 Dashboard Overview")

    c1, c2, c3, c4 = st.columns(4)

    c1.metric("Total Tasks", total)

    c2.metric("Completed", completed_count)

    c3.metric("Pending", pending_count)

    c4.metric("Completion Rate", f"{completion_rate}%")

    st.subheader("📌 Additional Task Statistics")

    c5, c6 = st.columns(2)

    c5.metric("Overdue Tasks", overdue_count)

    c6.metric("High-Priority Pending Tasks", high_priority_count)

    st.divider()

    # --------------------------------------------------
    # ADD TASK
    # --------------------------------------------------

    st.subheader("➕ Add a Task")

    with st.form("add_task_form"):

        title = st.text_input("Task Title")

        description = st.text_area("Description")

        due_date = st.date_input(
            "Due Date",
            value=date.today()
        )

        importance = st.selectbox(
            "Importance",
            ["Low", "Medium", "High"],
            index=1
        )

        add_button = st.form_submit_button(
            "Add Task",
            use_container_width=True
        )

    if add_button:

        if not title.strip():

            st.warning("Please enter a task title.")

        else:

            result = api_request(
                "POST",
                "/tasks",
                {
                    "title": title.strip(),
                    "description": description,
                    "due_date": str(due_date),
                    "importance": importance
                }
            )

            if result is not None:

                st.success("Task added successfully!")
                st.rerun()

    st.divider()

    # --------------------------------------------------
    # SEARCH AND FILTER
    # --------------------------------------------------

    st.subheader("📋 Your Tasks")

    search_text = st.text_input(
        "🔍 Search tasks",
        placeholder="Enter task title..."
    )

    f1, f2 = st.columns(2)

    with f1:

        status_filter = st.selectbox(
            "Filter by Status",
            ["All", "Pending", "Completed"]
        )

    with f2:

        priority_filter = st.selectbox(
            "Filter by Priority",
            ["All", "High", "Medium", "Low"]
        )

    filtered_tasks = tasks.copy()

    if search_text:

        filtered_tasks = [
            task for task in filtered_tasks
            if search_text.lower()
            in task.get("title", "").lower()
        ]

    if status_filter != "All":

        filtered_tasks = [
            task for task in filtered_tasks
            if task.get("status") == status_filter
        ]

    if priority_filter != "All":

        filtered_tasks = [
            task for task in filtered_tasks
            if task.get("priority") == priority_filter
        ]

    # --------------------------------------------------
    # DISPLAY AND EDIT TASKS
    # --------------------------------------------------

    if not filtered_tasks:

        st.info("No matching tasks found.")

    for task in filtered_tasks:

        task_id = task.get("id")

        task_title = task.get("title", "")

        task_description = task.get("description", "")

        task_due_date = task.get("due_date", "")

        task_priority = task.get("priority", "Medium")

        task_status = task.get("status", "Pending")

        with st.container(border=True):

            st.markdown(f"### {task_title}")

            st.write(f"**Task ID:** {task_id}")

            st.write(
                f"**Description:** {task_description or 'No description'}"
            )

            st.write(
                f"**Due Date:** {task_due_date or 'Not set'}"
            )

            st.write(f"**Priority:** {task_priority}")

            st.write(f"**Status:** {task_status}")

            # EDIT TASK
            with st.expander("✏️ Edit Task"):

                try:

                    existing_date = (
                        date.fromisoformat(
                            str(task_due_date)[:10]
                        )
                        if task_due_date
                        else date.today()
                    )

                except (ValueError, TypeError):

                    existing_date = date.today()

                priority_options = [
                    "Low",
                    "Medium",
                    "High"
                ]

                existing_priority = (
                    task_priority
                    if task_priority in priority_options
                    else "Medium"
                )

                with st.form(f"edit_form_{task_id}"):

                    edited_title = st.text_input(
                        "Task Title",
                        value=task_title,
                        key=f"edit_title_{task_id}"
                    )

                    edited_description = st.text_area(
                        "Description",
                        value=task_description,
                        key=f"edit_description_{task_id}"
                    )

                    edited_due_date = st.date_input(
                        "Due Date",
                        value=existing_date,
                        key=f"edit_date_{task_id}"
                    )

                    edited_priority = st.selectbox(
                        "Importance",
                        priority_options,
                        index=priority_options.index(
                            existing_priority
                        ),
                        key=f"edit_priority_{task_id}"
                    )

                    save_edit = st.form_submit_button(
                        "💾 Save Changes",
                        use_container_width=True
                    )

                if save_edit:

                    if not edited_title.strip():

                        st.warning(
                            "Task title cannot be empty."
                        )

                    else:

                        result = api_request(
                            "PUT",
                            f"/tasks/{task_id}",
                            {
                                "title": edited_title.strip(),
                                "description": edited_description,
                                "due_date": str(edited_due_date),
                                "priority": edited_priority
                            }
                        )

                        if result is not None:

                            st.success(
                                "Task updated successfully!"
                            )

                            st.rerun()

            # COMPLETE / REOPEN AND DELETE

            b1, b2 = st.columns(2)

            with b1:

                if task_status == "Pending":

                    if st.button(
                        "✅ Mark Completed",
                        key=f"complete_{task_id}",
                        use_container_width=True
                    ):

                        result = api_request(
                            "PUT",
                            f"/tasks/{task_id}",
                            {"status": "Completed"}
                        )

                        if result is not None:

                            st.success("Task completed!")
                            st.rerun()

                else:

                    if st.button(
                        "↩ Reopen Task",
                        key=f"reopen_{task_id}",
                        use_container_width=True
                    ):

                        result = api_request(
                            "PUT",
                            f"/tasks/{task_id}",
                            {"status": "Pending"}
                        )

                        if result is not None:

                            st.success("Task reopened!")
                            st.rerun()

            with b2:

                if st.button(
                    "🗑 Delete Task",
                    key=f"delete_{task_id}",
                    use_container_width=True
                ):

                    result = api_request(
                        "DELETE",
                        f"/tasks/{task_id}"
                    )

                    if result is not None:

                        st.success("Task deleted!")
                        st.rerun()

    st.divider()

    # --------------------------------------------------
    # EXPORT TASKS TO CSV
    # --------------------------------------------------

    st.subheader("📥 Export Your Tasks")

    if tasks:

        csv_buffer = io.StringIO()

        fieldnames = [
            "id",
            "title",
            "description",
            "due_date",
            "priority",
            "status"
        ]

        writer = csv.DictWriter(
            csv_buffer,
            fieldnames=fieldnames
        )

        writer.writeheader()

        for task in tasks:

            writer.writerow({
                field: task.get(field, "")
                for field in fieldnames
            })

        st.download_button(
            label="⬇️ Download Tasks as CSV",
            data=csv_buffer.getvalue().encode("utf-8-sig"),
            file_name="my_tasks.csv",
            mime="text/csv",
            use_container_width=True
        )

    else:

        st.info("No tasks available to export.")

    st.divider()

    # --------------------------------------------------
    # AI DAILY SUMMARY
    # --------------------------------------------------

    st.subheader("🤖 AI Daily Summary")

    if summary_data is not None:

        if isinstance(summary_data, dict):

            summary_text = (
                summary_data.get("summary")
                or summary_data.get("message")
                or str(summary_data)
            )

        else:

            summary_text = str(summary_data)

        st.info(summary_text)

    st.divider()

    # --------------------------------------------------
    # TASK REMINDERS
    # --------------------------------------------------

    st.subheader("🔔 Task Reminders")

    if reminders:

        for reminder in reminders:

            reminder_type = reminder.get("type", "")

            reminder_title = reminder.get(
                "title",
                "Untitled Task"
            )

            reminder_message = reminder.get(
                "message",
                ""
            )

            reminder_date = reminder.get(
                "due_date",
                "Not set"
            )

            if reminder_type == "Overdue":

                st.error(
                    f"⚠️ **{reminder_title}**\n\n"
                    f"{reminder_message}"
                )

            elif reminder_type == "Due Today":

                st.warning(
                    f"📅 **{reminder_title}**\n\n"
                    f"{reminder_message}"
                )

            else:

                st.info(
                    f"🔔 **{reminder_title}**\n\n"
                    f"{reminder_message}"
                )

            st.caption(
                f"Due Date: {reminder_date}"
            )

    else:

        st.success("🎉 No upcoming reminders!")

    st.divider()

    # --------------------------------------------------
    # PRODUCTIVITY CHARTS
    # --------------------------------------------------

    st.subheader("📈 Productivity Analysis")

    if total > 0:

        chart_col1, chart_col2 = st.columns(2)

        with chart_col1:

            completion_chart = go.Figure(
                data=[
                    go.Pie(
                        labels=["Completed", "Pending"],
                        values=[completed_count, pending_count],
                        hole=0.4
                    )
                ]
            )

            completion_chart.update_layout(
                title="Completed vs Pending Tasks"
            )

            st.plotly_chart(
                completion_chart,
                use_container_width=True
            )

        with chart_col2:

            priority_labels = ["Low", "Medium", "High"]

            priority_counts = [
                sum(
                    1 for task in pending
                    if str(task.get("priority", "Medium")).lower() == priority.lower()
                )
                for priority in priority_labels
            ]

            priority_chart = go.Figure(
                data=[
                    go.Bar(
                        x=priority_labels,
                        y=priority_counts,
                        text=priority_counts,
                        textposition="auto"
                    )
                ]
            )

            priority_chart.update_layout(
                title="Pending Tasks by Priority",
                xaxis_title="Priority",
                yaxis_title="Number of Tasks",
                yaxis=dict(
                    dtick=1,
                    rangemode="tozero"
                )
            )

            st.plotly_chart(
                priority_chart,
                use_container_width=True
            )

        st.caption(
            "The priority chart shows only pending tasks, so you can see "
            "which work still needs attention."
        )

    else:

        st.info(
            "Add tasks to view your productivity charts and statistics."
        )

    st.divider()

    # --------------------------------------------------
    # CALENDAR
    # --------------------------------------------------

    st.subheader("📅 Task Calendar")

    today = date.today()

    cal1, cal2 = st.columns(2)

    with cal1:

        selected_month = st.selectbox(
            "Select Month",
            list(range(1, 13)),
            index=today.month - 1,
            format_func=lambda month: calendar.month_name[month]
        )

    with cal2:

        selected_year = st.number_input(
            "Select Year",
            min_value=2000,
            max_value=2100,
            value=today.year
        )

    month_calendar = calendar.monthcalendar(
        int(selected_year),
        selected_month
    )

    st.write(
        f"**{calendar.month_name[selected_month]} {selected_year}**"
    )

    weekday_columns = st.columns(7)

    weekdays = [
        "Mon",
        "Tue",
        "Wed",
        "Thu",
        "Fri",
        "Sat",
        "Sun"
    ]

    for i, weekday in enumerate(weekdays):

        weekday_columns[i].markdown(
            f"**{weekday}**"
        )

    for week in month_calendar:

        day_columns = st.columns(7)

        for i, day in enumerate(week):

            if day == 0:

                day_columns[i].write(" ")
                continue

            day_columns[i].write(f"**{day}**")

            matching_tasks = []

            for task in tasks:

                task_date = task.get("due_date")

                if not task_date:
                    continue

                try:

                    parsed_date = date.fromisoformat(
                        str(task_date)[:10]
                    )

                    if (
                        parsed_date.year == int(selected_year)
                        and parsed_date.month == selected_month
                        and parsed_date.day == day
                    ):

                        matching_tasks.append(task)

                except (ValueError, TypeError):

                    continue

            if matching_tasks:

                day_columns[i].caption(
                    f"📌 {len(matching_tasks)} task(s)"
                )

    st.divider()

    # --------------------------------------------------
    # WEEKLY REPORT
    # --------------------------------------------------

    st.subheader("📊 Weekly Productivity Report")

    weekly_data = api_request(
        "GET",
        "/weekly-report"
    )

    if weekly_data is not None:

        st.json(weekly_data)

    st.divider()

    st.caption(
        "AI Personal Assistant | Manage your time "
        "and improve productivity."
    )


# --------------------------------------------------
# APPLICATION ENTRY POINT
# --------------------------------------------------

if not st.session_state.access_token:

    login_page()

else:

    dashboard()
