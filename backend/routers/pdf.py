from fastapi import APIRouter, UploadFile, File
import fitz #PyMuPDF

router = APIRouter()

def chunk_text(text, chunk_size = 1000, overlap = 200):
    chunks = []
    start = 0

    while start < len(text):
        chunk = text[start : start + chunk_size]
        chunks.append(chunk)
        start += chunk_size - overlap
    return chunks

@router.post("/upload")
async def upload_pdf(file: UploadFile = File(...)):
    contents = await file.read()

    pdf = fitz.open(stream=contents, filetype="pdf")

    full_text = ""

    for page in pdf:
        full_text += page.get_text()

    page_count = pdf.page_count

    pdf.close()

    chunks = chunk_text(full_text)

    return {
        "filename" : file.filename,
        "pages" : page_count,
        "characters" : len(full_text),
        "total_chunks" : len(chunks),
        "preview" : full_text[:500]
    }

