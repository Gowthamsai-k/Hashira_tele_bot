import pdfplumber
from typing import List, Dict, Any

class PDFExtractor:
    @staticmethod
    def extract_text_from_pdf(file_bytes: bytes) -> str:
        """Extract clean text content from a PDF file using pdfplumber."""
        extracted_text = []
        import io
        with pdfplumber.open(io.BytesIO(file_bytes)) as pdf:
            for page_num, page in enumerate(pdf.pages):
                text = page.extract_text()
                if text:
                    extracted_text.append(text)
        return "\n\n".join(extracted_text)
