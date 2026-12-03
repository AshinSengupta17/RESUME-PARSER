import re
import os
import spacy
from extractor import extract_text

nlp = spacy.load("en_core_web_sm")



# 1. EMAIL

def extract_email(text):
    """Robust email extraction, including de-obfuscation of john[at]gmail[dot]com style text."""
    patterns = [
        r'\b[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}\b',
        r'\b[a-zA-Z0-9._%+-]+\s*\[?\s*(?:at|@)\s*\]?\s*[a-zA-Z0-9.-]+\s*\[?\s*(?:dot|\.)\s*\]?\s*[a-zA-Z]{2,}\b',
    ]
    for pattern in patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            email = match.group(0)
            email = re.sub(r'\s*\[?\s*at\s*\]?\s*', '@', email, flags=re.IGNORECASE)
            email = re.sub(r'\s*\[?\s*dot\s*\]?\s*', '.', email, flags=re.IGNORECASE)
            return email.replace(' ', '')
    return None



# 2. PHONE

def extract_phone(text):
   
    patterns = [
        r'\+\d{1,3}[\s.-]?\(?\d{2,5}\)?[\s.-]?\d{3,4}[\s.-]?\d{3,4}',
        r'\(\d{3,5}\)[\s.-]?\d{3,4}[\s.-]?\d{3,4}',
        r'\b[6-9]\d{9}\b',
        r'\b\d{3}[.-]\d{3}[.-]\d{4}\b',
    ]
    for pattern in patterns:
        match = re.search(pattern, text)
        if match:
            phone = match.group(0).strip()
            digits = re.sub(r'\D', '', phone)
            if 10 <= len(digits) <= 15:
                return phone
    return None



# 3. NAME — multi-strategy extractor

NON_NAME_KEYWORDS = {
    "curriculum vitae", "resume", "cv", "profile", "about me", "about",
    "contact", "contact information", "personal information", "personal details",
    "summary", "professional summary", "career objective", "objective",
    "skills", "technical skills", "soft skills", "key skills", "core competencies",
    "experience", "work experience", "professional experience", "employment history",
    "education", "academic background", "qualifications", "certifications",
    "projects", "personal projects", "achievements", "awards", "publications",
    "languages", "hobbies", "interests", "references", "declaration",
    "software engineer", "data scientist", "web developer", "full stack",
    "machine learning", "data science", "artificial intelligence",
    "python developer", "java developer", "frontend", "backend",
    "india", "usa", "united states", "united kingdom",
}

NAME_TITLES = {"mr", "ms", "mrs", "dr", "prof"}


def _clean_line(line):
    return re.sub(r'[|•●○■□▪▫★☆♦♠♣♥]+', ' ', line).strip()


def _is_likely_name(line):
    
    line_clean = _clean_line(line)
    if not line_clean or len(line_clean) < 2 or len(line_clean) > 60:
        return False
    if '@' in line_clean or any(c.isdigit() for c in line_clean):
        return False
    if any(x in line_clean.lower() for x in ["http", "www.", ".com", ".in", "linkedin", "github"]):
        return False
    if line_clean.lower() in NON_NAME_KEYWORDS:
        return False

    words = line_clean.split()
    if words and words[0].lower().rstrip('.') in NAME_TITLES:
        words = words[1:]

    if not (1 <= len(words) <= 5):
        return False

    for word in words:
        clean_word = re.sub(r"[.'\-]", '', word)
        if not clean_word.isalpha():
            return False
        # A bare single letter is only acceptable as a middle initial, e.g. "A."
        # (Earlier version of this check computed a condition and then did
        # `pass`, so it silently allowed every single-letter "word" through —
        # this version actually rejects stray single letters.)
        if len(clean_word) == 1 and not word.endswith('.'):
            return False

    return True


def _normalize_caps(name):
   
    if name.isupper() and len(name) > 3:
        return name.title()
    return name


