from pathlib import Path

import pandas as pd
import streamlit as st

from src.matching import run_matching
from src.metrics import (
    calculate_business_case,
    calculate_dashboard_metrics,
    consultant_utilization,
)


ROOT = Path(__file__).parent

st.set_page_config(
    page_title="Northstar Staffing Control Tower",
    page_icon="◼",
    layout="wide",
)

st.markdown(
    """
    <style>
    .stApp { background-color: #F4F7F9; color: #132A3A; }
    [data-testid="stMetric"] {
        background: white; border: 1px solid #DCE5EA; border-radius: 10px;
        padding: 16px;
    }
    [data-testid="stMetric"] label,
    [data-testid="stMetric"] [data-testid="stMetricLabel"],
    [data-testid="stMetric"] [data-testid="stMetricValue"] {
        color: #132A3A !important;
        opacity: 1 !important;
    }
    [data-testid="stAlert"] p {
        color: #4A3D00 !important;
        opacity: 1 !important;
    }
    [data-testid="stCaptionContainer"],
    [data-testid="stCaptionContainer"] p {
        color: #526675 !important;
        opacity: 1 !important;
    }
    section[data-testid="stMain"] p,
    section[data-testid="stMain"] label {
        opacity: 1;
    }
    .hero {
        background: linear-gradient(120deg, #123047, #176B73);
        color: white; padding: 28px 32px; border-radius: 14px; margin-bottom: 18px;
    }
    .hero h1 { margin: 0 0 6px 0; font-size: 34px; }
    .hero p { margin: 0; color: #D9EEF0; }
    .callout {
        background: #E8F5F2; border-left: 5px solid #1BA39C;
        color: #132A3A; padding: 14px 18px; border-radius: 6px;
        margin: 8px 0 16px;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_data
def load_data() -> tuple[pd.DataFrame, pd.DataFrame]:
    return (
        pd.read_csv(ROOT / "data" / "client_requests.csv"),
        pd.read_csv(ROOT / "data" / "consultants.csv"),
    )


requests, consultants = load_data()
matches = run_matching(requests, consultants)
view = requests.merge(matches, on="request_id", how="left")
metrics = calculate_dashboard_metrics(requests, consultants, matches)
business_case = calculate_business_case()

st.markdown(
    """
    <div class="hero">
      <h1>Northstar Staffing Control Tower</h1>
      <p>Decision support for client intake, staffing, and human approval</p>
    </div>
    """,
    unsafe_allow_html=True,
)

with st.sidebar:
    st.header("Portfolio case")
    st.caption("Fictional boutique consulting firm")
    page = st.radio(
        "View",
        ["Executive overview", "Request queue", "Staffing capacity", "Business case"],
    )
    st.divider()
    practices = sorted(view["practice_area"].dropna().unique())
    selected_practices = st.multiselect("Practice area", practices, default=practices)
    selected_urgency = st.multiselect(
        "Urgency",
        ["Standard", "Priority", "Urgent"],
        default=["Standard", "Priority", "Urgent"],
    )
    selected_status = st.multiselect(
        "Staffing status",
        sorted(view["review_status"].dropna().unique()),
        default=sorted(view["review_status"].dropna().unique()),
    )

filtered = view[
    view["practice_area"].isin(selected_practices)
    & view["urgency"].isin(selected_urgency)
    & view["review_status"].isin(selected_status)
]

if page == "Executive overview":
    cols = st.columns(5)
    cols[0].metric("Open requests", metrics["requests"])
    cols[1].metric("Match rate", f"{metrics['match_rate']:.0%}")
    cols[2].metric("Straight-through", f"{metrics['straight_through_rate']:.0%}")
    cols[3].metric("Team utilization", f"{metrics['utilization']:.0%}")
    cols[4].metric("Review queue", metrics["review_queue"])

    st.markdown(
        '<div class="callout"><b>Management recommendation:</b> automate data '
        "validation and candidate ranking, while retaining staffing-lead approval "
        "for every assignment and explicit escalation for high-risk cases.</div>",
        unsafe_allow_html=True,
    )
    left, right = st.columns([1.25, 1])
    with left:
        st.subheader("Requests by decision status")
        status_counts = (
            filtered.groupby("review_status").size().rename("requests").sort_values()
        )
        st.bar_chart(status_counts, color="#1BA39C")
    with right:
        st.subheader("Priority review queue")
        queue = filtered[filtered["review_status"] != "Ready for approval"][
            [
                "request_id",
                "client_name",
                "urgency",
                "recommended_consultant",
                "review_status",
            ]
        ]
        st.dataframe(queue, hide_index=True, use_container_width=True)

elif page == "Request queue":
    st.subheader("Client request decision queue")
    st.caption(
        "Recommendations are explainable and deterministic. No assignment is finalized automatically."
    )
    display = filtered[
        [
            "request_id",
            "client_name",
            "practice_area",
            "urgency",
            "budget",
            "consultant_name",
            "fit_score",
            "review_status",
        ]
    ].rename(
        columns={
            "consultant_name": "recommended_consultant",
            "fit_score": "fit_score_%",
        }
    )
    st.dataframe(
        display,
        hide_index=True,
        use_container_width=True,
        column_config={
            "budget": st.column_config.NumberColumn(format="$%d"),
            "fit_score_%": st.column_config.ProgressColumn(min_value=0, max_value=100),
        },
    )

    request_ids = filtered["request_id"].tolist()
    if request_ids:
        selected_id = st.selectbox("Inspect recommendation", request_ids)
        record = filtered[filtered["request_id"] == selected_id].iloc[0]
        left, right = st.columns([1.4, 1])
        with left:
            st.markdown(f"**{record['client_name']} · {record['service']}**")
            st.write(record["explanation"])
            st.info(record["decision_reason"])
        with right:
            st.metric("Fit score", f"{record['fit_score']:.0f}/100")
            st.metric(
                "Recommendation",
                record["consultant_name"] or "No match",
            )
            approved = st.checkbox(
                "Staffing lead confirms review",
                key=f"approval-{selected_id}",
                disabled=record["review_status"] in {"Needs input", "Escalate"},
            )
            st.button(
                "Approve recommendation",
                type="primary",
                disabled=not approved,
                key=f"button-{selected_id}",
            )

elif page == "Staffing capacity":
    st.subheader("Consultant workload and capacity")
    utilization = consultant_utilization(consultants)
    max_utilization = st.slider("Maximum utilization", 0, 100, 100)
    utilization = utilization[utilization["utilization"] <= max_utilization / 100]
    st.bar_chart(
        utilization.set_index("name")["utilization"],
        color="#176B73",
        horizontal=True,
    )
    st.dataframe(
        utilization[
            ["consultant_id", "name", "level", "available_hours", "utilization", "skills"]
        ],
        hide_index=True,
        use_container_width=True,
        column_config={
            "utilization": st.column_config.ProgressColumn(
                format="%.0f%%", min_value=0, max_value=1
            )
        },
    )

else:
    st.subheader("Illustrative annual business case")
    st.warning("All values are assumptions for a fictional firm, not observed results.")
    cols = st.columns(4)
    cols[0].metric("Annual requests", f"{business_case['annual_requests']:,.0f}")
    cols[1].metric("Hours returned", f"{business_case['annual_hours_saved']:,.0f}")
    cols[2].metric("Estimated savings", f"${business_case['annual_savings']:,.0f}")
    cols[3].metric(
        "Response-time reduction",
        f"{business_case['response_time_reduction']:.0%}",
    )
    st.subheader("Transparent assumptions")
    assumptions = pd.DataFrame(
        [
            ("Requests per month", business_case["requests_per_month"], "requests"),
            (
                "Manual handling time",
                business_case["manual_minutes_per_request"],
                "minutes/request",
            ),
            (
                "Automated handling time",
                business_case["automated_minutes_per_request"],
                "minutes/request",
            ),
            ("Loaded labor cost", business_case["loaded_hourly_cost"], "$/hour"),
            (
                "Current response time",
                business_case["manual_response_hours"],
                "hours",
            ),
            (
                "Target response time",
                business_case["automated_response_hours"],
                "hours",
            ),
        ],
        columns=["Assumption", "Value", "Unit"],
    )
    st.dataframe(assumptions, hide_index=True, use_container_width=True)
    st.caption(
        "Formula: annual requests × minutes saved per request ÷ 60 × loaded hourly cost."
    )
