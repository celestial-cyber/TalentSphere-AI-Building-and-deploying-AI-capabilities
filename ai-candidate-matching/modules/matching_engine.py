
import re
import numpy as np
import pandas as pd

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


# --------------------------------------------------
# MATCHING CONFIGURATION
# --------------------------------------------------


WEIGHTS = {
    "skill_match": 0.40,
    "job_description_match": 0.20,
    "project_relevance": 0.25,
    "experience_match": 0.10,
    "education_match": 0.05,
}


EXACT_SKILL_CREDIT = 1.0
RELATED_SKILL_CREDIT = 0.35


EDUCATION_LEVELS = {
    "high school": 1,
    "intermediate": 2,
    "diploma": 3,
    "bachelor": 4,
    "master": 5,
    "phd": 6,
    "doctorate": 6,
}


# Different names representing the same skill.
SKILL_ALIASES = {
    "javascript": ["js"],
    "typescript": ["ts"],
    "postgresql": ["postgres", "postgres sql"],
    "scikit-learn": ["sklearn", "scikit learn"],
    "node.js": ["nodejs", "node js"],
    "rest api": ["rest apis", "restful api", "restful apis"],
    "machine learning": ["ml"],
    "artificial intelligence": ["ai"],
    "natural language processing": ["nlp"],
    "large language models": ["llm", "llms"],
    "amazon web services": ["aws"],
    "microsoft azure": ["azure"],
    "google cloud platform": ["gcp"],
    "continuous integration": ["ci"],
    "continuous deployment": ["cd"],
}


# Related skills receive partial credit.
# They are NOT considered equivalent.
RELATED_SKILL_FAMILIES = [
    {"fastapi", "django", "flask"},
    {"react", "angular", "vue"},
    {"mysql", "postgresql", "sqlite"},
    {"pytorch", "tensorflow"},
]


MASTER_SKILL_COLUMNS = [
    "Technical_Skills",
    "Programming_Languages",
    "Frameworks",
    "Databases",
    "Cloud_Technologies",
]


# --------------------------------------------------
# TEXT UTILITIES
# --------------------------------------------------

def clean_text(value):
    """Convert missing or non-string values into safe text."""
    if value is None:
        return ""

    try:
        if pd.isna(value):
            return ""
    except (TypeError, ValueError):
        pass

    return str(value).strip()


def normalize_skill(skill):
    """Normalize a skill name."""
    value = clean_text(skill).lower()
    value = value.replace("_", " ")
    value = re.sub(r"\s+", " ", value)
    return value.strip()


def canonicalize_skill(skill):
    """Convert recognized aliases into their canonical skill name."""
    normalized = normalize_skill(skill)

    if not normalized:
        return ""

    for canonical, aliases in SKILL_ALIASES.items():
        all_names = [canonical] + aliases

        if normalized in all_names:
            return canonical

    return normalized


def parse_required_skills(skills):
    """Accept comma, semicolon, newline, or pipe-separated skills."""
    if isinstance(skills, (list, tuple, set)):
        values = skills
    else:
        values = re.split(r"[,;|\n]+", clean_text(skills))

    return sorted({
        canonicalize_skill(skill)
        for skill in values
        if canonicalize_skill(skill)
    })


def split_skill_values(value):
    """Split structured skill fields into individual skill names."""
    return [
        item.strip()
        for item in re.split(r"[,;|\n]+", clean_text(value))
        if item.strip()
    ]


# --------------------------------------------------
# CANDIDATE SKILL EXTRACTION
# --------------------------------------------------

def get_candidate_skills(candidate_id, skills_df, master_row=None):
    """
    Collect skills from Candidate_Skills and structured
    skill fields in Candidate_Master.
    """

    candidate_rows = skills_df[
        skills_df["Candidate_ID"] == candidate_id
    ]

    raw_skills = candidate_rows["Skill_Name"].dropna().tolist()

    if master_row is not None:
        for column in MASTER_SKILL_COLUMNS:
            raw_skills.extend(
                split_skill_values(master_row.get(column, ""))
            )

    return {
        canonicalize_skill(skill)
        for skill in raw_skills
        if canonicalize_skill(skill)
    }


# --------------------------------------------------
# SKILL MATCHING
# --------------------------------------------------

def find_related_skill(required_skill, candidate_skills):
    """Find a related skill from the same skill family."""

    for family in RELATED_SKILL_FAMILIES:

        if required_skill in family:

            matches = sorted(
                candidate_skills.intersection(family)
                - {required_skill}
            )

            if matches:
                return matches[0]

    return None


