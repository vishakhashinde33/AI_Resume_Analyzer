
import streamlit as st
import pdfplumber
import google.generativeai as genai
import plotly.graph_objects as go
import re
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet

# -------------------------
# Gemini API Setup
# -------------------------

API_KEY = "ADD_YOUR_GEMINI_API_KEY"

genai.configure(api_key=API_KEY)

model = genai.GenerativeModel("gemini-2.5-flash")


def extract_score(review_text):

    match = re.search(
        r'(\d+)\s*/\s*100',
        review_text
    )

    if match:
        return int(match.group(1))

    return 50


def extract_ats_score(ats_text):

    match = re.search(
        r'(\d+)\s*%',
        ats_text
    )

    if match:
        return int(match.group(1))

    return 50

def extract_role_score(text):

    match = re.search(
        r'Role Suitability Score.*?(\d+)',
        text,
        re.IGNORECASE
    )

    if match:
        return int(match.group(1))

    return 50

def create_resume_pdf(report_text):

    pdf_file = "resume_report.pdf"

    doc = SimpleDocTemplate(pdf_file)

    styles = getSampleStyleSheet()

    content = []

    content.append(
        Paragraph(
            "AI Resume Analysis Report",
            styles['Title']
        )
    )

    content.append(Spacer(1, 12))

    content.append(
        Paragraph(
            report_text.replace("\n", "<br/>"),
            styles['BodyText']
        )
    )

    doc.build(content)

    return pdf_file

# -------------------------
# Session State
# -------------------------

if "review_done" not in st.session_state:
    st.session_state.review_done = False

if "review_text" not in st.session_state:
    st.session_state.review_text = ""

if "resume_score" not in st.session_state:
    st.session_state.resume_score = 0

if "ats_text" not in st.session_state:
    st.session_state.ats_text = ""

if "ats_score" not in st.session_state:
    st.session_state.ats_score = 0

if "role_score" not in st.session_state:
    st.session_state.role_score = 0

# -------------------------
# App UI
# -------------------------

st.title("🤖 AI Resume Analyzer")

st.write("Upload your resume and get AI-powered feedback.")

# -------------------------
# Resume Upload
# -------------------------

uploaded_file = st.file_uploader(
    "Upload Resume",
    type=["pdf"]
)

