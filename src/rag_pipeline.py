import os
from typing import List, Dict
from langchain_community.vectorstores import Chroma
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_groq import ChatGroq
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_core.documents import Document
from langchain_classic.chains import RetrievalQA
from langchain_core.prompts import PromptTemplate

from dotenv import load_dotenv

load_dotenv()

GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
GROQ_MODEL = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2")


class RAGPipeline:
    def __init__(self):
        # Hugging Face sentence transformers for embeddings (runs locally, no cold start)
        self.embeddings = HuggingFaceEmbeddings(model_name=EMBEDDING_MODEL)
        
        # Groq LPUs for ultra-fast sub-second LLM inference
        self.llm = ChatGroq(
            groq_api_key=GROQ_API_KEY if GROQ_API_KEY else "dummy_key",
            model_name=GROQ_MODEL,
            max_tokens=400  # Keep all responses short and concise
        )

        # Custom prompt enforcing concise, Telegram-friendly responses
        self._qa_prompt = PromptTemplate(
            input_variables=["context", "question"],
            template=(
                "You are a concise resume and job description assistant for Telegram.\n"
                "Answer ONLY based on the context below. Be brief — max 150 words.\n"
                "Use bullet points. Do not repeat information.\n\n"
                "Context:\n{context}\n\n"
                "Question: {question}\n\n"
                "Concise Answer:"
            )
        )
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=1000,
            chunk_overlap=200
        )

    def _get_vector_store(self, user_id: str):
        # Unique Chroma collection per user/chat session
        safe_user_id = f"user_{str(user_id).replace('-', '_')}"
        return Chroma(
            collection_name=safe_user_id,
            embedding_function=self.embeddings,
            persist_directory="./chroma_db"
        )

    def get_user_doc_types(self, user_id: str) -> Dict[str, bool]:
        """Check if user has uploaded a 'resume' and/or a 'jd'."""
        try:
            vstore = self._get_vector_store(user_id)
            data = vstore.get(include=["metadatas"])
            metadatas = data.get("metadatas", [])
            doc_types = {meta.get("doc_type") for meta in metadatas if meta}
            return {
                "has_resume": "resume" in doc_types,
                "has_jd": "jd" in doc_types
            }
        except Exception:
            return {"has_resume": False, "has_jd": False}



    def ingest_documents(self, documents: List[Dict[str, str]], user_id: str = "default_user") -> int:
        """
        Ingest multiple documents for a specific user.
        documents parameter format: [{'content': '...', 'doc_type': 'resume'|'jd', 'filename': '...'}]
        """
        docs_to_add = []
        for doc in documents:
            chunks = self.text_splitter.split_text(doc['content'])
            for chunk in chunks:
                docs_to_add.append(
                    Document(
                        page_content=chunk,
                        metadata={
                            "doc_type": doc.get("doc_type", "unknown"),
                            "filename": doc.get("filename", "unknown"),
                            "user_id": str(user_id)
                        }
                    )
                )
        
        if docs_to_add:
            vstore = self._get_vector_store(user_id)
            vstore.add_documents(docs_to_add)
        return len(docs_to_add)

    def query(self, question: str, user_id: str = "default_user") -> str:
        """Query user's isolated vector store with a question and return LLM response."""
        vstore = self._get_vector_store(user_id)
        retriever = vstore.as_retriever(search_kwargs={"k": 3})
        qa_chain = RetrievalQA.from_chain_type(
            llm=self.llm,
            chain_type="stuff",
            retriever=retriever,
            chain_type_kwargs={"prompt": self._qa_prompt}
        )
        response = qa_chain.invoke({"query": question})
        if isinstance(response, dict) and "result" in response:
            return response["result"]
        return str(response)


