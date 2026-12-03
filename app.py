import os
import streamlit as st
import pandas as pd
from parser import parse_resume, extract_skills, load_skills
from matcher import calculate_match_score

st.set_page_config(page_title="AI Resume Parser", page_icon="📄", layout="wide")
st.title(" AI Resume Parser")
st.caption("Upload resumes, paste a job description, and get ranked candidate matches.")

uploaded_files = st.file_uploader(
    "Upload resumes (PDF or DOCX)",
    type=["pdf", "docx"],
    accept_multiple_files=True
)

jd = st.text_area("Paste Job Description", height=180)

if st.button(" Analyze", type="primary"):
    if not jd.strip():
        st.warning(" Please paste a Job Description first!")
    elif not uploaded_files:
        st.warning(" Please upload at least one resume!")
    else:
        st.subheader("Analysis Results")
        results_list = []

        os.makedirs("temp_uploads", exist_ok=True)
        progress = st.progress(0, text="Starting analysis...")

        skills_list = load_skills()
        jd_skills = extract_skills(jd, skills_list)

        for i, file in enumerate(uploaded_files):
            progress.progress(i / len(uploaded_files), text=f"Processing {file.name}...")
            temp_path = os.path.join("temp_uploads", file.name)
            try:
                with open(temp_path, "wb") as f:
                    f.write(file.getbuffer())

                parsed = parse_resume(temp_path)
                full_text = parsed.get("raw_text_preview", "")
                match_pct = calculate_match_score(
                    full_text, jd,
                    resume_skills=parsed.get("skills"),
                    jd_skills=jd_skills
                )

                results_list.append({
                    "Candidate Name": parsed.get("name") or "Not Found",
                    "Email": parsed.get("email") or "Not Found",
                    "Phone": parsed.get("phone") or "Not Found",
                    "Matched Skills": ", ".join(parsed.get("skills", [])) or "None Found",
                    "Match %": match_pct
                })
            except Exception as e:
                st.error(f" Error processing {file.name}: {e}")
            finally:
                if os.path.exists(temp_path):
                    os.remove(temp_path)

        progress.progress(1.0, text="Done!")
        progress.empty()

        if not results_list:
            st.warning("No resumes could be processed.")
        else:
            results_list.sort(key=lambda x: x["Match %"], reverse=True)

            display_list = [{**r, "Match %": f"{r['Match %']}%"} for r in results_list]
            st.dataframe(pd.DataFrame(display_list), use_container_width=True, hide_index=True)

            csv = pd.DataFrame(results_list).to_csv(index=False)
            st.download_button(" Download Results as CSV", csv, "resume_analysis.csv", "text/csv")

            top = results_list[0]
            st.success(f" Top candidate: {top['Candidate Name']} — {top['Match %']}% match")