def evaluate_skill_matches(required_skills, candidate_skills):
    """
    Evaluate each required skill.

    Exact/alias match = 100%
    Related skill = 35%
    Missing skill = 0%
    """

    matched = []
    missing = []
    related = []
    details = []

    total_credit = 0.0

    for required in required_skills:

        if required in candidate_skills:

            credit = EXACT_SKILL_CREDIT

            matched.append(required)

            details.append({
                "Required_Skill": required,
                "Candidate_Evidence": required,
                "Match_Type": "Exact / Alias",
                "Credit": 100,
            })

        else:

            related_skill = find_related_skill(
                required,
                candidate_skills
            )

            if related_skill:

                credit = RELATED_SKILL_CREDIT

                related.append({
                    "Required_Skill": required,
                    "Related_Skill": related_skill,
                })

                details.append({
                    "Required_Skill": required,
                    "Candidate_Evidence": related_skill,
                    "Match_Type": "Related",
                    "Credit": 35,
                })

            else:

                credit = 0.0

                missing.append(required)

                details.append({
                    "Required_Skill": required,
                    "Candidate_Evidence": "",
                    "Match_Type": "Missing",
                    "Credit": 0,
                })

        total_credit += credit

    skill_score = (
        total_credit / len(required_skills) * 100
        if required_skills else 0.0
    )

    return {
        "score": skill_score,
        "matched": matched,
        "missing": missing,
        "related": related,
        "details": details,
    }


# --------------------------------------------------
# EDUCATION MATCHING
# --------------------------------------------------

def calculate_education_score(
    candidate_id,
    education_df,
    required_qualification
):
    """Compare candidate education with minimum qualification."""

    if not required_qualification:
        return 100.0

    candidate_rows = education_df[
        education_df["Candidate_ID"] == candidate_id
    ]

    if candidate_rows.empty:
        return 0.0

    required = normalize_skill(required_qualification)

    required_level = next(
        (
            level
            for name, level in EDUCATION_LEVELS.items()
            if name in required
        ),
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
            clean_text(row.get("Qualification", ""))
            + " "
            + clean_text(row.get("Degree", ""))
        ).lower()

        levels = [
            level
            for name, level in EDUCATION_LEVELS.items()
            if name in text
        ]

        if levels:
            candidate_levels.append(max(levels))

    if not candidate_levels:
        return 0.0

    return (
        100.0
        if max(candidate_levels) >= required_level
        else 0.0
    )


# --------------------------------------------------
# DOCUMENT PREPARATION
# --------------------------------------------------

def prepare_candidate_documents(
    master,
    projects_df,
    experience_df
):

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

    return project_text, experience_text, candidate_documents


# --------------------------------------------------
# MAIN CANDIDATE RANKING ENGINE
# --------------------------------------------------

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

    (
        project_text,
        experience_text,
        candidate_documents
    ) = prepare_candidate_documents(
        master,
        projects_df,
        experience_df
    )

    # TF-IDF job description similarity.
    job_document = clean_text(job_role) + " " + clean_text(job_description)

    corpus = [job_document] + candidate_documents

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

        # Collect candidate skills from both worksheets.
        candidate_skills = get_candidate_skills(
            candidate_id,
            skills_df,
            candidate
        )

        # Evaluate exact, related, and missing skills.
        skill_result = evaluate_skill_matches(
            required,
            candidate_skills
        )

        skill_score = skill_result["score"]

        jd_score = float(jd_similarities[index]) * 100

        # Project relevance.
        projects = project_text.get(candidate_id, "")
        projects_lower = projects.lower()

        project_matches = [
            skill
            for skill in required
            if skill in projects_lower
        ]

        project_score = (
            len(project_matches) / len(required) * 100
            if required else 0.0
        )

        # Experience matching.
        experience = pd.to_numeric(
            pd.Series([
                candidate.get("Total_Experience_Years", 0)
            ]),
            errors="coerce"
        ).fillna(0).iloc[0]

        if min_experience == 0:

            experience_score = 100.0

        else:

            experience_score = min(
                float(experience) / min_experience,
                1.0
            ) * 100

        # Education matching.
        education_score = calculate_education_score(
            candidate_id,
            education_df,
            required_qualification
        )

        # Final weighted score.
        final_score = (
            skill_score * WEIGHTS["skill_match"]
            + jd_score * WEIGHTS["job_description_match"]
            + project_score * WEIGHTS["project_relevance"]
            + experience_score * WEIGHTS["experience_match"]
            + education_score * WEIGHTS["education_match"]
        )

        results.append({

            "Candidate_ID": candidate_id,

            "Candidate_Name": clean_text(
                candidate.get("Candidate_Name")
            ),

            "Location": clean_text(
                candidate.get("Location")
            ),

            "Current_Job_Title": clean_text(
                candidate.get("Current_Job_Title")
            ),

            "Preferred_Job_Role": clean_text(
                candidate.get("Preferred_Job_Role")
            ),

            "Total_Experience_Years": float(experience),

            "Highest_Qualification": clean_text(
                candidate.get("Highest_Qualification")
            ),

            "Match_Score": round(final_score, 2),

            "Skill_Score": round(skill_score, 2),

            "JD_Similarity": round(jd_score, 2),

            "Project_Score": round(project_score, 2),

            "Experience_Score": round(experience_score, 2),

            "Education_Score": round(education_score, 2),

            "Matched_Skills": skill_result["matched"],

            "Missing_Skills": skill_result["missing"],

            "Related_Skills": skill_result["related"],

            "Skill_Match_Details": skill_result["details"],

            "Relevant_Projects": projects[:500],

            "Resume_Summary": clean_text(
                candidate.get("Resume_Summary")
            ),
        })

    ranked = pd.DataFrame(results)

    return ranked.sort_values(
        by="Match_Score",
        ascending=False
    ).reset_index(drop=True)
