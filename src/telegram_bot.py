import os
import logging
from telegram import Update
from telegram.ext import ApplicationBuilder, CommandHandler, MessageHandler, CallbackQueryHandler, filters, ContextTypes

from src.pdf_extractor import PDFExtractor
from src.rag_pipeline import RAGPipeline
import asyncio

from dotenv import load_dotenv

load_dotenv()

logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)

TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
rag_service = RAGPipeline()


from telegram import InlineKeyboardButton, InlineKeyboardMarkup

async def get_main_menu_keyboard():
    keyboard = [
        [
            InlineKeyboardButton("📊 Calculate ATS Score", callback_data="btn_ats_score"),
            InlineKeyboardButton("📝 Executive Summary", callback_data="btn_summary")
        ],
        [
            InlineKeyboardButton("🎓 Recommended Courses", callback_data="btn_courses"),
            InlineKeyboardButton("❓ Custom Question Q&A", callback_data="btn_qa_help")
        ],
        [
            InlineKeyboardButton("🗑️ Clear My Session Data", callback_data="btn_clear_data")
        ]
    ]
    return InlineKeyboardMarkup(keyboard)

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    welcome_text = (
        "👋 **Welcome to AI Resume & Job Description Assistant!**\n\n"
        "📁 **Getting Started**:\n"
        "Upload your **Resume PDF** and **Job Description PDF** in chat.\n\n"
        "🎯 **Choose an Option Below**:"
    )
    reply_markup = await get_main_menu_keyboard()
    if update.message:
        await update.message.reply_text(welcome_text, reply_markup=reply_markup, parse_mode="Markdown")
    elif update.callback_query:
        await update.callback_query.message.reply_text(welcome_text, reply_markup=reply_markup, parse_mode="Markdown")

import re

def clean_markdown_for_telegram(text: str) -> str:
    """Ensure standard Markdown formatting is Telegram-friendly and clean."""
    # Convert unsupported single asterisks or malformed bullet lists
    text = text.replace("**", "<b>TEMP_BOLD</b>")
    text = text.replace("*", "")
    text = text.replace("<b>TEMP_BOLD</b>", "*")
    return text

async def safe_send_markdown(message, text: str, reply_markup=None):
    """Send text with clean Markdown formatting, falling back gracefully to plain text if needed."""
    try:
        await message.reply_text(text, reply_markup=reply_markup, parse_mode="Markdown")
    except Exception:
        # Strip remaining special characters if Markdown rendering fails in Telegram
        clean_text = re.sub(r'[*_`#~]', '', text)
        await message.reply_text(clean_text, reply_markup=reply_markup)

async def button_callback_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    user_id = query.from_user.id
    data = query.data

    doc_status = await asyncio.to_thread(rag_service.get_user_doc_types, user_id)

    if data == "btn_ats_score":
        if not doc_status.get("has_resume"):
            await query.message.reply_text("⚠️ *Resume Missing*: Please upload your *Resume PDF* first!", parse_mode="Markdown")
            return

        if not doc_status.get("has_jd"):
            await query.message.reply_text(
                "📋 *Job Description Needed*:\n\n"
                "Please upload or send the *Job Description (JD) PDF* now to calculate the ATS match!",
                parse_mode="Markdown"
            )
            return

        await query.message.reply_text("📊 *Calculating ATS Match Score...*", parse_mode="Markdown")
        prompt = (
            "Analyze the uploaded resume against the job description. Keep the response concise, clear, and cleanly formatted using bullet points.\n"
            "Format the output strictly as:\n\n"
            "*ATS Score*: X%\n\n"
            "*Key Matched Skills*:\n"
            "• Skill 1\n"
            "• Skill 2\n\n"
            "*Missing Keywords & Gaps*:\n"
            "• Gap 1\n"
            "• Gap 2\n\n"
            "*Top 3 Recommendations*:\n"
            "1. Rec 1\n"
            "2. Rec 2\n"
            "3. Rec 3"
        )
        answer = await asyncio.to_thread(rag_service.query, prompt, user_id)
        reply_markup = await get_main_menu_keyboard()
        await safe_send_markdown(query.message, f"📊 *ATS Score & Match Analysis*:\n\n{answer}", reply_markup)

    elif data == "btn_summary":
        if not doc_status.get("has_resume"):
            await query.message.reply_text("⚠️ *Resume Missing*: Please upload your *Resume PDF* first!", parse_mode="Markdown")
            return

        await query.message.reply_text("📝 *Generating Executive Profile Summary...*", parse_mode="Markdown")
        prompt = (
            "Provide a brief, clean executive profile summary based on the uploaded resume. Keep it under 150 words.\n"
            "Format strictly as:\n\n"
            "*Summary*: Brief 2-sentence overview\n"
            "*Total Experience*: X Years\n"
            "*Core Expertise*: Skill 1, Skill 2, Skill 3\n"
            "*Education*: Degree & Field"
        )
        answer = await asyncio.to_thread(rag_service.query, prompt, user_id)
        reply_markup = await get_main_menu_keyboard()
        await safe_send_markdown(query.message, f"📝 *Executive Profile Summary*:\n\n{answer}", reply_markup)

    elif data == "btn_courses":
        if not doc_status.get("has_jd"):
            await query.message.reply_text("📋 *Job Description Missing*: Upload a *Job Description (JD) PDF* first!", parse_mode="Markdown")
            return

        await query.message.reply_text("🎓 *Analyzing missing skills and suggesting top courses...*", parse_mode="Markdown")
        prompt = (
            "Compare the candidate's resume with the job description. "
            "Identify 3 key skill gaps and suggest top online courses or certifications.\n"
            "Keep the output clear and brief, formatted strictly as:\n\n"
            "*1. Skill Gap*: [Skill Name]\n"
            "• *Course*: Course Name (Platform/Provider)\n"
            "• *Duration*: X Weeks\n\n"
            "*2. Skill Gap*: [Skill Name]\n"
            "• *Course*: Course Name (Platform/Provider)\n"
            "• *Duration*: X Weeks"
        )
        answer = await asyncio.to_thread(rag_service.query, prompt, user_id)
        reply_markup = await get_main_menu_keyboard()
        await safe_send_markdown(query.message, f"🎓 *Recommended Courses*:\n\n{answer}", reply_markup)

    elif data == "btn_qa_help":
        await query.message.reply_text(
            "💬 *Custom Question Mode*:\n\n"
            "Send any question directly in the chat!\n\n"
            "Examples:\n"
            "• *Does candidate meet the Python experience in the JD?*\n"
            "• *List top 3 projects built by candidate.*",
            parse_mode="Markdown"
        )

    elif data == "btn_clear_data":
        await query.message.reply_text("🗑️ *Clearing your session data...*", parse_mode="Markdown")
        try:
            vstore = rag_service._get_vector_store(user_id)
            vstore.delete_collection()
            await query.message.reply_text("✅ Your session documents and data have been cleared successfully!")
        except Exception:
            await query.message.reply_text("✅ Session data reset.")

