import streamlit as st
import requests
import pdfplumber
import re
import os
from dotenv import load_dotenv

# ------------------ CONFIG ------------------
load_dotenv()  # Load .env file
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
BASE_URL = "https://generativelanguage.googleapis.com/v1beta/models"
MODEL = "gemini-2.0-flash"

st.set_page_config(page_title="AI Resume Reviewer", layout="centered")
st.title("📄 AI Resume Reviewer")

# ------------------ FUNCTIONS ------------------

def extract_text_from_pdf(uploaded_file):
    """Extract text from PDF file using pdfplumber"""
    try:
        with pdfplumber.open(uploaded_file) as pdf:
            return "\n".join([page.extract_text() or "" for page in pdf.pages])
    except Exception as e:
        st.error(f"⚠️ Could not extract text from PDF: {e}")
        return ""

@st.cache_data
def call_gemini(prompt):
    """Call Gemini API with given prompt"""
    headers = {
        "Content-Type": "application/json",
        "X-goog-api-key": GEMINI_API_KEY,
    }
    endpoint = f"{BASE_URL}/{MODEL}:generateContent"
    payload = {"contents": [{"parts": [{"text": prompt}]}]}
    response = requests.post(endpoint, headers=headers, json=payload)

    if response.status_code == 200:
        data = response.json()
        try:
            return data["candidates"][0]["content"]["parts"][0]["text"]
        except (KeyError, IndexError):
            return "⚠️ Gemini response format error."
    else:
        return f"❌ Error {response.status_code}: {response.text}"

def extract_keywords(text):
    """Extract simple keywords (words >=5 letters)"""
    return list(set(re.findall(r'\b\w{5,}\b', text.lower())))

# ------------------ UI ------------------

col1, col2 = st.columns(2)

with col1:
    uploaded_resume = st.file_uploader("📎 Upload your Resume (PDF)", type=["pdf"])

with col2:
    job_description = st.text_area("📝 Paste the Job Description")

if st.button("🔍 Analyze Resume", key="analyze_button"):
    if uploaded_resume and job_description:
        with st.spinner("Analyzing your resume..."):

            # Extract resume text
            resume_text = extract_text_from_pdf(uploaded_resume)

            if not resume_text.strip():
                st.error("⚠️ No text could be extracted from the resume.")
            else:
                # Feedback Prompt
                feedback_prompt = f"""
You are a professional resume reviewer and job coach.

Compare the resume with the job description and provide bullet-pointed feedback under the following categories:

1. ✅ Matching strengths  
2. ⚠️ Weak points or missing skills  
3. 🛠️ Suggestions to improve the resume for this job  
4. 💡 Extra ways to make it stand out (keywords, phrasing, formatting)

Resume:
\"\"\"{resume_text}\"\"\"

Job Description:
\"\"\"{job_description}\"\"\"
"""
                feedback = call_gemini(feedback_prompt)

                # Score Prompt
                score_prompt = f"""
You are a resume evaluator. Based on this resume and job description, give a score out of 100 with a short reason.

Resume:
\"\"\"{resume_text}\"\"\"

Job Description:
\"\"\"{job_description}\"\"\"

Output format:
Score: 88/100  
Reason: ...
"""
                score = call_gemini(score_prompt)

                # Keyword Comparison
                resume_keywords = extract_keywords(resume_text)
                jd_keywords = extract_keywords(job_description)
                missing = [kw for kw in jd_keywords if kw not in resume_keywords][:10]

                # ------------------ Results ------------------
                st.subheader("📌 Gemini Feedback")
                st.markdown(feedback)

                st.subheader("📊 Resume Score")
                st.markdown(score)

                if missing:
                    st.subheader("🔑 Missing Keywords")
                    st.markdown(", ".join(missing))

                # Full Report Download
                report = f"""📌 Feedback:
{feedback}

📊 Score:
{score}

🔑 Missing Keywords:
{", ".join(missing) if missing else "None"}"""

                st.download_button(
                    label="📥 Download Full Report",
                    data=report,
                    file_name="resume_report.txt",
                    mime="text/plain"
                )
    else:
        st.warning("⚠️ Please upload both resume and job description.")

# ------------------ FOOTER ------------------
st.markdown("---")
st.markdown(
    "<div style='text-align:center;'>"
    "<b>🚀 InnoVista x PAFLA x Systems Limited – Agentic AI Hackathon 2025</b><br>"
    "Developed by <b>Zohaib</b>"
    "</div>",
    unsafe_allow_html=True
)
