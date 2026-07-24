# Hashira Telegram Bot 🤖

An AI-powered **Resume & Job Description Assistant** built with FastAPI, LangChain, Groq, and ChromaDB — delivered as a Telegram bot.

## Features

- 📊 **ATS Score** — Match your resume against a Job Description with a percentage score
- 📝 **Executive Summary** — Brief profile overview from your resume
- 🎓 **Recommended Courses** — Skill gap analysis and course suggestions per JD
- 💬 **Custom Q&A** — Ask anything about the uploaded documents
- 🔒 **User Isolation** — Each Telegram user has a separate document session
- 🗑️ **Clear Session** — Reset and start fresh anytime

## Stack

| Component | Technology |
|-----------|------------|
| LLM Inference | [Groq](https://groq.com) (`llama-3.3-70b-versatile`) |
| Embeddings | HuggingFace (`all-MiniLM-L6-v2`) |
| Vector Store | ChromaDB (local, per-user collections) |
| PDF Parsing | pdfplumber |
| Bot Framework | python-telegram-bot v22 |
| API | FastAPI + Uvicorn |

## Project Structure

```
hashira/
├── src/
│   ├── main.py            # FastAPI REST API
│   ├── rag_pipeline.py    # Embedding, retrieval, and LLM logic
│   ├── pdf_extractor.py   # PDF text extraction
│   └── telegram_bot.py    # Telegram bot handlers
├── data/resumes/          # Uploaded PDFs (git-ignored)
├── chroma_db/             # Vector store (git-ignored)
├── test_rag.py            # API test script
├── requirements.txt
└── .env.example
```

## Setup

1. **Clone the repo**
   ```bash
   git clone https://github.com/Gowthamsai-k/Hashira_tele_bot.git
   cd Hashira_tele_bot
   ```

2. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

3. **Configure environment**
   ```bash
   cp .env.example .env
   # Fill in your GROQ_API_KEY and TELEGRAM_BOT_TOKEN
   ```

4. **Run the Telegram bot**
   ```bash
   python -m src.telegram_bot
   ```

5. **Run the REST API** (optional)
   ```bash
   python -m uvicorn src.main:app --reload --port 8000
   ```

## Usage

1. Start a chat with your bot on Telegram
2. Send `/start` or `/menu` to see options
3. Upload your **Resume PDF**
4. Upload the **Job Description PDF**
5. Use `/menu` to: calculate ATS score, get summary, or find recommended courses