async def handle_document(update: Update, context: ContextTypes.DEFAULT_TYPE):
    document = update.message.document
    user_id = update.effective_user.id
    if not document.file_name.endswith('.pdf'):
        await update.message.reply_text("⚠️ Please upload a PDF file.")
        return

    await update.message.reply_text(f"⏳ Extracting and indexing `{document.file_name}`...", parse_mode="Markdown")
    
    file = await context.bot.get_file(document.file_id)
    file_bytes = await file.download_as_bytearray()

    text = PDFExtractor.extract_text_from_pdf(bytes(file_bytes))
    if not text.strip():
        await update.message.reply_text("❌ Could not extract text from this PDF.")
        return

    # Infer type: check existing docs in session
    existing_status = await asyncio.to_thread(rag_service.get_user_doc_types, user_id)
    fname_lower = document.file_name.lower()
    
    if "jd" in fname_lower or "job" in fname_lower or "description" in fname_lower:
        doc_type = "jd"
    elif existing_status.get("has_resume") and not existing_status.get("has_jd"):
        doc_type = "jd"
    else:
        doc_type = "resume"
    
    chunks = await asyncio.to_thread(
        rag_service.ingest_documents,
        [{
            "content": text,
            "doc_type": doc_type,
            "filename": document.file_name
        }],
        user_id
    )

    updated_status = await asyncio.to_thread(rag_service.get_user_doc_types, user_id)

    if updated_status.get("has_resume") and not updated_status.get("has_jd"):
        status_msg = f"✅ Indexed `{document.file_name}` as *RESUME*!\n\n📋 Upload the *Job Description (JD) PDF* next, then use /menu to analyze."
    elif updated_status.get("has_resume") and updated_status.get("has_jd"):
        status_msg = f"✅ Indexed `{document.file_name}` as *{doc_type.upper()}*!\n\n🎉 Both docs ready. Use /menu to analyze."
    else:
        status_msg = f"✅ Indexed `{document.file_name}` as *{doc_type.upper()}* ({chunks} chunks). Use /menu to analyze."

    await safe_send_markdown(update.message, status_msg)

async def handle_query(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_query = update.message.text
    user_id = update.effective_user.id
    await update.message.reply_text("🤔 Searching your uploaded documents...")
    
    answer = await asyncio.to_thread(rag_service.query, user_query, user_id)
    reply_markup = await get_main_menu_keyboard()
    await safe_send_markdown(update.message, f"💡 *Answer*:\n\n{answer}", reply_markup)


def main():
    if not TELEGRAM_BOT_TOKEN:
        print("❌ TELEGRAM_BOT_TOKEN missing in environment variables.")
        return

    app = ApplicationBuilder().token(TELEGRAM_BOT_TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("menu", start))
    app.add_handler(CallbackQueryHandler(button_callback_handler))
    app.add_handler(MessageHandler(filters.Document.ALL, handle_document))
    app.add_handler(MessageHandler(filters.TEXT & (~filters.COMMAND), handle_query))

    print("[+] Telegram Bot running with interactive menu options...")

    app.run_polling()

if __name__ == '__main__':
    main()

