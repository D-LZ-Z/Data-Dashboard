import pandas as pd
import numpy as np
import plotly.express as px
import streamlit as st
from datetime import datetime

st.set_page_config(page_title="Employee Weekly Pass Rate", page_icon="📈", layout="wide")

# ---------- DATA LOADING ----------
@st.cache_data
def load_data(uploaded):
    if uploaded is None:
        return pd.DataFrame()
    df = pd.read_csv(uploaded)
    # expected columns: week_start, week_number, employee, department, role, pass_rate
    # attempt to coerce types
    if "week_start" in df.columns:
        df["week_start"] = pd.to_datetime(df["week_start"], errors="coerce")
    if "pass_rate" in df.columns:
        df["pass_rate"] = pd.to_numeric(df["pass_rate"], errors="coerce")
    return df

st.title("📈 Employee Weekly Pass Rate Dashboard")
st.caption("Upload your weekly report (CSV) and explore KPIs, trends, and distributions.")

# File upload
uploaded = st.sidebar.file_uploader("Upload CSV file", type=["csv"], help="Columns: week_start, week_number, employee, department, role, pass_rate")
df = load_data(uploaded)

# Use demo data if none uploaded
if df.empty:
    st.info("No file uploaded. Showing demo data.")
    df = pd.read_csv("sample_employee_pass_rate.csv")
    df["week_start"] = pd.to_datetime(df["week_start"], errors="coerce")

# ---------- FILTERS ----------
with st.sidebar:
    st.header("Filters")
    # Date range filter
    min_date = df["week_start"].min()
    max_date = df["week_start"].max()
    start_date, end_date = st.date_input(
        "Week start range",
        value=(min_date.date(), max_date.date()),
        min_value=min_date.date(),
        max_value=max_date.date()
    )
    # Department / Employee / Role
    depts = ["All"] + sorted([d for d in df["department"].dropna().unique()])
    roles = ["All"] + sorted([r for r in df["role"].dropna().unique()])
    emps  = ["All"] + sorted([e for e in df["employee"].dropna().unique()])
    dept_sel = st.selectbox("Department", depts, index=0)
    role_sel = st.selectbox("Role", roles, index=0)
    emp_sel  = st.selectbox("Employee", emps, index=0)
    threshold = st.slider("Pass threshold (%)", min_value=0, max_value=100, value=60, step=5)

# Apply filters
mask = (df["week_start"].dt.date >= start_date) & (df["week_start"].dt.date <= end_date)
if dept_sel != "All":
    mask &= df["department"] == dept_sel
if role_sel != "All":
    mask &= df["role"] == role_sel
if emp_sel != "All":
    mask &= df["employee"] == emp_sel

fdf = df.loc[mask].copy()

# ---------- KPI CARDS ----------
if fdf.empty:
    st.warning("No data after filtering. Adjust filters to see results.")
    st.stop()

avg_rate = fdf["pass_rate"].mean()
max_row = fdf.loc[fdf["pass_rate"].idxmax()]
min_row = fdf.loc[fdf["pass_rate"].idxmin()]
qualified_count = (fdf["pass_rate"] >= threshold/100).sum()
total_count = len(fdf)
qualified_ratio = qualified_count / total_count if total_count else 0

col1, col2, col3, col4 = st.columns(4)
col1.metric("Average Pass Rate", f"{avg_rate*100:.1f}%")
col2.metric("Top Performer", f"{max_row['employee']} · {max_row['pass_rate']*100:.1f}%")
col3.metric("Lowest Performer", f"{min_row['employee']} · {min_row['pass_rate']*100:.1f}%")
col4.metric(f"≥ {threshold}% Qualified", f"{qualified_ratio*100:.1f}% ({qualified_count}/{total_count})")

st.markdown("---")

# ---------- TRENDS ----------
st.subheader("Trend · Average Pass Rate by Week")
trend_df = (fdf.groupby(["week_start"], as_index=False)["pass_rate"].mean()
              .sort_values("week_start"))
fig_trend = px.line(trend_df, x="week_start", y="pass_rate",
                    markers=True,
                    labels={"week_start":"Week Start", "pass_rate":"Average Pass Rate"},
                    title="Average Pass Rate Over Time")
fig_trend.update_layout(yaxis_tickformat=".0%")
st.plotly_chart(fig_trend, use_container_width=True)

# ---------- DISTRIBUTION ----------
st.subheader("Distribution · Employee Weekly Pass Rate")
latest_week = fdf["week_start"].max()
latest_df = fdf[fdf["week_start"] == latest_week]
st.caption(f"Latest week in view: {latest_week.date()}")
bar_df = latest_df.sort_values("pass_rate", ascending=False)
fig_bar = px.bar(bar_df, x="employee", y="pass_rate",
                 hover_data=["department","role"],
                 labels={"pass_rate":"Pass Rate", "employee":"Employee"},
                 title="Pass Rate by Employee (Latest Week)")
fig_bar.update_layout(yaxis_tickformat=".0%")
st.plotly_chart(fig_bar, use_container_width=True)

# ---------- BREAKDOWN ----------
st.subheader("Breakdown · Average by Department")
dept_df = fdf.groupby("department", as_index=False)["pass_rate"].mean().sort_values("pass_rate", ascending=False)
fig_dept = px.bar(dept_df, x="department", y="pass_rate",
                  labels={"pass_rate":"Average Pass Rate", "department":"Department"},
                  title="Average Pass Rate by Department")
fig_dept.update_layout(yaxis_tickformat=".0%")
st.plotly_chart(fig_dept, use_container_width=True)

# ---------- CORRELATION (Optional quick view) ----------
with st.expander("Correlation heatmap (numeric columns)"):
    num_cols = fdf.select_dtypes(include=[np.number])
    if not num_cols.empty:
        corr = num_cols.corr(numeric_only=True)
        fig_corr = px.imshow(corr, text_auto=True, aspect="auto", title="Correlation Matrix")
        st.plotly_chart(fig_corr, use_container_width=True)
    else:
        st.info("No numeric columns detected for correlation.")

st.markdown("---")
st.caption("Data source: Weekly Reports · Last updated: {}".format(datetime.now().strftime("%Y-%m-%d %H:%M")))