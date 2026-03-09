import streamlit as st
import pandas as pd
from urllib.parse import quote

# =================================================
# PAGE CONFIG
# =================================================
st.set_page_config(
    page_title="Task Management Dashboard",
    layout="wide"
)

st.title("📊 Task Assignment & Completion Dashboard")

# =================================================
# GOOGLE SHEET CONFIG
# =================================================
SHEET_ID = "1VddJrTUwEYPoLufNzunt1TyaD6PsFnv_bfy37IR7KX0"

TASK_SHEET_NAME = "Sheet1"
COMPLETION_SHEET_NAME = "Form_responses – Completion"

TASKS_URL = f"https://docs.google.com/spreadsheets/d/{SHEET_ID}/gviz/tq?tqx=out:csv&sheet={quote(TASK_SHEET_NAME)}"
COMPLETION_URL = f"https://docs.google.com/spreadsheets/d/{SHEET_ID}/gviz/tq?tqx=out:csv&sheet={quote(COMPLETION_SHEET_NAME)}"

# =================================================
# LOAD DATA
# =================================================
@st.cache_data(ttl=300)
def load_data():
    tasks_df = pd.read_csv(TASKS_URL)
    completion_df = pd.read_csv(COMPLETION_URL)
    return tasks_df, completion_df

tasks_df, completion_df = load_data()

# =================================================
# BASIC COLUMN CHECK
# =================================================
required_task_cols = ["Task ID", "Name", "Due Date"]
required_completion_cols = ["Task ID", "Status", "Timestamp"]

for col in required_task_cols:
    if col not in tasks_df.columns:
        st.error(f"❌ Missing column in Sheet1: {col}")
        st.stop()

for col in required_completion_cols:
    if col not in completion_df.columns:
        st.error(f"❌ Missing column in Completion sheet: {col}")
        st.stop()

# =================================================
# TASKS ASSIGNED
# =================================================
assigned_df = (
    tasks_df
    .groupby("Name")
    .size()
    .reset_index(name="Tasks Assigned")
)

# =================================================
# TASKS COMPLETED
# =================================================
completed_only = completion_df[completion_df["Status"] == "Completed"]

completed_merge = completed_only.merge(
    tasks_df,
    on="Task ID",
    how="left"
)

completed_df = (
    completed_merge
    .groupby("Name")
    .size()
    .reset_index(name="Tasks Completed")
)

# =================================================
# FINAL DASHBOARD DATA
# =================================================
dashboard_df = assigned_df.merge(
    completed_df,
    on="Name",
    how="left"
)

dashboard_df["Tasks Completed"] = dashboard_df["Tasks Completed"].fillna(0).astype(int)

dashboard_df["Tasks Pending"] = (
    dashboard_df["Tasks Assigned"] -
    dashboard_df["Tasks Completed"]
)

# =================================================
# DELAY CALCULATION
# =================================================
score_df = tasks_df.merge(
    completion_df,
    on="Task ID",
    how="left"
)

score_df["Due Date"] = pd.to_datetime(score_df["Due Date"], errors="coerce")
score_df["Timestamp"] = pd.to_datetime(score_df["Timestamp"], errors="coerce")

score_df["Delay"] = (
    score_df["Timestamp"] -
    score_df["Due Date"]
).dt.days

completed_tasks = score_df[score_df["Status"] == "Completed"]

delay_sum = (
    completed_tasks.groupby("Name")["Delay"]
    .sum()
    .reset_index(name="Total Delay")
)

completed_count = (
    completed_tasks.groupby("Name")
    .size()
    .reset_index(name="Completed Count")
)

score_summary = delay_sum.merge(
    completed_count,
    on="Name"
)

score_summary["Score"] = (
    score_summary["Total Delay"] /
    score_summary["Completed Count"]
).round(2)

score_summary = score_summary[["Name", "Score"]]

dashboard_df = dashboard_df.merge(
    score_summary,
    on="Name",
    how="left"
)

dashboard_df["Score"] = dashboard_df["Score"].fillna(0)

dashboard_df = dashboard_df[
    ["Name", "Tasks Assigned", "Tasks Pending", "Tasks Completed", "Score"]
]

dashboard_df = dashboard_df.sort_values(
    by=["Tasks Assigned", "Tasks Completed"],
    ascending=False
)

# =================================================
# DISPLAY DASHBOARD
# =================================================
st.subheader("🏆 Team Ranking (Top → Bottom)")

st.data_editor(
    dashboard_df,
    use_container_width=True,
    hide_index=True
)

# =================================================
# FMS SCORECARD
# =================================================
st.subheader("📋 Delegation Scorecard")

employee = st.selectbox(
    "Select Employee",
    dashboard_df["Name"]
)

emp_tasks = score_df[score_df["Name"] == employee]

assigned = emp_tasks.shape[0]

completed_tasks = emp_tasks[emp_tasks["Status"] == "Completed"]

completed = completed_tasks.shape[0]

# ==========================================
# ON TIME VS LATE
# ==========================================

on_time = completed_tasks[
    completed_tasks["Timestamp"] <= completed_tasks["Due Date"]
].shape[0]

late = completed - on_time

# ==========================================
# PERCENTAGES
# ==========================================

done_percent = round((completed / assigned) * 100, 2) if assigned else 0
ontime_percent = round((on_time / assigned) * 100, 2) if assigned else 0
late_percent = round((late / assigned) * 100, 2) if assigned else 0

# ==========================================
# FMS TABLE
# ==========================================

fms_table = pd.DataFrame({
    "KPI": [
        "% work done",
        "% work done on time",
        "% work done but not in time"
    ],
    "Task Assigned": [
        assigned,
        assigned,
        assigned
    ],
    "Task Completed": [
        completed,
        on_time,
        late
    ],
    "Actual %": [
        done_percent,
        ontime_percent,
        late_percent
    ]
})

st.data_editor(
    fms_table,
    use_container_width=True,
    hide_index=True
)