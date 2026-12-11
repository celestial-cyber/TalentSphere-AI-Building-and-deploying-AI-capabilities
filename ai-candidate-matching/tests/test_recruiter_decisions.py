
from modules.recruiter_decisions import (
    update_candidate_decision,
    get_decisions_dataframe,
    get_decision_summary
)


def test_update_candidate_decision():
    decisions = {}

    update_candidate_decision(
        decisions,
        "C001",
        "John Smith",
        "Shortlisted",
        "Strong Python and SQL skills"
    )

    assert decisions["C001"]["Status"] == "Shortlisted"
    assert decisions["C001"]["Recruiter_Feedback"] == (
        "Strong Python and SQL skills"
    )


def test_update_existing_decision():
    decisions = {}

    update_candidate_decision(
        decisions, "C001", "John Smith", "Under Review"
    )

    update_candidate_decision(
        decisions, "C001", "John Smith", "Rejected",
        "Insufficient experience"
    )

    assert len(decisions) == 1
    assert decisions["C001"]["Status"] == "Rejected"


def test_invalid_status():
    decisions = {}

    try:
        update_candidate_decision(
            decisions, "C001", "John Smith", "Selected"
        )
    except ValueError:
        pass
    else:
        raise AssertionError("Invalid status was accepted")


def test_decision_summary():
    decisions = {}

    update_candidate_decision(
        decisions, "C001", "John", "Shortlisted"
    )

    update_candidate_decision(
        decisions, "C002", "Alex", "Rejected"
    )

    update_candidate_decision(
        decisions, "C003", "Sam", "Under Review"
    )

    summary = get_decision_summary(decisions)

    assert summary["Shortlisted"] == 1
    assert summary["Rejected"] == 1
    assert summary["Under Review"] == 1


def test_empty_decisions_dataframe():
    df = get_decisions_dataframe({})

    assert df.empty
    assert "Candidate_ID" in df.columns
