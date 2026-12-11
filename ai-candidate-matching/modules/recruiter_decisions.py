
from datetime import datetime

import pandas as pd


DECISION_STATUSES = [
    "Under Review",
    "Shortlisted",
    "Rejected"
]


def update_candidate_decision(
    decisions,
    candidate_id,
    candidate_name,
    status,
    feedback=""
):
    """Create or update a recruiter's decision for a candidate."""

    if status not in DECISION_STATUSES:
        raise ValueError(
            f"Invalid status. Choose from: {DECISION_STATUSES}"
        )

    decisions[str(candidate_id)] = {
        "Candidate_ID": str(candidate_id),
        "Candidate_Name": str(candidate_name),
        "Status": status,
        "Recruiter_Feedback": str(feedback).strip(),
        "Last_Updated": datetime.now().strftime(
            "%Y-%m-%d %H:%M:%S"
        )
    }

    return decisions


def get_decisions_dataframe(decisions):
    """Convert recruiter decisions into a DataFrame."""

    columns = [
        "Candidate_ID",
        "Candidate_Name",
        "Status",
        "Recruiter_Feedback",
        "Last_Updated"
    ]

    if not decisions:
        return pd.DataFrame(columns=columns)

    return pd.DataFrame(
        list(decisions.values()),
        columns=columns
    )


def get_decision_summary(decisions):
    """Return counts for each recruiter decision status."""

    summary = {
        status: 0
        for status in DECISION_STATUSES
    }

    for decision in decisions.values():
        status = decision["Status"]

        if status in summary:
            summary[status] += 1

    return summary
