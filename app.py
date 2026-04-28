"""
Visual Analytics Dashboard for Diabetic Patients Monitoring
Master's Project Implementation — Streamlit + Plotly
"""

import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import plotly.express as px
from datetime import datetime, timedelta, date
import os
import sys

# ── Import local data generator ─────────────────────────────────────────────
sys.path.insert(0, os.path.dirname(__file__))
from generate_data import generate_diabetes_dataset, classify_glucose

# ── Page config ──────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Diabetic Patient Dashboard",
    page_icon="🩺",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ── Custom CSS ────────────────────────────────────────────────────────────────
st.markdown("""
<style>
    .main { background-color: #f8f9fb; }
    .block-container { padding-top: 1.5rem; padding-bottom: 1rem; }
    .metric-card {
        background: white;
        border-radius: 12px;
        padding: 18px 22px;
        box-shadow: 0 2px 8px rgba(0,0,0,0.07);
        text-align: center;
    }
    .metric-label { font-size: 0.82rem; color: #6b7280; font-weight: 600; letter-spacing: 0.04em; text-transform: uppercase; }
    .metric-value { font-size: 2.1rem; font-weight: 700; margin: 4px 0; }
    .metric-sub   { font-size: 0.78rem; color: #9ca3af; }
    .hypo  { color: #ef4444; }
    .normo { color: #22c55e; }
    .hyper { color: #f97316; }
    .zone-badge {
        display:inline-block; padding:3px 10px; border-radius:999px;
        font-size:0.75rem; font-weight:600;
    }
    .section-title {
        font-size:1.05rem; font-weight:700; color:#1e293b;
        margin-bottom:0.5rem; margin-top:0.2rem;
    }
    div[data-testid="stMetric"] { background:white; border-radius:12px; padding:14px; box-shadow:0 2px 8px rgba(0,0,0,0.07); }
</style>
""", unsafe_allow_html=True)

# ── ADA colour thresholds ─────────────────────────────────────────────────────
HYPO_COLOUR   = "#ef4444"   # red
NORMO_COLOUR  = "#22c55e"   # green
HYPER_COLOUR  = "#f97316"   # orange
HYPO_LINE     = 70
HYPER_LINE    = 180

# ── Load / cache data ─────────────────────────────────────────────────────────
@st.cache_data
def load_data(uploaded_file=None):
    if uploaded_file is not None:
        df = pd.read_csv(uploaded_file, keep_default_na=False)
        required_columns = ["datetime", "glucose_mgdl", "carbs_g", "insulin_units", "activity"]
        missing_columns = [col for col in required_columns if col not in df.columns]
        if missing_columns:
            raise ValueError(
                "Uploaded CSV is missing required columns: " + ", ".join(missing_columns)
            )
        df["datetime"] = pd.to_datetime(df["datetime"], errors="raise")
        df["activity"] = df["activity"].fillna("None").astype(str)
    else:
        df = generate_diabetes_dataset(n_days=90)

    df["date"] = df["datetime"].dt.date
    df["hour"] = df["datetime"].dt.hour
    df["day_of_week"] = df["datetime"].dt.day_name()
    df["time_of_day"] = df["hour"].apply(lambda h:
        "Morning" if 6<=h<12 else "Afternoon" if 12<=h<17
        else "Evening" if 17<=h<21 else "Night")
    df["glucose_zone"] = df["glucose_mgdl"].apply(classify_glucose)
    return df


def colour_for_zone(zone):
    return HYPO_COLOUR if zone == "Hypoglycaemia" else NORMO_COLOUR if zone == "Normoglycaemia" else HYPER_COLOUR


# ════════════════════════════════════════════════════════════════════════════
#  SIDEBAR
# ════════════════════════════════════════════════════════════════════════════
with st.sidebar:
    st.image("https://img.icons8.com/color/96/heart-with-pulse.png", width=60)
    st.markdown("## 🩺 Dashboard Controls")
    st.markdown("---")

    # Upload option
    uploaded = st.file_uploader("📂 Upload your CSV (optional)", type=["csv"],
                                 help="Must contain: datetime, glucose_mgdl, carbs_g, insulin_units, activity")

    try:
        df_full = load_data(uploaded)
    except Exception as upload_error:
        st.error(f"Upload error: {upload_error}")
        st.stop()

    min_date = df_full["date"].min()
    max_date = df_full["date"].max()

    st.markdown("### 📅 Date Range Filter")
    date_range = st.date_input(
        "Select period",
        value=(min_date, max_date),
        min_value=min_date,
        max_value=max_date
    )

    # Activity filter
    st.markdown("### 🏃 Activity Filter")
    all_activities = sorted(df_full["activity"].unique().tolist())
    selected_activities = st.multiselect("Activity types", all_activities, default=all_activities)

    # Group-by for bar chart
    st.markdown("### 📊 Bar Chart — Group By")
    group_by = st.selectbox("Compare glucose by", ["time_of_day", "day_of_week", "activity"])
    group_labels = {
        "time_of_day": "Time of Day",
        "day_of_week": "Day of Week",
        "activity":    "Activity"
    }

    st.markdown("---")
    st.markdown("**ADA Glucose Thresholds**")
    st.markdown(f"🔴 Hypo: < 70 mg/dL  \n🟢 Normal: 70–180 mg/dL  \n🟠 Hyper: > 180 mg/dL")
    st.markdown("---")
    st.caption("Visual Analytics Dashboard — Master's Project")


