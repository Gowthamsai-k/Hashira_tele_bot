import sys
from pathlib import Path

# Add src to python path
src_dir = Path(__file__).resolve().parent / "src"
sys.path.insert(0, str(src_dir))

from pdf_extractor import PDFExtractor
from rag_pipeline import RAGPipeline

def test_ingestion_and_rag():
    resumes_dir = Path(__file__).resolve().parent / "data" / "resumes"
    pdf_files = list(resumes_dir.glob("*.pdf"))

    print(f"[+] Found {len(pdf_files)} PDF resume(s) in data/resumes/")
    
    docs_to_ingest = []
    for pdf_path in pdf_files:
        print(f"   Parsing: {pdf_path.name}...")
        with open(pdf_path, "rb") as f:
            text = PDFExtractor.extract_text_from_pdf(f.read())
            if text.strip():
                docs_to_ingest.append({
                    "content": text,
                    "doc_type": "resume",
                    "filename": pdf_path.name
                })
    
    if not docs_to_ingest:
        print("[-] No text could be extracted.")
        return

    print("\n[+] Initializing RAG Pipeline & Embedding into ChromaDB...")
    rag = RAGPipeline()
    num_chunks = rag.ingest_documents(docs_to_ingest)
    print(f"[+] Successfully indexed {num_chunks} chunks!")

    test_query = "Summarize the key skills, education, and technical experience of the candidates."
    print(f"\n[?] Querying RAG System: '{test_query}'")
    print("-" * 50)
    answer = rag.query(test_query)
    print("[+] Answer:\n", answer)
    print("-" * 50)


if __name__ == "__main__":
    test_ingestion_and_rag()
