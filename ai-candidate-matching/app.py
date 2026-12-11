
import io
import streamlit as st
import pandas as pd
import plotly.express as px

from modules.excel_processor import load_candidate_workbook
from modules.matching_engine import rank_candidates

from modules.recruiter_decisions import (
    update_candidate_decision,
    get_decisions_dataframe,
    get_decision_summary,
    DECISION_STATUSES

)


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
    "max_experience":50,
    "max_required_experience": 50,
    "required_qualification": "None",
    "ranked_candidates": None,
    "recruiter_decisions": {},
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
        "Candidate Ranking",
        "Recruiter Decisions"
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

                st.success(
                    "Candidate workbook processed successfully!"
                )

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
            placeholder=(
                "Describe the responsibilities and requirements..."
            )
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
        max_required_experience = st.number_input(
        "Maximum Experience (Years)",
        min_value=0,
        max_value=50,
        value=int(st.session_state.max_required_experience)
        )

        qualification_options = [
            "None",
            "Diploma",
            "Bachelor",
            "Master",
            "PhD"
        ]

        current_qualification = (
            st.session_state.required_qualification
        )

        if current_qualification not in qualification_options:
            current_qualification = "None"

        required_qualification = st.selectbox(
            "Minimum Educational Qualification",
            qualification_options,
            index=qualification_options.index(
                current_qualification
            )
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
            elif max_required_experience < min_experience:
                st.error(
                "Maximum experience must be greater than or equal to minimum experience."
                )

            else:

                st.session_state.job_role = job_role
                st.session_state.job_description = job_description
                st.session_state.required_skills = required_skills
                st.session_state.min_experience = min_experience
                st.session_state.max_required_experience = max_required_experience
                st.session_state.required_qualification = (
                    required_qualification
                )
                st.session_state.ranked_candidates = None

                st.success(
                    "Job requirements saved successfully!"
                )


# ---------------- CANDIDATE RANKING ----------------

elif page == "Candidate Ranking":

    st.header("AI Candidate Ranking")

    if st.session_state.candidate_data is None:

        st.warning(
            "Upload the candidate Excel workbook first."
        )

    elif not st.session_state.job_role:

        st.warning(
            "Configure job requirements first."
        )

    else:

        st.write(
            f"Ranking candidates for: "
            f"**{st.session_state.job_role}**"
        )

        if st.button(
            "Run Candidate Matching",
            type="primary"
        ):

            try:

                ranked = rank_candidates(
                    data=st.session_state.candidate_data,
                    job_role=st.session_state.job_role,
                    job_description=st.session_state.job_description,
                    required_skills=st.session_state.required_skills,
                    min_experience=st.session_state.min_experience,
                    max_experience=st.session_state.max_required_experience,
                    required_qualification=(
                        None
                        if st.session_state.required_qualification == "None"
                        else st.session_state.required_qualification
                    )
                )

                st.session_state.ranked_candidates = ranked

                st.success(
                    "Candidate ranking completed!"
                )

            except Exception as error:

                st.error(
                    f"Ranking failed: {error}"
                )

        ranked = st.session_state.ranked_candidates

        if ranked is not None and not ranked.empty:

            st.divider()

            # ---------------- RANKING METRICS ----------------

            st.subheader("Ranking Results")

            col1, col2, col3 = st.columns(3)

            col1.metric(
                "Candidates Ranked",
                len(ranked)
            )

            col2.metric(
                "Highest Match Score",
                f"{ranked['Match_Score'].max():.2f}%"
            )

            col3.metric(
                "Average Match Score",
                f"{ranked['Match_Score'].mean():.2f}%"
            )

            # ---------------- FILTERS ----------------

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

            # ---------------- RANKED CANDIDATES ----------------

            st.subheader("Ranked Candidates")

            display_columns = [
                "Candidate_ID",
                "Candidate_Name",
                "Current_Job_Title",
                "Location",
                "Total_Experience_Years",
                "Match_Score"
            ]

            available_columns = [
                column
                for column in display_columns
                if column in filtered.columns
            ]

            st.dataframe(
                filtered[available_columns],
                use_container_width=True,
                hide_index=True
            )

            if not filtered.empty:

                # ---------------- SCORE DISTRIBUTION ----------------

                st.subheader(
                    "Candidate Match Score Distribution"
                )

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

                # ---------------- CANDIDATE SELECTION ----------------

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

                # ---------------- CANDIDATE PROFILE ----------------

                st.divider()

                st.subheader("Candidate Profile")

                profile_col1, profile_col2 = st.columns(2)

                profile_col1.write(
                    "**Name:** "
                    + str(candidate.get("Candidate_Name", "N/A"))
                )

                profile_col1.write(
                    "**Experience:** "
                    + str(candidate.get("Total_Experience_Years", 0))
                    + " years"
                )

                profile_col2.write(
                    "**Location:** "
                    + str(candidate.get("Location", "N/A"))
                )

                profile_col2.write(
                    "**Current Role:** "
                    + str(candidate.get("Current_Job_Title", "N/A"))
                )

                st.metric(
                    "Overall Match Score",
                    f"{candidate['Match_Score']:.2f}%"
                )

                # ---------------- MATCHING BREAKDOWN ----------------

                st.subheader("Matching Breakdown")

                score_columns = {
                    "Technical Skills": "Skill_Score",
                    "Job Description": "JD_Similarity",
                    "Project Relevance": "Project_Score",
                    "Experience": "Experience_Score",
                    "Education": "Education_Score"
                }

                for label, column in score_columns.items():

                    score = float(candidate.get(column, 0) or 0)

                    st.write(
                        f"**{label}:** {score:.2f}%"
                    )

                    st.progress(
                        max(0.0, min(1.0, score / 100))
                    )

                # ---------------- SKILL MATCHING ANALYSIS ----------------

                st.divider()

                st.subheader("Skill Matching Analysis")

                matched_skills = candidate.get(
                    "Matched_Skills", []
                )

                related_skills = candidate.get(
                    "Related_Skills", []
                )

                missing_skills = candidate.get(
                    "Missing_Skills", []
                )

                skill_col1, skill_col2, skill_col3 = st.columns(3)

                skill_col1.metric(
                    "Exact Matches",
                    len(matched_skills)
                )

                skill_col2.metric(
                    "Related Matches",
                    len(related_skills)
                )

                skill_col3.metric(
                    "Missing Skills",
                    len(missing_skills)
                )

                st.markdown("#### Skill Match Details")

                skill_details = candidate.get(
                    "Skill_Match_Details", []
                )

                if isinstance(skill_details, list) and skill_details:

                    skill_details_df = pd.DataFrame(
                        skill_details
                    )

                    st.dataframe(
                        skill_details_df,
                        use_container_width=True,
                        hide_index=True
                    )

                else:

                    st.info(
                        "Detailed skill evidence is not available "
                        "for this candidate."
                    )

                st.markdown("#### Exact Matches")

                if matched_skills:
                    st.success(", ".join(map(str, matched_skills)))
                else:
                    st.write("No exact skill matches found.")

                st.markdown(
                    "#### Related / Transferable Skills"
                )

                if related_skills:
                    st.write(related_skills)
                else:
                    st.write("No related skills identified.")

                st.markdown("#### Missing Skills")

                if missing_skills:
                    st.warning(", ".join(map(str, missing_skills)))
                else:
                    st.success(
                        "All required skills have matching evidence."
                    )

                # ---------------- PROJECTS AND EXPERIENCE ----------------

                st.divider()

                st.subheader(
                    "Relevant Projects and Experience"
                )

                st.write(
                    candidate.get(
                        "Relevant_Projects",
                        "No project information available."
                    )
                )

                # ---------------- RESUME SUMMARY ----------------

                st.subheader("Resume Summary")

                st.write(
                    candidate.get(
                        "Resume_Summary",
                        "No resume summary available."
                    )
                )

            else:

                st.warning(
                    "No candidates match the selected filters."
                )

            # ---------------- EXPORT RESULTS ----------------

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
                mime=(
                    "application/vnd.openxmlformats-officedocument."
                    "spreadsheetml.sheet"
                )
            )

            st.caption(
                "Scores are decision-support indicators, not hiring "
                "decisions. Recruiters should review candidate evidence "
                "independently."
            )

        elif ranked is not None:

            st.warning(
                "No candidates were returned by the matching engine."
            )