# ── Apply filters ─────────────────────────────────────────────────────────────
if len(date_range) == 2:
    start_d, end_d = date_range
else:
    start_d, end_d = min_date, max_date

df = df_full[
    (df_full["date"] >= start_d) &
    (df_full["date"] <= end_d) &
    (df_full["activity"].isin(selected_activities))
].copy()

if df.empty:
    st.warning("⚠️ No data for the selected filters. Please adjust your date range or activity selection.")
    st.stop()

# ════════════════════════════════════════════════════════════════════════════
#  HEADER
# ════════════════════════════════════════════════════════════════════════════
st.markdown("## 🩺 Visual Analytics Dashboard — Diabetic Patient Monitoring")
st.markdown(f"*Showing **{len(df):,}** readings from **{start_d}** to **{end_d}***")
st.markdown("---")

# ════════════════════════════════════════════════════════════════════════════
#  SUMMARY KPI CARDS
# ════════════════════════════════════════════════════════════════════════════
mean_g  = df["glucose_mgdl"].mean()
std_g   = df["glucose_mgdl"].std()
min_g   = df["glucose_mgdl"].min()
max_g   = df["glucose_mgdl"].max()
hypo_pct  = (df["glucose_zone"] == "Hypoglycaemia").mean() * 100
normo_pct = (df["glucose_zone"] == "Normoglycaemia").mean() * 100
hyper_pct = (df["glucose_zone"] == "Hyperglycaemia").mean() * 100

col1, col2, col3, col4, col5, col6 = st.columns(6)

with col1:
    st.metric("Mean Glucose", f"{mean_g:.1f} mg/dL")
with col2:
    st.metric("Std Deviation", f"± {std_g:.1f} mg/dL")
with col3:
    st.metric("Min Reading", f"{min_g:.1f} mg/dL")
with col4:
    st.metric("Max Reading", f"{max_g:.1f} mg/dL")
with col5:
    st.metric("🔴 Hypo %", f"{hypo_pct:.1f}%")
with col6:
    st.metric("🟠 Hyper %", f"{hyper_pct:.1f}%")

st.markdown("")

# ════════════════════════════════════════════════════════════════════════════
#  SECTION 1 — LINE CHART: Blood Glucose Over Time
# ════════════════════════════════════════════════════════════════════════════
st.markdown('<div class="section-title">📈 Blood Glucose Levels Over Time</div>', unsafe_allow_html=True)
st.caption("Colour-coded by ADA clinical thresholds · Hover for details on demand · Use box-select or scroll to zoom")

fig_line = go.Figure()

# Plot each zone as a separate scatter so legend shows zones
for zone, colour in [("Hypoglycaemia", HYPO_COLOUR), ("Normoglycaemia", NORMO_COLOUR), ("Hyperglycaemia", HYPER_COLOUR)]:
    mask = df["glucose_zone"] == zone
    if mask.any():
        subset = df[mask]
        fig_line.add_trace(go.Scatter(
            x=subset["datetime"],
            y=subset["glucose_mgdl"],
            mode="markers",
            name=zone,
            marker=dict(color=colour, size=5, opacity=0.8),
            hovertemplate=(
                "<b>%{x|%d %b %Y %H:%M}</b><br>"
                "Glucose: <b>%{y:.1f} mg/dL</b><br>"
                f"Zone: {zone}<br>"
                "<extra></extra>"
            )
        ))

# Connecting line (all data, grey)
fig_line.add_trace(go.Scatter(
    x=df["datetime"], y=df["glucose_mgdl"],
    mode="lines",
    line=dict(color="rgba(100,100,100,0.25)", width=1),
    showlegend=False,
    hoverinfo="skip"
))

