from sentence_transformers import SentenceTransformer, util

_model = None


def get_model():
    
    global _model
    if _model is None:
        print(" Loading embedding model (all-MiniLM-L6-v2)...")
        _model = SentenceTransformer('all-MiniLM-L6-v2')
        print(" Model loaded!")
    return _model


def calculate_match_score(resume_text, jd_text, resume_skills=None, jd_skills=None):
    
    model = get_model()

    jd_emb = model.encode(jd_text, convert_to_tensor=True)
    resume_emb = model.encode(resume_text, convert_to_tensor=True)
    semantic = max(0.0, util.cos_sim(resume_emb, jd_emb).item())

    if resume_skills and jd_skills:
        resume_set = {s.lower() for s in resume_skills}
        jd_set = {s.lower() for s in jd_skills}
        overlap = len(resume_set & jd_set) / len(jd_set) if jd_set else 0.0
        final = 0.6 * semantic + 0.4 * overlap
    else:
        final = semantic

    return round(final * 100, 2)


if __name__ == "__main__":
    sample_resume = "Software Engineer with 3 years of experience building Python web apps, working with SQL databases, and setting up Docker containers."
    sample_jd = "Looking for a Software Developer proficient in Python, relational databases like SQL, and containerization with Docker."

    print("\n" + "=" * 50)
    print("Testing Matcher...")
    print("=" * 50)
    score = calculate_match_score(sample_resume, sample_jd)
    print(f"Match Score: {score}%")
    print("=" * 50)
