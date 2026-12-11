import re
import numpy as np
import pandas as pd

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


WEIGHTS = {
    "skill_match": 0.30,
    "job_description_match": 0.25,
    "project_relevance": 0.20,
    "experience_match": 0.15,
    "education_match": 0.10,
}

EDUCATION_LEVELS = {
    "high school": 1,
    "intermediate": 2,
    "diploma": 3,
    "bachelor": 4,
    "master": 5,
    "phd": 6,
    "doctorate": 6,
}


def clean_text(value):
    """Convert missing or non-string values into safe text."""
    if pd.isna(value):
        return ""
    return str(value).strip()


def normalize_skill(skill):
    """Normalize a skill for consistent comparison."""
    return re.sub(r"\s+", " ", clean_text(skill).lower()).strip()


def parse_required_skills(skills):
    """Accept comma, semicolon, or newline-separated skills."""
    if isinstance(skills, (list, tuple, set)):
        values = skills
    else:
        values = re.split(r"[,;\n]+", clean_text(skills))

    return sorted({
        normalize_skill(skill)
        for skill in values
        if normalize_skill(skill)
    })


def get_candidate_skills(candidate_id, skills_df):
    """Return all normalized skills belonging to a candidate."""
    rows = skills_df[
        skills_df["Candidate_ID"] == candidate_id
    ]

    return {
        normalize_skill(skill)
        for skill in rows["Skill_Name"].dropna()
        if normalize_skill(skill)
    }


def calculate_education_score(candidate_id, education_df, required_qualification):
    """Compare candidate education with the minimum qualification."""
    if not required_qualification:
        return 100.0

    candidate_rows = education_df[
        education_df["Candidate_ID"] == candidate_id
    ]

    if candidate_rows.empty:
        return 0.0

    required = normalize_skill(required_qualification)
    required_level = next(
        (level for name, level in EDUCATION_LEVELS.items()
         if name in required),
        None
    )

    if required_level is None:
        candidate_text = " ".join(
            candidate_rows["Qualification"].fillna("").astype(str)
            + " "
            + candidate_rows["Degree"].fillna("").astype(str)
        ).lower()

        return 100.0 if required in candidate_text else 0.0

    candidate_levels = []

    for _, row in candidate_rows.iterrows():
        text = (
            clean_text(row.get("Qualification", "")) + " "
            + clean_text(row.get("Degree", ""))
        ).lower()

        levels = [
            level for name, level in EDUCATION_LEVELS.items()
            if name in text
        ]

        if levels:
            candidate_levels.append(max(levels))

    if not candidate_levels:
        return 0.0

    return 100.0 if max(candidate_levels) >= required_level else 0.0