# Add custom hover with activity/carbs/insulin for all points
fig_line.add_trace(go.Scatter(
    x=df["datetime"], y=df["glucose_mgdl"],
    mode="markers",
    marker=dict(
        color=df["glucose_zone"].map({
            "Hypoglycaemia": HYPO_COLOUR,
            "Normoglycaemia": NORMO_COLOUR,
            "Hyperglycaemia": HYPER_COLOUR
        }),
        size=6, opacity=0
    ),
    showlegend=False,
    customdata=np.stack([df["activity"], df["carbs_g"], df["insulin_units"]], axis=-1),
    hovertemplate=(
        "<b>%{x|%d %b %Y %H:%M}</b><br>"
        "Glucose: <b>%{y:.1f} mg/dL</b><br>"
        "Activity: %{customdata[0]}<br>"
        "Carbs: %{customdata[1]:.0f} g<br>"
        "Insulin: %{customdata[2]:.1f} units<br>"
        "<extra></extra>"
    )
))

# Threshold reference lines
fig_line.add_hline(y=HYPO_LINE, line_dash="dash", line_color=HYPO_COLOUR, line_width=1.5,
                   annotation_text="Hypo threshold (70)", annotation_position="top left",
                   annotation_font_color=HYPO_COLOUR)
fig_line.add_hline(y=HYPER_LINE, line_dash="dash", line_color=HYPER_COLOUR, line_width=1.5,
                   annotation_text="Hyper threshold (180)", annotation_position="top left",
                   annotation_font_color=HYPER_COLOUR)

fig_line.update_layout(
    height=400,
    xaxis_title="Date / Time",
    yaxis_title="Blood Glucose (mg/dL)",
    legend_title="Glucose Zone",
    hovermode="x unified",
    plot_bgcolor="white",
    paper_bgcolor="white",
    font=dict(family="Inter, sans-serif", size=13),
    margin=dict(l=60, r=20, t=30, b=60),
    xaxis=dict(showgrid=True, gridcolor="#f1f5f9"),
    yaxis=dict(showgrid=True, gridcolor="#f1f5f9", range=[40, 300]),
)

st.plotly_chart(fig_line, use_container_width=True)

# ════════════════════════════════════════════════════════════════════════════
#  SECTION 2 — BAR CHART + PIE CHART
# ════════════════════════════════════════════════════════════════════════════
col_bar, col_pie = st.columns([2, 1])

with col_bar:
    st.markdown(f'<div class="section-title">📊 Mean Glucose by {group_labels[group_by]}</div>', unsafe_allow_html=True)
    st.caption("Identifies systemic patterns influenced by lifestyle and timing")

    # Day ordering
    day_order = ["Monday","Tuesday","Wednesday","Thursday","Friday","Saturday","Sunday"]
    time_order = ["Morning","Afternoon","Evening","Night"]

    bar_df = df.groupby(group_by)["glucose_mgdl"].agg(["mean","std","count"]).reset_index()
    bar_df.columns = [group_by, "mean_glucose", "std", "count"]

    if group_by == "day_of_week":
        bar_df[group_by] = pd.Categorical(bar_df[group_by], categories=day_order, ordered=True)
        bar_df = bar_df.sort_values(group_by)
    elif group_by == "time_of_day":
        bar_df[group_by] = pd.Categorical(bar_df[group_by], categories=time_order, ordered=True)
        bar_df = bar_df.sort_values(group_by)

    bar_df["zone"] = bar_df["mean_glucose"].apply(classify_glucose)
    bar_df["colour"] = bar_df["zone"].map({
        "Hypoglycaemia": HYPO_COLOUR,
        "Normoglycaemia": NORMO_COLOUR,
        "Hyperglycaemia": HYPER_COLOUR
    })

    fig_bar = go.Figure()
    fig_bar.add_trace(go.Bar(
        x=bar_df[group_by].astype(str),
        y=bar_df["mean_glucose"],
        error_y=dict(type="data", array=bar_df["std"], visible=True, color="#9ca3af"),
        marker_color=bar_df["colour"],
        hovertemplate=(
            "<b>%{x}</b><br>"
            "Mean Glucose: <b>%{y:.1f} mg/dL</b><br>"
            "<extra></extra>"
        )
    ))
    fig_bar.add_hline(y=HYPO_LINE, line_dash="dot", line_color=HYPO_COLOUR, line_width=1.2)
    fig_bar.add_hline(y=HYPER_LINE, line_dash="dot", line_color=HYPER_COLOUR, line_width=1.2)

    fig_bar.update_layout(
        height=320,
        xaxis_title=group_labels[group_by],
        yaxis_title="Mean Glucose (mg/dL)",
        plot_bgcolor="white",
        paper_bgcolor="white",
        font=dict(family="Inter, sans-serif", size=12),
        margin=dict(l=60, r=20, t=20, b=60),
        xaxis=dict(showgrid=False),
        yaxis=dict(showgrid=True, gridcolor="#f1f5f9"),
    )
    st.plotly_chart(fig_bar, use_container_width=True)

