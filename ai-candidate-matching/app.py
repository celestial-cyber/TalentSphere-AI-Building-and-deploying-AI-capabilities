
import io
import streamlit as st
import pandas as pd
import plotly.express as px

from modules.excel_processor import load_candidate_workbook
from modules.matching_engine import rank_candidates


st.set_page_config(
    page_title="AI Candidate Matching",
    page_icon="🎯",
    layout="wide"
)

# ---------------- SESSION STATE ----------------

defaults = {
    "candidate_data": None,
    "candidate_summary": None,
    "job_role": "",
    "job_description": "",
    "required_skills": "",
    "min_experience": 0,
    "required_qualification": "None",
    "ranked_candidates": None,
}

for key, value in defaults.items():
    if key not in st.session_state:
        st.session_state[key] = value


# ---------------- SIDEBAR ----------------

st.sidebar.title("🎯 Recruiter Workspace")

page = st.sidebar.radio(
    "Navigation",
    [
        "Dashboard",
        "Upload Candidates",
        "Job Requirements",
        "Candidate Ranking"
    ]
)

st.title("AI Candidate Matching & Ranking")
st.caption("Intelligent recruitment decision-support platform")


# ---------------- DASHBOARD ----------------

if page == "Dashboard":

    st.header("Recruitment Overview")

    data = st.session_state.candidate_data
    ranked = st.session_state.ranked_candidates

    total_candidates = (
        len(data["Candidate_Master"])
        if data is not None else 0
    )

    total_ranked = len(ranked) if ranked is not None else 0

    col1, col2, col3 = st.columns(3)

    col1.metric("Total Candidates", total_candidates)
    col2.metric("Candidates Ranked", total_ranked)
    col3.metric(
        "Current Job Role",
        st.session_state.job_role or "Not configured"
    )

    if data is None:
        st.info("Upload your candidate Excel workbook to begin.")
    else:
        st.success("Candidate database successfully loaded.")

    if ranked is not None and not ranked.empty:
        st.subheader("Top 5 Candidates")

        st.dataframe(
            ranked[
                [
                    "Candidate_ID",
                    "Candidate_Name",
                    "Match_Score",
                    "Total_Experience_Years"
                ]
            ].head(5),
            use_container_width=True,
            hide_index=True
        )


# ---------------- UPLOAD CANDIDATES ----------------

elif page == "Upload Candidates":

    st.header("Upload Candidate Database")

    uploaded_file = st.file_uploader(
        "Upload candidate Excel workbook",
        type=["xlsx", "xls"]
    )

    if uploaded_file is not None:

        st.write("Selected file:", uploaded_file.name)

        if st.button("Process Excel Workbook", type="primary"):

            try:
                data, summary = load_candidate_workbook(
                    uploaded_file
                )

                st.session_state.candidate_data = data
                st.session_state.candidate_summary = summary
                st.session_state.ranked_candidates = None

                st.success("Candidate workbook processed successfully!")

            except Exception as error:
                st.error(f"Excel processing failed: {error}")

    if st.session_state.candidate_summary:

        st.subheader("Workbook Summary")

        summary_df = pd.DataFrame(
            list(st.session_state.candidate_summary.items()),
            columns=["Worksheet", "Records"]
        )

        st.dataframe(
            summary_df,
            use_container_width=True,
            hide_index=True
        )


# ---------------- JOB REQUIREMENTS ----------------

elif page == "Job Requirements":

    st.header("Define Job Requirements")

    with st.form("job_requirements_form"):

        job_role = st.text_input(
            "Job Role",
            value=st.session_state.job_role,
            placeholder="Python Developer"
        )

        job_description = st.text_area(
            "Job Description",
            value=st.session_state.job_description,
            height=180,
            placeholder="Describe the responsibilities and requirements..."
        )

        required_skills = st.text_area(
            "Required Skills",
            value=st.session_state.required_skills,
            placeholder="Python, FastAPI, SQL, REST APIs"
        )

        min_experience = st.number_input(
            "Minimum Experience (Years)",
            min_value=0,
            max_value=50,
            value=int(st.session_state.min_experience)
        )

        qualification_options = [
            "None",
            "Diploma",
            "Bachelor",
            "Master",
            "PhD"
        ]

        current_qualification = st.session_state.required_qualification

        if current_qualification not in qualification_options:
            current_qualification = "None"

        required_qualification = st.selectbox(
            "Minimum Educational Qualification",
            qualification_options,
            index=qualification_options.index(current_qualification)
        )

        submitted = st.form_submit_button(
            "Save Job Requirements",
            type="primary"
        )

        if submitted:

            if not job_role.strip():
                st.error("Enter a job role.")

            elif not job_description.strip():
                st.error("Enter a job description.")

            elif not required_skills.strip():
                st.error("Enter at least one required skill.")

            else:
                st.session_state.job_role = job_role
                st.session_state.job_description = job_description
                st.session_state.required_skills = required_skills
                st.session_state.min_experience = min_experience
                st.session_state.required_qualification = required_qualification
                st.session_state.ranked_candidates = None

                st.success("Job requirements saved successfully!")


