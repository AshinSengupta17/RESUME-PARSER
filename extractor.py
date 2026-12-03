import os
import re
import pdfplumber
from docx import Document


def extract_text_from_pdf(file_path):
   
    text = ""
    try:
        with pdfplumber.open(file_path) as pdf:
            for page in pdf.pages:
                page_chunks = []

                try:
                    tables = page.extract_tables()
                except Exception:
                    tables = []
                for table in tables:
                    for row in table:
                        for cell in row:
                            if cell and cell.strip():
                                page_chunks.append(cell.strip())

               
                page_text = page.extract_text(layout=True, x_tolerance=2, y_tolerance=2)
                if not page_text or len(page_text.strip()) < 20:
                    page_text = page.extract_text()

                if page_text:
                    page_chunks.append(page_text)

                if page_chunks:
                    text += "\n".join(page_chunks) + "\n"

    except Exception as e:
        print(f" Error reading PDF {file_path}: {e}")
    return text


def extract_text_from_docx(file_path):
    
    try:
        doc = Document(file_path)

        for table in doc.tables:
            for row in table.rows:
                for cell in row.cells:
                    if cell.text.strip():
                        text += cell.text.strip() + "\n"

        for para in doc.paragraphs:
            if para.text.strip():
                text += para.text + "\n"

    except Exception as e:
        print(f" Error reading DOCX {file_path}: {e}")
    return text


def normalize_text(text):
    
    text = re.sub(r'\s*@\s*', '@', text)
    text = re.sub(r'(\w)\s*\.\s*(com|in|org|net|edu|io|co|ai|dev)\b', r'\1.\2', text, flags=re.IGNORECASE)
    text = re.sub(r'\+\s+(\d)', r'+\1', text)
    text = re.sub(r'[\u200b\u200c\u200d\ufeff]', '', text)  # zero-width/invisible chars
    text = re.sub(r'[ \t]+', ' ', text)
    return text


def extract_text(file_path):
    
    ext = os.path.splitext(file_path)[1].lower()

    if ext == ".pdf":
        raw_text = extract_text_from_pdf(file_path)
    elif ext == ".docx":
        raw_text = extract_text_from_docx(file_path)
    else:
        raise ValueError(f"Unsupported file type: {ext}. Only PDF and DOCX allowed.")

    if len(raw_text.strip()) < 100:
        print(f" Very little text extracted from {file_path}. "
              f"This may be a scanned/image-based PDF — OCR would be needed.")

    raw_text = normalize_text(raw_text)

    cleaned_lines = [line.strip() for line in raw_text.split("\n") if line.strip()]
    return "\n".join(cleaned_lines)


if __name__ == "__main__":
    test_file = "sample_resumes/resume1.pdf"
    print("=" * 60)
    print(f"Extracting text from: {test_file}")
    print("=" * 60)
    text = extract_text(test_file)
    print(text[:1000])
    print("=" * 60)
    print(f"Total characters extracted: {len(text)}")