with col_pie:
    st.markdown('<div class="section-title">🎯 Time in Range</div>', unsafe_allow_html=True)
    st.caption("Proportion of readings in each glucose zone")

    zone_counts = df["glucose_zone"].value_counts().reset_index()
    zone_counts.columns = ["Zone", "Count"]
    zone_colour_map = {
        "Hypoglycaemia":  HYPO_COLOUR,
        "Normoglycaemia": NORMO_COLOUR,
        "Hyperglycaemia": HYPER_COLOUR
    }

    fig_pie = go.Figure(go.Pie(
        labels=zone_counts["Zone"],
        values=zone_counts["Count"],
        marker_colors=[zone_colour_map.get(z, "#ccc") for z in zone_counts["Zone"]],
        hole=0.45,
        hovertemplate="<b>%{label}</b><br>%{value} readings (%{percent})<extra></extra>"
    ))
    fig_pie.update_layout(
        height=320,
        showlegend=True,
        legend=dict(orientation="h", y=-0.15),
        margin=dict(l=10, r=10, t=20, b=10),
        paper_bgcolor="white",
        font=dict(family="Inter, sans-serif", size=12),
        annotations=[dict(text=f"{normo_pct:.0f}%\nin range", x=0.5, y=0.5, font_size=14,
                          font_color="#22c55e", showarrow=False)]
    )
    st.plotly_chart(fig_pie, use_container_width=True)


# ════════════════════════════════════════════════════════════════════════════
#  SECTION 3 — DAILY GLUCOSE HEATMAP
# ════════════════════════════════════════════════════════════════════════════
st.markdown('<div class="section-title">🗓️ Daily Glucose Heatmap</div>', unsafe_allow_html=True)
st.caption("Mean glucose by hour of day across the selected period — reveals daily patterns")

heat_df = df.groupby(["date", "hour"])["glucose_mgdl"].mean().reset_index()
heat_pivot = heat_df.pivot(index="date", columns="hour", values="glucose_mgdl")

# Limit to last 30 days for readability
heat_pivot = heat_pivot.tail(30)

fig_heat = go.Figure(go.Heatmap(
    z=heat_pivot.values,
    x=[f"{h:02d}:00" for h in heat_pivot.columns],
    y=[str(d) for d in heat_pivot.index],
    colorscale=[
        [0.0,  "#3b82f6"],
        [0.25, "#22c55e"],
        [0.6,  "#facc15"],
        [1.0,  "#ef4444"]
    ],
    zmin=60, zmax=250,
    colorbar=dict(title="mg/dL", ticksuffix=" mg/dL"),
    hovertemplate="Date: <b>%{y}</b><br>Hour: <b>%{x}</b><br>Glucose: <b>%{z:.1f} mg/dL</b><extra></extra>"
))

fig_heat.update_layout(
    height=380,
    xaxis_title="Hour of Day",
    yaxis_title="Date",
    plot_bgcolor="white",
    paper_bgcolor="white",
    font=dict(family="Inter, sans-serif", size=11),
    margin=dict(l=90, r=20, t=20, b=60),
)

st.plotly_chart(fig_heat, use_container_width=True)


# ════════════════════════════════════════════════════════════════════════════
#  SECTION 4 — DETAILED DATA TABLE
# ════════════════════════════════════════════════════════════════════════════
with st.expander("📋 View Raw Data Table", expanded=False):
    st.caption(f"{len(df):,} records shown for selected filters")

    display_df = df[["datetime", "glucose_mgdl", "glucose_zone", "carbs_g", "insulin_units", "activity"]].copy()
    display_df.columns = ["Date/Time", "Glucose (mg/dL)", "Zone", "Carbs (g)", "Insulin (units)", "Activity"]

    def highlight_zone(val):
        if val == "Hypoglycaemia":
            return "background-color: #fee2e2; color: #991b1b"
        elif val == "Hyperglycaemia":
            return "background-color: #ffedd5; color: #9a3412"
        elif val == "Normoglycaemia":
            return "background-color: #dcfce7; color: #166534"
        return ""

    # ── FIX: .applymap() was renamed to .map() in Pandas 2.1+ ──
    styled = display_df.style.map(highlight_zone, subset=["Zone"])
    st.dataframe(styled, use_container_width=True, height=300)

    csv_data = display_df.to_csv(index=False).encode("utf-8")
    st.download_button("⬇️ Download filtered data as CSV", csv_data, "filtered_glucose_data.csv", "text/csv")


# ════════════════════════════════════════════════════════════════════════════
#  FOOTER
# ════════════════════════════════════════════════════════════════════════════
st.markdown("---")
st.caption(
    "📌 Clinical thresholds based on American Diabetes Association (2018) guidelines. "
    "Dashboard design informed by Shneiderman's (1996) Visual Information-Seeking Mantra. "
    "For research and educational purposes only."
)