if uploaded_file is not None:

    st.success("Resume Uploaded Successfully!")

    resume_text = ""

    with pdfplumber.open(uploaded_file) as pdf:
        for page in pdf.pages:
            text = page.extract_text()

            if text:
                resume_text += text

    # -------------------------
    # Extracted Text
    # -------------------------

    st.subheader("Extracted Resume Text")

    st.text_area(
        "Resume Content",
        resume_text,
        height=300
    )

    # -------------------------
    # Resume Review
    # -------------------------

    if st.button("Review Resume"):

        prompt = f"""
        You are an expert HR recruiter.

        Analyze this resume and provide:

        1. Candidate Role
        2. Skills Found
        3. Strengths
        4. Weaknesses
        5. Resume Score out of 100
        6. Missing Skills
        7. Suggestions for Improvement

        Resume:
        {resume_text}
        """

        response = model.generate_content(prompt)

        st.session_state.review_text = response.text

        match = re.search(r'(\d+)\s*/\s*100', response.text)

        if match:
            st.session_state.resume_score = int(match.group(1))
        else:
            st.session_state.resume_score = 50

        st.session_state.review_done = True


    # -------------------------
    # Show Review
    # -------------------------

    if st.session_state.review_done:

        st.subheader("📄 Resume Analysis Report")

        st.write(st.session_state.review_text)

        st.markdown("---")

        st.subheader("🚀 Advanced Features")

        feature = st.radio(
            "Choose Next Analysis",
            [
                "ATS Match Analysis",
                "Resume Score Dashboard"
            ]
        )

        # -------------------------
        # ATS Match Analysis
        # -------------------------

        if feature == "ATS Match Analysis":

            job_description = st.text_area(
                "Paste Job Description Here",
                height=200
            )

            if st.button("Analyze ATS Match"):

                ats_prompt = f"""
                You are a Senior HR Recruiter and ATS System.

                Analyze the resume against the job description.

                Provide:

                1. ATS Match Score (%) out of 100

                2. Role Suitability Score (%) out of 100

                3. Hiring Recommendation
                (Highly Recommended / Recommended / Maybe / Not Recommended)

                4. Matching Skills 
                - skill 1
                - skill 2

                5. Missing Skills
                - skill 1
                - skill 2 

                6. Candidate Strengths
                - point 1
                - point 2

                7. Candidate Weaknesses
                - point 1
                - point 2

                8. Resume Improvements Needed
                - improvement 1
                - improvement 2

                9. Suggested Certifications or Courses
                - course 1
                - course 2

                Resume:
                {resume_text}

                Job Description:
                {job_description}
                """

                if job_description.strip() == "":
                    st.warning("Please enter a Job Description")
                    st.stop()

                ats_response = model.generate_content(
                    ats_prompt
                )

                st.session_state.ats_text = ats_response.text

                st.session_state.ats_score = extract_ats_score(
                    ats_response.text
                )

                st.session_state.role_score = extract_role_score(
                    ats_response.text
                )

            if st.session_state.ats_text != "":

                st.subheader("🎯 ATS Match Report")

                st.write(
                    st.session_state.ats_text
                )

            
                st.subheader("📊 ATS Dashboard")

                col1, col2, col3 = st.columns(3)

                with col1:

                    st.metric(
                        "ATS Match",
                        f"{st.session_state.ats_score}%"
                    )

                with col2:

                    st.metric(
                        "Role Suitability",
                        f"{st.session_state.role_score}%"
                    )

                with col3:

                    if st.session_state.role_score >= 80:
                        st.success("Highly Recommended")

                    elif st.session_state.role_score >= 65:
                        st.success("Recommended")

                    elif st.session_state.role_score >= 50:
                        st.warning("Maybe")

                    else:
                        st.error("Not Recommended")

                fig = go.Figure(
                    go.Indicator(
                        mode="gauge+number",
                        value=st.session_state.ats_score,
                        title={
                            "text": "ATS Match Score"
                        },
                        gauge={
                            "axis": {
                                "range": [0, 100]
                            },
                            "steps": [
                                {
                                    "range": [0, 40],
                                    "color": "red"
                                },
                                {
                                    "range": [40, 70],
                                    "color": "orange"
                                },
                                {
                                    "range": [70, 100],
                                    "color": "lightgreen"
                                }
                            ]
                        }
                    )
                )

                st.plotly_chart(
                    fig,
                    use_container_width=True,
                    key="ats_dashboard_chart"
                )

                pdf_path = create_resume_pdf(
                    st.session_state.ats_text
                )

                with open(pdf_path, "rb") as pdf_file:

                    st.download_button(
                        label="📥 Download ATS Report",
                        data=pdf_file,
                        file_name="ATS_Report.pdf",
                        mime="application/pdf"
                    )

        # -------------------------
        # Resume Score Dashboard
        # -------------------------

        elif feature == "Resume Score Dashboard":
            score = extract_score(
                st.session_state.review_text
            )

            review_text = st.session_state.review_text

            skills_found = len(
                re.findall(
                    r'(?i)skills found.*?(?:\n|$)',
                    review_text
                )
            )

            missing_skills = len(
                re.findall(
                    r'(?i)missing skills.*?(?:\n|$)',
                    review_text
                )
            )

            if score >= 80:
                level = "Advanced"
            elif score >= 60:
                level = "Intermediate"
            else:
                level = "Beginner"

            st.subheader("📊 Resume Score Dashboard")

            col1, col2, col3, col4 = st.columns(4)

            col1.metric(
                "Resume Score",
                f"{score}/100"
            )

            col2.metric(
                "Skills Found",
                skills_found
            )

            col3.metric(
                "Missing Skills",
                missing_skills
            )

            col4.metric(
                "Resume Level",
                level
            )

            fig = go.Figure(
                go.Indicator(
                    mode="gauge+number",
                    value=score,
                    title={"text": "Resume Score"},
                    gauge={
                        "axis": {"range": [0, 100]},
                        "steps": [
                            {"range": [0, 40], "color": "red"},
                            {"range": [40, 70], "color": "orange"},
                            {"range": [70, 100], "color": "lightgreen"}
                        ]
                    }
                )
            )

            st.plotly_chart(
                fig, 
                use_container_width=True,
                key="resume_dashboard_chart"
            )

            # PDF Download Button
            
            pdf_path = create_resume_pdf(
                st.session_state.review_text
            )

            with open(pdf_path, "rb") as pdf_file:

                st.download_button(
                label="📥 Download Resume Report",
                data=pdf_file,
                file_name="Resume_Report.pdf",
                mime="application/pdf"
                )