# ---------------- RECRUITER DECISIONS ----------------

elif page == "Recruiter Decisions":

    st.header("Recruiter Shortlisting & Feedback")

    ranked = st.session_state.ranked_candidates

    if ranked is None or ranked.empty:

        st.warning(
            "Run Candidate Matching first to manage recruiter decisions."
        )

    else:

        st.write(
            "Review ranked candidates and record your hiring decisions."
        )

        # ---------------- DECISION SUMMARY ----------------

        decisions = st.session_state.recruiter_decisions

        summary = get_decision_summary(decisions)

        col1, col2, col3 = st.columns(3)

        col1.metric("Under Review", summary["Under Review"])
        col2.metric("Shortlisted", summary["Shortlisted"])
        col3.metric("Rejected", summary["Rejected"])

        st.divider()

        # ---------------- SELECT CANDIDATE ----------------

        st.subheader("Update Candidate Decision")

        candidate_options = ranked[
            ["Candidate_ID", "Candidate_Name", "Match_Score"]
        ].drop_duplicates(subset=["Candidate_ID"])

        selected_id = st.selectbox(
            "Select Candidate",
            candidate_options["Candidate_ID"].tolist(),
            format_func=lambda candidate_id: (
                candidate_options.loc[
                    candidate_options["Candidate_ID"] == candidate_id,
                    "Candidate_Name"
                ].iloc[0]
                + " ("
                + str(
                    round(
                        candidate_options.loc[
                            candidate_options["Candidate_ID"] == candidate_id,
                            "Match_Score"
                        ].iloc[0],
                        2
                    )
                )
                + "% match)"
            )
        )

        selected_candidate = candidate_options[
            candidate_options["Candidate_ID"] == selected_id
        ].iloc[0]

        existing_decision = decisions.get(str(selected_id), {})

        with st.form("recruiter_decision_form"):

            status = st.selectbox(
                "Recruiter Decision",
                DECISION_STATUSES,
                index=(
                    DECISION_STATUSES.index(existing_decision["Status"])
                    if existing_decision.get("Status") in DECISION_STATUSES
                    else 0
                )
            )

            feedback = st.text_area(
                "Recruiter Feedback",
                value=existing_decision.get("Recruiter_Feedback", ""),
                placeholder="Enter interview observations or feedback..."
            )

            submitted = st.form_submit_button(
                "Save Recruiter Decision",
                type="primary"
            )

            if submitted:

                update_candidate_decision(
                    decisions=decisions,
                    candidate_id=selected_id,
                    candidate_name=selected_candidate["Candidate_Name"],
                    status=status,
                    feedback=feedback
                )

                st.session_state.recruiter_decisions = decisions

                st.success(
                    f"Decision saved for {selected_candidate['Candidate_Name']}!"
                )

                st.rerun()

        # ---------------- DECISION RECORDS ----------------

        st.divider()

        st.subheader("Recruiter Decision Records")

        decisions_df = get_decisions_dataframe(decisions)

        if not decisions_df.empty:

            status_filter = st.selectbox(
                "Filter Decisions",
                ["All"] + DECISION_STATUSES
            )

            displayed_decisions = decisions_df.copy()

            if status_filter != "All":
                displayed_decisions = displayed_decisions[
                    displayed_decisions["Status"] == status_filter
                ]

            st.dataframe(
                displayed_decisions,
                use_container_width=True,
                hide_index=True
            )

            # ---------------- EXPORT DECISIONS ----------------

            output = io.BytesIO()

            with pd.ExcelWriter(
                output,
                engine="openpyxl"
            ) as writer:

                decisions_df.to_excel(
                    writer,
                    index=False,
                    sheet_name="Recruiter_Decisions"
                )

            st.download_button(
                "Download Recruiter Decisions Excel",
                data=output.getvalue(),
                file_name="Recruiter_Decisions.xlsx",
                mime=(
                    "application/vnd.openxmlformats-officedocument."
                    "spreadsheetml.sheet"
                )
            )

        else:

            st.info(
                "No recruiter decisions recorded yet."
            )

        st.caption(
            "Recruiter decisions are currently stored in Streamlit "
            "session state and will not persist after the session ends."
        )

