from __future__ import annotations

import sqlite3
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DB_PATH = PROJECT_ROOT / "data" / "autonomous_resolution.db"


st.set_page_config(
    page_title="Autonomous Resolution Dashboard",
    page_icon="",
    layout="wide",
)


@st.cache_data(ttl=10)
def load_table(table_name: str) -> pd.DataFrame:
    with sqlite3.connect(DB_PATH) as connection:
        return pd.read_sql_query(f"SELECT * FROM {table_name}", connection)


@st.cache_data(ttl=10)
def load_kpis() -> dict:
    with sqlite3.connect(DB_PATH) as connection:
        return pd.read_sql_query("SELECT * FROM kpi_summary", connection).iloc[0].to_dict()


def format_number(value, suffix: str = "") -> str:
    if pd.isna(value):
        return "0" + suffix
    if isinstance(value, float):
        return f"{value:,.2f}{suffix}"
    return f"{value:,}{suffix}"


tickets = load_table("tickets")
actions = load_table("actions")
kpis = load_kpis()

tickets["created_time"] = pd.to_datetime(tickets["created_time"])
tickets["resolved_time"] = pd.to_datetime(tickets["resolved_time"], errors="coerce")
tickets["month"] = tickets["created_time"].dt.strftime("%b %Y")

st.title("Autonomous Resolution & Executive Dashboard")
st.caption("IT service automation KPIs from the SQLite ticket database")

filter_col_1, filter_col_2, filter_col_3, filter_col_4 = st.columns(4)
with filter_col_1:
    issue_filter = st.multiselect("Issue type", sorted(tickets["issue_type"].unique()))
with filter_col_2:
    priority_filter = st.multiselect("Priority", sorted(tickets["priority"].unique()))
with filter_col_3:
    department_filter = st.multiselect("Department", sorted(tickets["department"].unique()))
with filter_col_4:
    status_filter = st.multiselect("Status", sorted(tickets["status"].unique()))

filtered = tickets.copy()
if issue_filter:
    filtered = filtered[filtered["issue_type"].isin(issue_filter)]
if priority_filter:
    filtered = filtered[filtered["priority"].isin(priority_filter)]
if department_filter:
    filtered = filtered[filtered["department"].isin(department_filter)]
if status_filter:
    filtered = filtered[filtered["status"].isin(status_filter)]

metric_col_1, metric_col_2, metric_col_3, metric_col_4, metric_col_5, metric_col_6 = st.columns(6)
metric_col_1.metric("Total Tickets", format_number(kpis["total_tickets"]))
metric_col_2.metric("AI Resolved", format_number(kpis["ai_resolved_tickets"]))
metric_col_3.metric("MTTR Reduction", format_number(kpis["mttr_reduction_percent"], "%"))
metric_col_4.metric("Time Saved", format_number(kpis["total_time_saved_hours"], " hrs"))
metric_col_5.metric("Cost Saved", "Rs. " + format_number(kpis["total_cost_saved"]))
metric_col_6.metric("Satisfaction", format_number(kpis["avg_satisfaction_score"], " / 5"))

st.divider()

chart_col_1, chart_col_2 = st.columns(2)
with chart_col_1:
    status_counts = filtered.groupby("status", as_index=False).size()
    fig = px.bar(status_counts, x="status", y="size", color="status", title="Tickets by Status")
    fig.update_layout(showlegend=False, xaxis_title="", yaxis_title="Tickets")
    st.plotly_chart(fig, use_container_width=True)

with chart_col_2:
    issue_counts = filtered.groupby("issue_type", as_index=False).size().sort_values("size", ascending=False)
    fig = px.bar(issue_counts, x="size", y="issue_type", orientation="h", color="issue_type", title="Issue Category Volume")
    fig.update_layout(showlegend=False, xaxis_title="Tickets", yaxis_title="")
    st.plotly_chart(fig, use_container_width=True)

chart_col_3, chart_col_4 = st.columns(2)
with chart_col_3:
    priority_counts = filtered.groupby("priority", as_index=False).size()
    fig = px.pie(priority_counts, values="size", names="priority", title="Priority Mix", hole=0.45)
    st.plotly_chart(fig, use_container_width=True)

with chart_col_4:
    savings = filtered.groupby("issue_type", as_index=False)["cost_saved"].sum().sort_values("cost_saved", ascending=False)
    fig = px.bar(savings, x="issue_type", y="cost_saved", title="Cost Saved by Issue Type")
    fig.update_layout(xaxis_title="", yaxis_title="Cost Saved (Rs.)")
    st.plotly_chart(fig, use_container_width=True)

trend = filtered.groupby("month", as_index=False).size()
fig = px.line(trend, x="month", y="size", markers=True, title="Monthly Ticket Trend")
fig.update_layout(xaxis_title="", yaxis_title="Tickets")
st.plotly_chart(fig, use_container_width=True)

st.subheader("Ticket Detail")
st.dataframe(
    filtered[
        [
            "ticket_id",
            "user_name",
            "department",
            "issue_type",
            "priority",
            "approved_status",
            "status",
            "resolution_type",
            "time_saved_hours",
            "cost_saved",
        ]
    ].sort_values("ticket_id"),
    use_container_width=True,
    hide_index=True,
)

st.subheader("Latest Automation Action Logs")
st.dataframe(
    actions[["action_id", "ticket_id", "action_name", "action_status", "action_time", "message"]].head(25),
    use_container_width=True,
    hide_index=True,
)
