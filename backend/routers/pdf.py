from fastapi import APIRouter, UploadFile, File
import fitz #PyMuPDF

router = APIRouter()

@router.post("/upload")
async def upload_pdf(file: UploadFile = File(...)):
    contents = await file.read()

    pdf = fitz.open(stream=contents, filetype="pdf")

    full_text = ""

    for page in pdf:
        full_text += page.get_text()

    page_count = pdf.page_count

    pdf.close()

    return {
        "filename" : file.filename,
        "pages" : page_count,
        "characters" : len(full_text),
        "preview" : full_text[:500]
    }