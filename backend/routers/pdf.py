from fastapi import APIRouter, UploadFile, File
import fitz #PyMuPDF

router = APIRouter()

@router.post("/upload")
async def upload_pdf(file: UploadFile = File(...)):
    contents = await file.read()

    pdf = fitz.open(stream="contents", filetype="pdf")

    full_text = ""

    for page in pdf:
        full_text += page.get_text()

    pdf.close()

    return {
        "filename" : file.filename,
        "pages" : pdf.page_count,
        "characters" : len(full_text),
        "preview" : full_text[:500]
    }