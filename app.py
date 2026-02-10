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
# GOOGLE SHEET CONFIG (NO CHANGES TO SHEET)
# =================================================
SHEET_ID = "1VddJrTUwEYPoLufNzunt1TyaD6PsFnv_bfy37IR7KX0"

TASK_SHEET_NAME = "Sheet1"
COMPLETION_SHEET_NAME = "Form_responses – Completion"

TASKS_URL = (
    f"https://docs.google.com/spreadsheets/d/{SHEET_ID}/gviz/tq"
    f"?tqx=out:csv&sheet={quote(TASK_SHEET_NAME)}"
)

COMPLETION_URL = (
    f"https://docs.google.com/spreadsheets/d/{SHEET_ID}/gviz/tq"
    f"?tqx=out:csv&sheet={quote(COMPLETION_SHEET_NAME)}"
)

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
# BASIC COLUMN CHECK (READ-ONLY, NO CHANGES)
# =================================================
required_task_cols = ["Task ID", "Name"]
required_completion_cols = ["Task ID", "Status"]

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

dashboard_df["Tasks Completed"] = (
    dashboard_df["Tasks Completed"]
    .fillna(0)
    .astype(int)
)

# ================== NEW CODE ADDED ==================
# PENDING TASKS = ASSIGNED - COMPLETED
dashboard_df["Tasks Pending"] = (
    dashboard_df["Tasks Assigned"] - dashboard_df["Tasks Completed"]
)

# Reorder columns: Assigned | Pending | Completed
dashboard_df = dashboard_df[
    ["Name", "Tasks Assigned", "Tasks Pending", "Tasks Completed"]
]
# ====================================================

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
# HIGHLIGHTS
# =================================================
st.markdown("### ⭐ Highlights")

top_assigned = dashboard_df.iloc[0]
top_completed = dashboard_df.sort_values(
    "Tasks Completed",
    ascending=False
).iloc[0]

st.success(
    f"👤 Most Tasks Assigned: **{top_assigned['Name']}** "
    f"({top_assigned['Tasks Assigned']} tasks)"
)

st.success(
    f"✅ Most Tasks Completed: **{top_completed['Name']}** "
    f"({top_completed['Tasks Completed']} tasks)"
)

# =================================================
# OPTIONAL RAW DATA VIEW (READ-ONLY)
# =================================================
with st.expander("🔍 View Raw Task Data"):
    st.data_editor(tasks_df, use_container_width=True)

with st.expander("🔍 View Raw Completion Data"):
    st.data_editor(completion_df, use_container_width=True)
