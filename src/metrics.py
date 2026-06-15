from __future__ import annotations

import pandas as pd


DEFAULT_ASSUMPTIONS = {
    "requests_per_month": 80,
    "manual_minutes_per_request": 75,
    "automated_minutes_per_request": 15,
    "loaded_hourly_cost": 65,
    "manual_response_hours": 24,
    "automated_response_hours": 2,
}


def calculate_business_case(assumptions: dict | None = None) -> dict[str, float]:
    values = {**DEFAULT_ASSUMPTIONS, **(assumptions or {})}
    annual_requests = values["requests_per_month"] * 12
    hours_saved = (
        annual_requests
        * (values["manual_minutes_per_request"] - values["automated_minutes_per_request"])
        / 60
    )
    return {
        **values,
        "annual_requests": annual_requests,
        "annual_hours_saved": hours_saved,
        "annual_savings": hours_saved * values["loaded_hourly_cost"],
        "response_time_reduction": 1
        - values["automated_response_hours"] / values["manual_response_hours"],
    }


def calculate_dashboard_metrics(
    requests: pd.DataFrame,
    consultants: pd.DataFrame,
    matches: pd.DataFrame,
) -> dict[str, float]:
    total_capacity = consultants["weekly_capacity_hours"].sum()
    allocated = consultants["current_allocation_hours"].sum()
    ready = matches["review_status"].eq("Ready for approval").sum()
    matched = matches["recommended_consultant"].ne("").sum()
    return {
        "requests": len(requests),
        "match_rate": matched / len(requests) if len(requests) else 0,
        "straight_through_rate": ready / len(requests) if len(requests) else 0,
        "utilization": allocated / total_capacity if total_capacity else 0,
        "review_queue": matches["review_status"].ne("Ready for approval").sum(),
    }


def consultant_utilization(consultants: pd.DataFrame) -> pd.DataFrame:
    output = consultants.copy()
    output["utilization"] = (
        output["current_allocation_hours"] / output["weekly_capacity_hours"]
    ).clip(upper=1)
    output["available_hours"] = (
        output["weekly_capacity_hours"] - output["current_allocation_hours"]
    ).clip(lower=0)
    return output

