import pandas as pd

REQUIRED_COLUMNS = {
    "Candidate_Master": [
        "Candidate_ID", "Candidate_Name", "Location",
        "Total_Experience_Years", "Current_Job_Title",
        "Preferred_Job_Role", "Highest_Qualification",
        "Technical_Skills", "Programming_Languages",
        "Frameworks", "Databases", "Cloud_Technologies",
        "Projects", "Project_Descriptions",
        "Work_Experience", "Resume_Summary"
    ],
    "Candidate_Skills": [
        "Candidate_ID", "Skill_Name", "Skill_Category",
        "Proficiency_Level", "Years_Of_Experience"
    ],
    "Candidate_Projects": [
        "Project_ID", "Candidate_ID", "Project_Title",
        "Project_Domain", "Project_Description",
        "Technologies_Used", "Project_Role"
    ],
    "Candidate_Education": [
        "Education_ID", "Candidate_ID", "Qualification",
        "Degree", "Specialization", "Institution",
        "Graduation_Year"
    ],
    "Candidate_Experience": [
        "Experience_ID", "Candidate_ID", "Company_Name",
        "Job_Title", "Industry", "Start_Date",
        "End_Date", "Experience_Years", "Responsibilities"
    ]
}


def load_candidate_workbook(source):
    """Load and validate the candidate Excel workbook."""

    try:
        excel = pd.ExcelFile(source)
    except Exception as exc:
        raise ValueError(f"Unable to open Excel workbook: {exc}") from exc

    missing_sheets = set(REQUIRED_COLUMNS) - set(excel.sheet_names)

    if missing_sheets:
        raise ValueError(
            f"Missing worksheets: {', '.join(sorted(missing_sheets))}"
        )

    data = {}

    for sheet_name, required_columns in REQUIRED_COLUMNS.items():
        df = pd.read_excel(
            excel,
            sheet_name=sheet_name,
            dtype={"Candidate_ID": "string"}
        )

        df = df.dropna(how="all")
        df.columns = df.columns.astype(str).str.strip()

        missing_columns = set(required_columns) - set(df.columns)

        if missing_columns:
            raise ValueError(
                f"{sheet_name} is missing columns: "
                f"{', '.join(sorted(missing_columns))}"
            )

        if "Candidate_ID" in df.columns:
            df["Candidate_ID"] = df["Candidate_ID"].str.strip()

        data[sheet_name] = df

    master = data["Candidate_Master"]

    if master["Candidate_ID"].isna().any():
        raise ValueError("Candidate_Master contains missing Candidate_ID values.")

    if master["Candidate_ID"].eq("").any():
        raise ValueError("Candidate_Master contains empty Candidate_ID values.")

    if master["Candidate_ID"].duplicated().any():
        duplicates = master.loc[
            master["Candidate_ID"].duplicated(),
            "Candidate_ID"
        ].tolist()

        raise ValueError(f"Duplicate Candidate_ID values: {duplicates}")

    valid_ids = set(master["Candidate_ID"])

    for sheet_name in REQUIRED_COLUMNS:
        if sheet_name == "Candidate_Master":
            continue

        child = data[sheet_name]

        if child["Candidate_ID"].isna().any() or child["Candidate_ID"].eq("").any():
            raise ValueError(
                f"{sheet_name} contains missing Candidate_ID values."
            )

        invalid_ids = set(child["Candidate_ID"]) - valid_ids

        if invalid_ids:
            raise ValueError(
                f"{sheet_name} contains unknown Candidate_ID values: "
                f"{sorted(invalid_ids)}"
            )

    summary = {
        sheet_name: len(df)
        for sheet_name, df in data.items()
    }

    return data, summary
