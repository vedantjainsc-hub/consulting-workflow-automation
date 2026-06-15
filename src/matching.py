from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

import pandas as pd


REQUIRED_REQUEST_FIELDS = (
    "request_id",
    "industry",
    "service",
    "urgency",
    "budget",
    "required_skills",
    "estimated_hours",
)

PRACTICE_RULES = {
    "Strategy": ("strategy", "market", "growth", "pricing"),
    "Operations": ("operations", "process", "supply chain", "procurement"),
    "Technology": ("technology", "automation", "digital", "systems"),
    "Data & Analytics": ("analytics", "data", "dashboard", "forecast"),
}

LEVEL_RANK = {"Analyst": 1, "Consultant": 2, "Manager": 3, "Principal": 4}


@dataclass(frozen=True)
class MatchResult:
    request_id: str
    practice_area: str
    recommended_consultant: str
    consultant_name: str
    fit_score: float
    explanation: str
    review_status: str
    decision_reason: str


def parse_skills(value: object) -> set[str]:
    if pd.isna(value):
        return set()
    return {item.strip().lower() for item in str(value).split("|") if item.strip()}


def validate_request(request: pd.Series) -> list[str]:
    errors: list[str] = []
    for field in REQUIRED_REQUEST_FIELDS:
        value = request.get(field)
        if pd.isna(value) or str(value).strip() == "":
            errors.append(f"Missing {field.replace('_', ' ')}")

    budget = pd.to_numeric(request.get("budget"), errors="coerce")
    hours = pd.to_numeric(request.get("estimated_hours"), errors="coerce")
    if not pd.isna(budget) and budget <= 0:
        errors.append("Budget must be greater than zero")
    if not pd.isna(hours) and hours <= 0:
        errors.append("Estimated hours must be greater than zero")
    if request.get("urgency") not in {"Standard", "Priority", "Urgent"}:
        errors.append("Urgency must be Standard, Priority, or Urgent")
    if not parse_skills(request.get("required_skills")):
        errors.append("At least one required skill is needed")
    return errors


def categorize_practice(service: object, required_skills: object = "") -> str:
    text = f"{service} {required_skills}".lower()
    scores = {
        practice: sum(keyword in text for keyword in keywords)
        for practice, keywords in PRACTICE_RULES.items()
    }
    best_score = max(scores.values(), default=0)
    if best_score == 0:
        return "General Consulting"
    return sorted(name for name, score in scores.items() if score == best_score)[0]


def _score_candidate(request: pd.Series, consultant: pd.Series) -> tuple[float, dict[str, float]]:
    required = parse_skills(request["required_skills"])
    offered = parse_skills(consultant["skills"])
    skill_coverage = len(required & offered) / len(required)

    available = max(
        float(consultant["weekly_capacity_hours"])
        - float(consultant["current_allocation_hours"]),
        0.0,
    )
    requested = float(request["estimated_hours"])
    availability_fit = min(available / requested, 1.0)

    project_value = float(request["budget"])
    delivery_cost = requested * float(consultant["hourly_rate"])
    budget_fit = min(project_value / delivery_cost, 1.0) if delivery_cost else 0.0

    preferred_level = str(request.get("preferred_level", "")).strip()
    if preferred_level in LEVEL_RANK:
        level_gap = abs(LEVEL_RANK[str(consultant["level"])] - LEVEL_RANK[preferred_level])
        level_fit = max(0.0, 1.0 - 0.25 * level_gap)
    else:
        level_fit = 1.0

    components = {
        "skills": skill_coverage * 60,
        "availability": availability_fit * 20,
        "budget": budget_fit * 10,
        "level": level_fit * 10,
    }
    return round(sum(components.values()), 1), components


def match_request(request: pd.Series, consultants: pd.DataFrame) -> MatchResult:
    request_id = str(request.get("request_id", "Unknown"))
    practice = categorize_practice(request.get("service"), request.get("required_skills"))
    errors = validate_request(request)
    if errors:
        return MatchResult(
            request_id,
            practice,
            "",
            "",
            0.0,
            "; ".join(errors),
            "Needs input",
            "Request cannot be matched until required information is corrected.",
        )

    required = parse_skills(request["required_skills"])
    candidates: list[tuple[float, pd.Series, dict[str, float]]] = []
    for _, consultant in consultants.iterrows():
        offered = parse_skills(consultant["skills"])
        available = (
            float(consultant["weekly_capacity_hours"])
            - float(consultant["current_allocation_hours"])
        )
        if not required.issubset(offered) or available < float(request["estimated_hours"]):
            continue
        score, components = _score_candidate(request, consultant)
        candidates.append((score, consultant, components))

    if not candidates:
        return MatchResult(
            request_id,
            practice,
            "",
            "",
            0.0,
            "No consultant has all required skills and sufficient available capacity.",
            "Escalate",
            "A staffing lead must adjust timing, scope, or team composition.",
        )

    candidates.sort(
        key=lambda item: (
            -item[0],
            float(item[1]["hourly_rate"]),
            str(item[1]["consultant_id"]),
        )
    )
    score, selected, components = candidates[0]
    available = int(
        float(selected["weekly_capacity_hours"])
        - float(selected["current_allocation_hours"])
    )
    delivery_cost = float(request["estimated_hours"]) * float(selected["hourly_rate"])
    tied = len(candidates) > 1 and candidates[1][0] == score

    reasons: list[str] = []
    status = "Ready for approval"
    if request["urgency"] == "Urgent":
        reasons.append("urgent request")
    if score < 75:
        reasons.append("fit score below 75")
    if delivery_cost > float(request["budget"]):
        reasons.append("estimated delivery cost exceeds budget")
    if tied:
        reasons.append("multiple candidates share the top score")
    if reasons:
        status = "Review required"

    explanation = (
        f"{selected['name']} covers all required skills, has {available} available "
        f"hours, and scores {components['skills']:.0f}/60 on skills, "
        f"{components['availability']:.0f}/20 on capacity, "
        f"{components['budget']:.0f}/10 on budget, and "
        f"{components['level']:.0f}/10 on level."
    )
    decision_reason = (
        "Human review required: " + ", ".join(reasons) + "."
        if reasons
        else "Recommendation is complete; a staffing lead must still approve it."
    )
    return MatchResult(
        request_id,
        practice,
        str(selected["consultant_id"]),
        str(selected["name"]),
        score,
        explanation,
        status,
        decision_reason,
    )


def run_matching(
    requests: pd.DataFrame, consultants: pd.DataFrame
) -> pd.DataFrame:
    results: Iterable[MatchResult] = (
        match_request(request, consultants) for _, request in requests.iterrows()
    )
    return pd.DataFrame([result.__dict__ for result in results])

