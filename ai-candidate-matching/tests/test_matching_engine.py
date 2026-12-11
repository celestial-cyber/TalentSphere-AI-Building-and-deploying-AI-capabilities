
from modules.matching_engine import (
    parse_required_skills,
    evaluate_skill_matches
)


def test_exact_skill_match():
    required = parse_required_skills("Python, Django")
    candidate = {"python", "django"}

    result = evaluate_skill_matches(required, candidate)

    assert result["score"] == 100
    assert len(result["matched"]) == 2
    assert len(result["missing"]) == 0


def test_skill_alias_match():
    required = parse_required_skills("Postgres, AWS")
    candidate = {"postgresql", "amazon web services"}

    result = evaluate_skill_matches(required, candidate)

    assert result["score"] == 100
    assert len(result["matched"]) == 2


def test_related_skill_match():
    required = parse_required_skills("FastAPI")
    candidate = {"django"}

    result = evaluate_skill_matches(required, candidate)

    assert result["score"] == 35
    assert len(result["related"]) == 1
    assert len(result["missing"]) == 0


def test_missing_skill():
    required = parse_required_skills("Python, AWS")
    candidate = {"python"}

    result = evaluate_skill_matches(required, candidate)

    assert result["score"] == 50
    assert len(result["matched"]) == 1
    assert len(result["missing"]) == 1


def test_all_skills_missing():
    required = parse_required_skills("Python, Java")
    candidate = set()

    result = evaluate_skill_matches(required, candidate)

    assert result["score"] == 0
    assert len(result["missing"]) == 2


def test_empty_requirements():
    required = []
    candidate = {"python", "django"}

    result = evaluate_skill_matches(required, candidate)

    assert result["score"] == 0
    assert len(result["matched"]) == 0
