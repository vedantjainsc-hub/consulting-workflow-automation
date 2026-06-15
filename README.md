# Client Intake and Staffing Automation

An end-to-end management consulting case study for a fictional boutique firm. The project combines process diagnosis, deterministic automation, human-centered controls, and a transparent business case.

![Dashboard preview](assets/dashboard-overview.png)

## Executive Summary

Northstar Advisory receives project requests through email and staffs them through spreadsheets and informal messages. The current process creates avoidable rework, slow client response, inconsistent candidate comparisons, and weak capacity visibility.

The recommendation is to standardize intake and automate validation, categorization, eligibility screening, and candidate ranking. A staffing lead retains final approval, while incomplete, urgent, low-confidence, tied, or infeasible requests are explicitly routed for review.

Using illustrative assumptions of 80 requests per month, the redesigned workflow could return **960 hours annually**, represent approximately **$62,400 of capacity value**, and reduce modeled response time from **24 hours to 2 hours**. These are scenario estimates, not observed client results.

## Problem Diagnosis

| Current-state issue | Root cause | Business consequence |
|---|---|---|
| Incomplete requests | Unstructured email intake | Clarification loops and delayed starts |
| Slow staffing search | Skills and capacity checked manually | Long response time and coordinator effort |
| Inconsistent selection | No common scoring logic | Hard-to-defend staffing decisions |
| Overallocated staff | Capacity data reviewed late | Delivery risk and burnout |
| Limited governance | Decisions live in messages | Weak audit trail and unclear ownership |

## Recommendation

1. Standardize client intake around required fields.
2. Validate requests before staffing work begins.
3. Apply transparent eligibility and scoring rules.
4. Route exceptions to a visible review queue.
5. Require staffing-lead approval before assignment.
6. Pilot with one practice and measure cycle time, match acceptance, override rate, and utilization.

## How the Automation Works

The engine first verifies required fields and valid numeric values. It then categorizes each request by practice area, removes consultants without every required skill or enough available capacity, and scores the remaining candidates:

| Component | Weight |
|---|---:|
| Required-skill coverage | 60 |
| Available capacity | 20 |
| Budget fit | 10 |
| Preferred level fit | 10 |

Ties are resolved deterministically using hourly rate and consultant ID, but tied recommendations are still flagged for human review. Urgent requests, low scores, budget exceptions, incomplete requests, and requests with no feasible candidate also enter the review queue.

## Process Redesign

### Current state

```mermaid
flowchart LR
    A[Client emails request] --> B[Coordinator reads free text]
    B --> C{Information complete?}
    C -- No --> D[Clarification email]
    D --> B
    C -- Yes --> E[Search staffing spreadsheet]
    E --> F[Message practice leads]
    F --> G[Compare candidates manually]
    G --> H[Staffing lead approves]
```

### Future state

```mermaid
flowchart LR
    A[Structured request] --> B[Automated validation]
    B --> C{Complete?}
    C -- No --> D[Targeted corrections]
    C -- Yes --> E[Categorize and score]
    E --> F{Exception?}
    F -- Yes --> G[Review queue]
    F -- No --> H[Ranked recommendation]
    G --> I[Staffing lead]
    H --> I
    I --> J{Human approval}
```

Editable Mermaid source is available in [`docs/current_state.mmd`](docs/current_state.mmd) and [`docs/future_state.mmd`](docs/future_state.mmd).

## Business Case

| Assumption | Value |
|---|---:|
| Requests per month | 80 |
| Manual handling time | 75 minutes/request |
| Automated handling time | 15 minutes/request |
| Loaded labor cost | $65/hour |
| Current response time | 24 hours |
| Target response time | 2 hours |

Calculation:

`80 requests × 12 months × 60 minutes saved ÷ 60 × $65 = $62,400`

The model deliberately excludes revenue uplift and implementation cost because no evidence is available for those values. A real pilot should replace every assumption with observed data.

## Run the Project

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

Run the tests without additional test dependencies:

```bash
python -m unittest discover -s tests -v
```

Regenerate the deterministic recommendation output:

```bash
python scripts/generate_matching_output.py
```

## Repository Structure

```text
app.py                    Streamlit decision-support interface
data/                     Fictional inputs and generated matching output
src/matching.py           Validation, categorization, and matching rules
src/metrics.py            Dashboard and business-case calculations
scripts/                   Reproducible output-generation command
tests/                    Deterministic matching and metric tests
docs/                     Current-state and future-state process maps
assets/                   Dashboard screenshots
executive-presentation.pptx
demo_script.md            Two-minute walkthrough
```

## Controls and Limitations

- All organizations, people, requests, and figures are fictional.
- The scoring model is rules-based and intentionally explainable.
- Final staffing approval is never automated.
- Skill labels are exact normalized matches rather than semantic inference.
- Capacity is modeled weekly and does not include project calendars or partial allocations.
- The prototype stores approval state only in the Streamlit session.
- Production use would require authentication, role-based access, logging, data governance, and integration with CRM and resource-management systems.

## Interview Talking Points

- I began with the operating problem and redesigned the workflow before building the tool.
- I converted subjective staffing judgment into transparent rules while preserving human accountability.
- I separated matching logic from the interface so decisions are testable and reproducible.
- I treated exceptions and overrides as core process requirements, not edge cases.
- I expressed financial value as an assumption-driven model and identified what a pilot must measure.
