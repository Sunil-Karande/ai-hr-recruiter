import os
import re
import pdfplumber
import pytesseract
from PIL import Image
from docx import Document

# ── Set Tesseract path for Windows ─────────────────────────────
pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'


def clean_text(text):
    """
    Gently clean extracted text - only remove invisible chars
    that break keyword matching, keep all real content.
    """
    # Remove only invisible unicode characters
    text = text.replace('\u200b', ' ')   # zero-width space
    text = text.replace('\u200c', ' ')   # zero-width non-joiner
    text = text.replace('\u200d', ' ')   # zero-width joiner
    text = text.replace('\ufeff', ' ')   # BOM
    text = text.replace('\xa0', ' ')     # non-breaking space

    # Fix smart quotes and dashes
    text = text.replace('\u2019', "'")
    text = text.replace('\u2018', "'")
    text = text.replace('\u2013', '-')
    text = text.replace('\u2014', '-')

    # Replace multiple spaces with single space (keep newlines)
    text = re.sub(r'[ \t]+', ' ', text)

    # Max 2 consecutive newlines
    text = re.sub(r'\n{3,}', '\n\n', text)

    return text.strip()


def parse_resume(filepath):
    """
    Parse resume file and extract text.
    Supports: PDF, DOCX, DOC, JPG, PNG
    """
    ext = filepath.rsplit(".", 1)[-1].lower()

    if ext == "pdf":
        text = parse_pdf(filepath)
    elif ext in ("doc", "docx"):
        text = parse_docx(filepath)
    elif ext in ("jpg", "jpeg", "png"):
        text = parse_image(filepath)
    else:
        raise ValueError(f"Unsupported file type: .{ext}")

    # Clean the extracted text
    text = clean_text(text)

    # Never return empty text
    if not text or not text.strip():
        filename = os.path.basename(filepath)
        text = f"Resume file: {filename}. Candidate applied for this position."

    return text


def parse_pdf(filepath):
    """Extract text from PDF - tries multiple methods for best results."""
    text = ""

    # Method 1: PyMuPDF (best quality, gets ALL pages)
    try:
        import fitz
        doc = fitz.open(filepath)
        print(f"📄 PDF has {len(doc)} page(s)")
        for page_num, page in enumerate(doc):
            page_text = page.get_text()
            print(f"   Page {page_num+1}: {len(page_text)} chars")
            text += page_text + "\n"
        doc.close()
        if text.strip():
            print(f"✅ PyMuPDF extracted {len(text)} total chars")
            return text.strip()
    except ImportError:
        print("⚠️ PyMuPDF not installed. Run: pip install pymupdf")
    except Exception as e:
        print(f"PyMuPDF warning: {e}")

    # Method 2: pdfplumber (fallback)
    try:
        with pdfplumber.open(filepath) as pdf:
            print(f"📄 PDF has {len(pdf.pages)} page(s)")
            for i, page in enumerate(pdf.pages):
                page_text = page.extract_text()
                if page_text:
                    print(f"   Page {i+1}: {len(page_text)} chars")
                    text += page_text + "\n"
        if text.strip():
            print(f"✅ pdfplumber extracted {len(text)} total chars")
            return text.strip()
    except Exception as e:
        print(f"pdfplumber warning: {e}")

    # Method 3: OCR fallback for scanned PDFs
    print("⚠️ Trying OCR fallback...")
    text = ocr_pdf(filepath)
    return text.strip()


def ocr_pdf(filepath):
    """Use OCR to extract text from scanned PDF."""
    text = ""
    try:
        import fitz
        doc = fitz.open(filepath)
        for page in doc:
            pix = page.get_pixmap(matrix=fitz.Matrix(2, 2))
            img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
            text += pytesseract.image_to_string(img) + "\n"
        doc.close()
        print(f"✅ OCR extracted {len(text)} chars")
    except ImportError:
        print("⚠️ PyMuPDF not installed. Run: pip install pymupdf")
    except Exception as e:
        print(f"OCR warning: {e}")
    return text.strip()


def parse_docx(filepath):
    """Extract text from a DOCX file."""
    text = ""
    try:
        doc = Document(filepath)
        for para in doc.paragraphs:
            text += para.text + "\n"
        for table in doc.tables:
            for row in table.rows:
                for cell in row.cells:
                    text += cell.text + " "
                text += "\n"
    except Exception as e:
        raise RuntimeError(f"Error parsing DOCX: {str(e)}")
    return text.strip()


def parse_image(filepath):
    """Extract text from an image using OCR."""
    try:
        img  = Image.open(filepath)
        text = pytesseract.image_to_string(img)
    except Exception as e:
        raise RuntimeError(f"Error parsing image: {str(e)}")
    return text.strip()


def extract_candidate_name(text):
    lines = [line.strip() for line in text.split("\n") if line.strip()]
    if lines:
        return lines[0]
    return "Unknown"


def extract_email(text):
    pattern = r"[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+"
    match   = re.search(pattern, text)
    return match.group(0) if match else None


def extract_phone(text):
    pattern = r"(\+?\d[\d\s\-().]{7,}\d)"
    match   = re.search(pattern, text)
    return match.group(0).strip() if match else None


def extract_skills(text, skills_list=None):
    if skills_list is None:
        skills_list = [
            "python", "java", "javascript", "react", "node.js", "sql",
            "machine learning", "deep learning", "nlp", "flask", "django",
            "html", "css", "c++", "c#", "aws", "azure", "docker", "kubernetes",
            "git", "tensorflow", "pytorch", "pandas", "numpy", "scikit-learn",
            "data analysis", "excel", "power bi", "tableau", "communication",
            "leadership", "teamwork", "problem solving", "testing", "selenium",
            "jira", "agile", "scrum", "manual testing", "automation testing",
            "api testing", "postman", "bug reporting", "test cases",
            "sdlc", "stlc", "functional testing", "regression testing",
            "smoke testing", "boundary value analysis", "istqb"
        ]
    found_skills = []
    text_lower   = text.lower()
    for skill in skills_list:
        if skill.lower() in text_lower:
            found_skills.append(skill)
    return found_skills


if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1:
        filepath = sys.argv[1]
        text = parse_resume(filepath)
        print("\n── Cleaned Text ─────────────────────────")
        print(text)
        print(f"\n── Total chars : {len(text)}")
        print("── Name        :", extract_candidate_name(text))
        print("── Email       :", extract_email(text))
        print("── Phone       :", extract_phone(text))
        print("── Skills      :", extract_skills(text))