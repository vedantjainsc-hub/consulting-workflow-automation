import unittest

import pandas as pd

from src.matching import match_request, run_matching
from src.metrics import calculate_business_case, calculate_dashboard_metrics


def consultant(
    consultant_id="CON-1",
    name="Alex",
    skills="automation|python",
    capacity=40,
    allocated=10,
    rate=150,
    level="Consultant",
):
    return {
        "consultant_id": consultant_id,
        "name": name,
        "skills": skills,
        "weekly_capacity_hours": capacity,
        "current_allocation_hours": allocated,
        "hourly_rate": rate,
        "level": level,
    }


def request(**overrides):
    values = {
        "request_id": "REQ-1",
        "industry": "Technology",
        "service": "Workflow Automation",
        "urgency": "Standard",
        "budget": 10000,
        "required_skills": "automation|python",
        "estimated_hours": 20,
        "preferred_level": "Consultant",
    }
    values.update(overrides)
    return pd.Series(values)


class MatchingTests(unittest.TestCase):
    def test_complete_request_matches(self):
        result = match_request(request(), pd.DataFrame([consultant()]))
        self.assertEqual(result.recommended_consultant, "CON-1")
        self.assertEqual(result.review_status, "Ready for approval")

    def test_incomplete_request_needs_input(self):
        result = match_request(
            request(required_skills=""), pd.DataFrame([consultant()])
        )
        self.assertEqual(result.review_status, "Needs input")
        self.assertIn("required skills", result.explanation.lower())

    def test_no_qualified_consultant_escalates(self):
        result = match_request(
            request(required_skills="healthcare|automation"),
            pd.DataFrame([consultant()]),
        )
        self.assertEqual(result.review_status, "Escalate")

    def test_equal_scores_use_rate_then_id_and_require_review(self):
        consultants = pd.DataFrame(
            [
                consultant("CON-2", "Taylor", rate=160),
                consultant("CON-1", "Jordan", rate=150),
            ]
        )
        result = match_request(request(), consultants)
        self.assertEqual(result.recommended_consultant, "CON-1")
        self.assertEqual(result.review_status, "Review required")
        self.assertIn("multiple candidates", result.decision_reason)

    def test_overallocated_consultant_is_excluded(self):
        consultants = pd.DataFrame(
            [
                consultant("CON-1", "Alex", allocated=35),
                consultant("CON-2", "Jordan", allocated=10, rate=160),
            ]
        )
        result = match_request(request(estimated_hours=20), consultants)
        self.assertEqual(result.recommended_consultant, "CON-2")

    def test_urgent_request_always_requires_review(self):
        result = match_request(
            request(urgency="Urgent"), pd.DataFrame([consultant()])
        )
        self.assertEqual(result.review_status, "Review required")
        self.assertIn("urgent request", result.decision_reason)

    def test_repeated_runs_are_identical(self):
        requests = pd.DataFrame([request(), request(request_id="REQ-2")])
        consultants = pd.DataFrame([consultant()])
        first = run_matching(requests, consultants)
        second = run_matching(requests, consultants)
        pd.testing.assert_frame_equal(first, second)

    def test_dashboard_and_business_case_math(self):
        requests = pd.DataFrame([request()])
        consultants = pd.DataFrame([consultant(capacity=40, allocated=20)])
        matches = run_matching(requests, consultants)
        metrics = calculate_dashboard_metrics(requests, consultants, matches)
        case = calculate_business_case()
        self.assertEqual(metrics["utilization"], 0.5)
        self.assertEqual(case["annual_hours_saved"], 960)
        self.assertEqual(case["annual_savings"], 62400)


if __name__ == "__main__":
    unittest.main()