def rank_candidates(
    data,
    job_role,
    job_description,
    required_skills,
    min_experience=0,
    required_qualification=None,
):
    """
    Rank candidates against job requirements.

    Returns a DataFrame sorted by final match score.
    """

    master = data["Candidate_Master"].copy()
    skills_df = data["Candidate_Skills"].copy()
    projects_df = data["Candidate_Projects"].copy()
    education_df = data["Candidate_Education"].copy()
    experience_df = data["Candidate_Experience"].copy()

    required = parse_required_skills(required_skills)

    if not clean_text(job_role):
        raise ValueError("Job role is required.")

    if not clean_text(job_description):
        raise ValueError("Job description is required.")

    if not required:
        raise ValueError("At least one required skill must be provided.")

    if min_experience < 0:
        raise ValueError("Minimum experience cannot be negative.")

    # Prepare project text for each candidate.
    project_text = (
        projects_df.assign(
            combined=lambda df: (
                df["Project_Title"].fillna("").astype(str) + " "
                + df["Project_Domain"].fillna("").astype(str) + " "
                + df["Project_Description"].fillna("").astype(str) + " "
                + df["Technologies_Used"].fillna("").astype(str)
            )
        )
        .groupby("Candidate_ID")["combined"]
        .apply(lambda values: " ".join(values))
        .to_dict()
    )

    # Prepare work experience text for each candidate.
    experience_text = (
        experience_df.assign(
            combined=lambda df: (
                df["Job_Title"].fillna("").astype(str) + " "
                + df["Industry"].fillna("").astype(str) + " "
                + df["Responsibilities"].fillna("").astype(str)
            )
        )
        .groupby("Candidate_ID")["combined"]
        .apply(lambda values: " ".join(values))
        .to_dict()
    )

    # Build a searchable document for each candidate.
    candidate_documents = []

    for _, candidate in master.iterrows():
        candidate_id = candidate["Candidate_ID"]

        document = " ".join([
            clean_text(candidate.get("Resume_Summary", "")),
            clean_text(candidate.get("Technical_Skills", "")),
            clean_text(candidate.get("Projects", "")),
            clean_text(candidate.get("Project_Descriptions", "")),
            clean_text(candidate.get("Work_Experience", "")),
            project_text.get(candidate_id, ""),
            experience_text.get(candidate_id, ""),
        ])

        candidate_documents.append(document)

    # Calculate TF-IDF cosine similarity against the job description.
    corpus = [clean_text(job_description)] + candidate_documents

    vectorizer = TfidfVectorizer(
        stop_words="english",
        ngram_range=(1, 2),
        max_features=10000
    )

    try:
        matrix = vectorizer.fit_transform(corpus)
        jd_similarities = cosine_similarity(
            matrix[0:1],
            matrix[1:]
        ).flatten()
    except ValueError:
        jd_similarities = np.zeros(len(master))

    results = []

    for index, (_, candidate) in enumerate(master.iterrows()):
        candidate_id = candidate["Candidate_ID"]

        candidate_skills = get_candidate_skills(
            candidate_id, skills_df
        )

        matched = sorted(set(required) & candidate_skills)
        missing = sorted(set(required) - candidate_skills)

        skill_score = (
            len(matched) / len(required) * 100
        )

        jd_score = float(jd_similarities[index]) * 100

        projects = project_text.get(candidate_id, "").lower()

        if required:
            project_matches = [
                skill for skill in required
                if skill in projects
            ]
            project_score = (
                len(project_matches) / len(required) * 100
            )
        else:
            project_score = 0.0

        experience = pd.to_numeric(
            pd.Series([candidate.get("Total_Experience_Years", 0)]),
            errors="coerce"
        ).fillna(0).iloc[0]

        if min_experience == 0:
            experience_score = 100.0
        else:
            experience_score = min(
                float(experience) / min_experience, 1.0
            ) * 100

        education_score = calculate_education_score(
            candidate_id,
            education_df,
            required_qualification
        )

        final_score = (
            skill_score * WEIGHTS["skill_match"]
            + jd_score * WEIGHTS["job_description_match"]
            + project_score * WEIGHTS["project_relevance"]
            + experience_score * WEIGHTS["experience_match"]
            + education_score * WEIGHTS["education_match"]
        )

        results.append({
            "Candidate_ID": candidate_id,
            "Candidate_Name": clean_text(candidate.get("Candidate_Name")),
            "Location": clean_text(candidate.get("Location")),
            "Current_Job_Title": clean_text(candidate.get("Current_Job_Title")),
            "Preferred_Job_Role": clean_text(candidate.get("Preferred_Job_Role")),
            "Total_Experience_Years": float(experience),
            "Highest_Qualification": clean_text(candidate.get("Highest_Qualification")),
            "Match_Score": round(final_score, 2),
            "Skill_Score": round(skill_score, 2),
            "JD_Similarity": round(jd_score, 2),
            "Project_Score": round(project_score, 2),
            "Experience_Score": round(experience_score, 2),
            "Education_Score": round(education_score, 2),
            "Matched_Skills": matched,
            "Missing_Skills": missing,
            "Relevant_Projects": projects[:500],
            "Resume_Summary": clean_text(candidate.get("Resume_Summary")),
        })

    ranked = pd.DataFrame(results)

    return ranked.sort_values(
        by="Match_Score",
        ascending=False
    ).reset_index(drop=True)