# ---------------- CANDIDATE RANKING ----------------

elif page == "Candidate Ranking":

    st.header("AI Candidate Ranking")

    if st.session_state.candidate_data is None:
        st.warning("Upload the candidate Excel workbook first.")

    elif not st.session_state.job_role:
        st.warning("Configure job requirements first.")

    else:

        st.write(
            f"Ranking candidates for: **{st.session_state.job_role}**"
        )

        if st.button("Run Candidate Matching", type="primary"):

            try:
                ranked = rank_candidates(
                    data=st.session_state.candidate_data,
                    job_role=st.session_state.job_role,
                    job_description=st.session_state.job_description,
                    required_skills=st.session_state.required_skills,
                    min_experience=st.session_state.min_experience,
                    required_qualification=(
                        None
                        if st.session_state.required_qualification == "None"
                        else st.session_state.required_qualification
                    )
                )

                st.session_state.ranked_candidates = ranked

                st.success("Candidate ranking completed!")

            except Exception as error:
                st.error(f"Ranking failed: {error}")

        ranked = st.session_state.ranked_candidates

        if ranked is not None and not ranked.empty:

            st.divider()

            st.subheader("Ranking Results")

            col1, col2, col3 = st.columns(3)

            col1.metric("Candidates Ranked", len(ranked))

            col2.metric(
                "Highest Match Score",
                f"{ranked['Match_Score'].max():.2f}%"
            )

            col3.metric(
                "Average Match Score",
                f"{ranked['Match_Score'].mean():.2f}%"
            )

            st.subheader("Candidate Filters")

            filter1, filter2 = st.columns(2)

            min_score = filter1.slider(
                "Minimum Match Score",
                min_value=0,
                max_value=100,
                value=0
            )

            max_experience = filter2.number_input(
                "Maximum Experience Filter (Years)",
                min_value=0,
                max_value=50,
                value=50
            )

            filtered = ranked[
                (ranked["Match_Score"] >= min_score)
                & (
                    ranked["Total_Experience_Years"]
                    <= max_experience
                )
            ].copy()

            st.subheader("Ranked Candidates")

            display_columns = [
                "Candidate_ID",
                "Candidate_Name",
                "Current_Job_Title",
                "Location",
                "Total_Experience_Years",
                "Match_Score"
            ]

            st.dataframe(
                filtered[display_columns],
                use_container_width=True,
                hide_index=True
            )

            st.subheader("Candidate Match Score Distribution")

            if not filtered.empty:

                fig = px.bar(
                    filtered.head(15),
                    x="Candidate_Name",
                    y="Match_Score",
                    color="Match_Score",
                    title="Top Candidate Match Scores"
                )

                st.plotly_chart(
                    fig,
                    use_container_width=True
                )

                selected_id = st.selectbox(
                    "Select Candidate for Detailed Analysis",
                    filtered["Candidate_ID"].tolist(),
                    format_func=lambda candidate_id: (
                        filtered.loc[
                            filtered["Candidate_ID"] == candidate_id,
                            "Candidate_Name"
                        ].iloc[0]
                    )
                )

                candidate = filtered[
                    filtered["Candidate_ID"] == selected_id
                ].iloc[0]

                st.subheader("Candidate Profile")

                st.write("**Name:**", candidate["Candidate_Name"])
                st.write("**Experience:**", candidate["Total_Experience_Years"], "years")
                st.write("**Location:**", candidate["Location"])
                st.write("**Current Role:**", candidate["Current_Job_Title"])

                st.metric(
                    "Overall Match Score",
                    f"{candidate['Match_Score']:.2f}%"
                )

                st.subheader("Matching Breakdown")

                score_columns = {
                    "Technical Skills": "Skill_Score",
                    "Job Description": "JD_Similarity",
                    "Project Relevance": "Project_Score",
                    "Experience": "Experience_Score",
                    "Education": "Education_Score"
                }

                for label, column in score_columns.items():
                    st.write(f"{label}: {candidate[column]:.2f}%")
                    st.progress(
                        max(0.0, min(1.0, candidate[column] / 100))
                    )

                st.subheader("Matched Skills")
                st.write(candidate["Matched_Skills"])

                st.subheader("Missing Skills")
                st.write(candidate["Missing_Skills"])

                st.subheader("Relevant Projects and Experience")
                st.write(candidate["Relevant_Projects"])

                st.subheader("Resume Summary")
                st.write(candidate["Resume_Summary"])

            else:
                st.warning("No candidates match the selected filters.")

            st.divider()

            st.subheader("Export Ranking Results")

            output = io.BytesIO()

            with pd.ExcelWriter(
                output,
                engine="openpyxl"
            ) as writer:

                filtered.to_excel(
                    writer,
                    index=False,
                    sheet_name="Candidate_Ranking"
                )

            st.download_button(
                "Download Ranked Candidates Excel",
                data=output.getvalue(),
                file_name="Candidate_Ranking_Results.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            )

            st.caption(
                "Scores are decision-support indicators, not hiring decisions. "
                "Recruiters should review candidate evidence independently."
            )
