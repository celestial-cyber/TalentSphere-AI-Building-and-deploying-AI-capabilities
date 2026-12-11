
from pathlib import Path

from modules.excel_processor import load_candidate_workbook
from modules.matching_engine import rank_candidates


def test_complete_candidate_ranking_pipeline():

    workbook_path = (
        Path(__file__).resolve().parents[1]
        / "data"
        / "uploads"
        / "Candidate_Database.xlsx"
    )

    assert workbook_path.exists(), "Candidate workbook not found"

    data, summary = load_candidate_workbook(workbook_path)

    assert data is not None
    assert "Candidate_Master" in data
    assert len(data["Candidate_Master"]) > 0

    ranked = rank_candidates(
        data=data,
        job_role="Python Backend Developer",
        job_description=(
            "Develop scalable backend applications using Python. "
            "Build REST APIs, manage SQL databases, and work with "
            "FastAPI, Django, PostgreSQL, Git and Docker."
        ),
        required_skills=(
            "Python, FastAPI, Django, REST APIs, SQL, "
            "PostgreSQL, OOP, DSA, Git, Docker, AWS, PyTest"
        ),
        min_experience=2,
        required_qualification="Bachelor"
    )

    assert ranked is not None
    assert not ranked.empty

    required_columns = [
        "Candidate_ID",
        "Candidate_Name",
        "Match_Score",
        "Skill_Score",
        "JD_Similarity",
        "Project_Score",
        "Experience_Score",
        "Education_Score",
        "Matched_Skills",
        "Missing_Skills"
    ]

    for column in required_columns:
        assert column in ranked.columns, (
            f"Missing ranking column: {column}"
        )

    assert ranked["Match_Score"].notna().all()
    assert ranked["Match_Score"].between(0, 100).all()

    assert ranked["Match_Score"].is_monotonic_decreasing

    assert ranked["Candidate_ID"].is_unique

    print("\nCandidate ranking integration test passed!")
    print("Candidates ranked:", len(ranked))
    print("Top candidate:", ranked.iloc[0]["Candidate_Name"])
    print("Top match score:", ranked.iloc[0]["Match_Score"])


