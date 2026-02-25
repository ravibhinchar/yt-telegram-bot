import os
from dotenv import load_dotenv
from telegram import Update
from telegram.ext import ApplicationBuilder, CommandHandler, MessageHandler, filters, ContextTypes

from services.transcript import fetch_transcript
from services.session import update_session, get_session
from services.llm import generate_summary, answer_question

load_dotenv()

TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    welcome_text = (
        "Hello! I am your YouTube Research Assistant.\n"
        "Please send a YouTube link to get started!"
    )
    await update.message.reply_text(welcome_text)

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text
    user_id = update.effective_user.id
    # Check for language preference using basic keywords
    language = "English"
    text_lower = text.lower()
    if "hindi" in text_lower or "हिंदी" in text:
        language = "Hindi"
    elif "kannada" in text_lower or "ಕನ್ನಡ" in text:
        language = "Kannada"
        
    # Check if a video link is in the message (simple check)
    if 'youtube.com' in text or 'youtu.be' in text:
        await update.message.reply_text("Fetching transcript...")
        result = fetch_transcript(text)
        
        if not result['success']:
            # Invalid URL or No transcript
            await update.message.reply_text(result['error'])
            return
            
        transcript = result['text']
        video_id = result['video_id']
        # Store session
        update_session(user_id, transcript=transcript, last_video_id=video_id, language=language)
        
        await update.message.reply_text("Transcript fetched! Generating standard summary...")
        
        # Generate standard summary
        summary = generate_summary(transcript, language=language, mode="summary")
        update_session(user_id, add_message={"role": "assistant", "content": summary})
        
        await update.message.reply_text(summary)
        
    else:
        # Treat as question
        session = get_session(user_id)
        transcript = session.get('transcript')
        
        if not transcript:
            await update.message.reply_text("Please send a YouTube link first.")
            return
            
        # Update language silently if provided in the question
        if language != "English":
            update_session(user_id, language=language)
            
        await update.message.reply_text("Thinking...")
        
        # Get history
        history = session.get('message_history', [])
        
        # Generate answer
        answer = answer_question(transcript, text, language=session.get('language', language), history=history)
        
        # Update session with this QA turn
        update_session(user_id, add_message={"role": "user", "content": text})
        update_session(user_id, add_message={"role": "assistant", "content": answer})
        
        await update.message.reply_text(answer)

async def handle_deepdive(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    session = get_session(user_id)
    transcript = session.get('transcript')
    
    if not transcript:
        await update.message.reply_text("Please send me a YouTube link first before asking for a deep dive!")
        return
        
    await update.message.reply_text("Generating a comprehensive deep dive... (This might take a moment)")
    deepdive = generate_summary(transcript, language=session.get('language', 'English'), mode="deepdive")
    await update.message.reply_text(deepdive)

async def handle_actionpoints(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    session = get_session(user_id)
    transcript = session.get('transcript')
    
    if not transcript:
        await update.message.reply_text("Please send me a YouTube link first before asking for action points!")
        return
        
    await update.message.reply_text("Extracting actionable steps...")
    actionpoints = generate_summary(transcript, language=session.get('language', 'English'), mode="actionpoints")
    await update.message.reply_text(actionpoints)

async def handle_summary_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    session = get_session(user_id)
    transcript = session.get('transcript')
    
    if not transcript:
        await update.message.reply_text("Please send me a YouTube link first!")
        return
        
    await update.message.reply_text("Generating standard summary...")
    summary = generate_summary(transcript, language=session.get('language', 'English'), mode="summary")
    await update.message.reply_text(summary)

if __name__ == '__main__':
    if not TELEGRAM_BOT_TOKEN or TELEGRAM_BOT_TOKEN == "your_telegram_bot_token_here":
        print("Please set TELEGRAM_BOT_TOKEN in .env file")
        exit(1)
        
    app = ApplicationBuilder().token(TELEGRAM_BOT_TOKEN).build()
    
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("deepdive", handle_deepdive))
    app.add_handler(CommandHandler("actionpoints", handle_actionpoints))
    app.add_handler(CommandHandler("summary", handle_summary_command))
    app.add_handler(MessageHandler(filters.TEXT & (~filters.COMMAND), handle_message))
    
    print("Bot is running...")
    app.run_polling()