def extract_name(text):
    
    if not text or not text.strip():
        return "Name Not Detected"

    raw_lines = [line.strip() for line in text.split("\n") if line.strip()]
    if not raw_lines:
        return "Name Not Detected"

    email = extract_email(text)
    if email:
        for i, line in enumerate(raw_lines):
            if email in line:
                for j in range(max(0, i - 3), i):
                    if _is_likely_name(raw_lines[j]):
                        return _normalize_caps(_clean_line(raw_lines[j]))
                for j in range(i + 1, min(len(raw_lines), i + 3)):
                    if _is_likely_name(raw_lines[j]):
                        return _normalize_caps(_clean_line(raw_lines[j]))
                break

    
    candidates = [_clean_line(l) for l in raw_lines[:15] if _is_likely_name(_clean_line(l))]

    
    if candidates:
        candidate_text = "\n".join(_normalize_caps(c) for c in candidates)
        doc = nlp(candidate_text)
        for ent in doc.ents:
            if ent.label_ == "PERSON":
                name = ent.text.strip()
                if name.lower() not in NON_NAME_KEYWORDS and 1 <= len(name.split()) <= 5:
                    return _normalize_caps(name)

       
        return _normalize_caps(candidates[0])

    
    doc = nlp(text[:500])
    for ent in doc.ents:
        if ent.label_ == "PERSON" and _is_likely_name(ent.text.strip()):
            return _normalize_caps(ent.text.strip())

    return "Name Not Detected"



# 4. SKILLS

def load_skills(skills_file="skills.txt"):
    
    if not os.path.isabs(skills_file):
        base_dir = os.path.dirname(os.path.abspath(__file__))
        skills_file = os.path.join(base_dir, skills_file)
    try:
        with open(skills_file, "r", encoding="utf-8") as f:
            # dict.fromkeys instead of set() so duplicates are removed
            
            skills = list(dict.fromkeys(line.strip() for line in f if line.strip()))
        return skills
    except FileNotFoundError:
        print(f" Warning: {skills_file} not found. Defaulting to empty skill list.")
        return []


def extract_skills(text, skills_list):
    found = set()
    text_lower = text.lower()
    for skill in skills_list:
        pattern = r'\b' + re.escape(skill.lower()) + r'\b'
        if re.search(pattern, text_lower):
            found.add(skill)
    return sorted(found)



# 5. EDUCATION

def extract_education(text):
    degree_keywords = [
        "B.Tech", "B.E.", "M.Tech", "M.E.", "Bachelor", "Master",
        "PhD", "Ph.D", "B.Sc", "M.Sc", "BCA", "MCA", "MBA", "B.Com", "M.Com",
        "Diploma", "12th", "10th", "Class XII", "Class X",
        "High School", "Secondary", "Undergraduate", "Postgraduate"
    ]
    education_lines, seen = [], set()
    for line in text.split("\n"):
        for kw in degree_keywords:
            if kw.lower() in line.lower():
                clean = line.strip()
                if clean not in seen and len(clean) < 200:
                    education_lines.append(clean)
                    seen.add(clean)
                break
    return education_lines[:5]



# 6. EXPERIENCE

def extract_experience(text, skills_blocklist=None):
    doc = nlp(text)
    orgs = set()
    edu_keywords = ["university", "college", "institute", "school", "iit", "nit", "academy"]
    skills_blocklist = {s.lower() for s in (skills_blocklist or [])}

    for ent in doc.ents:
        if ent.label_ == "ORG":
            name = ent.text.strip()
            name_lower = name.lower()
            if any(kw in name_lower for kw in edu_keywords):
                continue
            if name_lower in skills_blocklist:
                continue
            if 2 <= len(name) <= 50 and not any(c.isdigit() for c in name):
                orgs.add(name)
    return sorted(orgs)[:10]



# MAIN PARSER

def parse_resume(file_path):
    text = extract_text(file_path)
    if not text:
        return {"error": "Could not extract text from file"}

    skills_list = load_skills()

    return {
        "name": extract_name(text),
        "email": extract_email(text),
        "phone": extract_phone(text),
        "skills": extract_skills(text, skills_list),
        "education": extract_education(text),
        "experience": extract_experience(text, skills_blocklist=skills_list),
        "raw_text_preview": text,
    }


if __name__ == "__main__":
    import json
    import glob

    files = glob.glob("sample_resumes/*.pdf") + glob.glob("sample_resumes/*.docx")
    if not files:
        print("No resumes found in sample_resumes/")
    else:
        os.makedirs("output", exist_ok=True)
        for f in files:
            print("\n" + "=" * 60)
            print(f"Parsing: {f}")
            print("=" * 60)
            result = parse_resume(f)
            display = {k: v for k, v in result.items() if k != "raw_text_preview"}
            print(json.dumps(display, indent=2, ensure_ascii=False))

            base = os.path.splitext(os.path.basename(f))[0]
            with open(f"output/{base}.json", "w", encoding="utf-8") as out:
                json.dump(display, out, indent=2, ensure_ascii=False)
            print(f" Saved output/{base}.json")
