from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from typing import List
from src.pdf_extractor import PDFExtractor
from src.rag_pipeline import RAGPipeline


app = FastAPI(title="Resume & JD RAG Pipeline API")
rag_service = None

def get_rag_service():
    global rag_service
    if rag_service is None:
        rag_service = RAGPipeline()
    return rag_service

@app.get("/")
def read_root():
    return {"status": "online", "message": "RAG System Ready"}


@app.post("/upload/")
async def upload_documents(
    doc_type: str = Form(..., description="Document type: 'resume' or 'jd'"),
    files: List[UploadFile] = File(...)
):
    if doc_type not in ["resume", "jd"]:
        raise HTTPException(status_code=400, detail="doc_type must be either 'resume' or 'jd'")

    processed_docs = []
    for file in files:
        if not file.filename.endswith(".pdf"):
            continue
        content_bytes = await file.read()
        extracted_text = PDFExtractor.extract_text_from_pdf(content_bytes)
        if extracted_text.strip():
            processed_docs.append({
                "content": extracted_text,
                "doc_type": doc_type,
                "filename": file.filename
            })

    if not processed_docs:
        raise HTTPException(status_code=400, detail="No valid text extracted from PDF files.")

    service = get_rag_service()
    total_chunks = service.ingest_documents(processed_docs)
    return {
        "status": "success",
        "processed_files": len(processed_docs),
        "total_chunks_indexed": total_chunks
    }

@app.post("/query/")
async def query_rag(question: str = Form(...)):
    if not question.strip():
        raise HTTPException(status_code=400, detail="Question cannot be empty.")
    
    service = get_rag_service()
    answer = service.query(question)
    return {"question": question, "answer": answer}

