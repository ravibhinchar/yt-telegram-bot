# YouTube Research Telegram Bot 🤖🎥

A powerful, multi-language Telegram Bot that acts as an intelligent YouTube Research Assistant. It fetches video transcripts, provides perfectly structured summaries, and answers contextually-aware follow-up questions without hallucinating outside information!

## 🚀 Features
- **Instant Structured Summaries:** Extracts the Title, 5 Key Points, Important Timestamps, and Core Takeaways for any YouTube video.
- **Strict Q&A with Memory:** Remembers your conversational history (e.g. "What did he say about pricing?" -> "Who is he?") and absolutely refuses to hallucinate if the answer is not in the video.
- **Multi-Language Support:** Simply text "Summarize in Hindi" or "Explain in Kannada" to completely swap the LLM's output language natively. 
- **Graceful Error Handling:** Cleanly catches invalid links, age-restricted videos, and disabled transcripts with helpful error messages.

---

## 🛠️ Setup Steps

### 1. Prerequisites 
You will need:
- Python 3.9+
- A Telegram Bot Token (Get one from [@BotFather](https://t.me/botfather) on Telegram)
- An OpenRouter API Key (Get one from [OpenRouter](https://openrouter.ai/keys))

### 2. Installation
Clone the repository and install the required dependencies:
```bash
git clone https://github.com/yourusername/yt-telegram-bot.git
cd yt-telegram-bot
pip install -r requirements.txt
```

### 3. Environment Variables
Create a `.env` file in the root directory and add your keys:
```env
TELEGRAM_BOT_TOKEN=your_telegram_bot_token_here
OPENROUTER_API_KEY=your_openrouter_api_key_here
```

### 4. Running the Bot & OpenClaw
Our code supports routing LLM queries through [OpenClaw](https://github.com/openclaw/openclaw), a local AI proxy/gateway. 
- If you run OpenClaw locally, you can configure `.env` with `LLM_HTTP_ENDPOINT=http://127.0.0.1:18791/v1/chat/completions` and pass OpenClaw's auto-generated token in `OPENROUTER_API_KEY`.
- If OpenClaw is disabled or unavailable, the bot defaults directly to the official OpenRouter API.

```bash
python bot.py
```
*The terminal will display `Bot is running...` and you can now open Telegram to start chatting!*

---

## 🏗️ Architecture Explanation

The project uses a clean, modular, service-based architecture that cleanly separates Telegram routing from Business Logic.

```text
yt-telegram-bot/
├── bot.py                  # Main entry point & Telegram routing logic
├── services/
│     ├── transcript.py     # Downloads and formats YouTube transcripts with timestamps
│     ├── llm.py            # Handles LLM Prompt Engineering & OpenClaw/OpenRouter HTTP requests
│     ├── session.py        # Manages In-Memory User State (history, preferred language)
├── .env                    
└── requirements.txt        
```

### The Data Flow:
1. **User Sends Link (Telegram Bot):** `bot.py` catches the regex match for a YouTube URL.
2. **Transcript Service (`youtube-transcript-api`):** The bot extracts the Video ID, downloads the native XML transcript, and cleans/formats it with minute-second timestamps.
3. **Session Memory:** The transcript and the requested language are cached in a Python dictionary mapped to the User's Telegram ID.
4. **LLM Generation via OpenClaw Gateway (or OpenRouter directly):** The transcript is sent alongside highly restricted System Prompts indicating strict format requirements to the `gpt-3.5-turbo` model. **OpenClaw's Role:** OpenClaw acts as an intelligent intermediary proxy. This allows developers to seamlessly test the bot with local LLMs (like Llama/Mistral) or forward queries to external providers (like OpenRouter) without fundamentally changing the Python codebase's structure.
5. **Follow-Up State:** When the user asks a subsequent question, `session.py` retrieves the stored dialogue history and appends it to the Prompt window.

---

## ⚖️ Design Trade-Offs

### 1. In-Memory Session Storage vs. External Database (Redis/Postgres)
**Trade-off:** We use a simple `sessions = {}` Python dictionary to store transcripts, active languages, and conversation history. 
- **Pros:** Instant setup, zero infrastructure overhead, incredibly fast lookups.
- **Cons:** If the script crashes or restarts, all user sessions and conversation context are cleared. Memory usage scales linearly with the number of users concurrently using the bot. 
- *Why:* Perfect for a lightweight, fast-to-deploy bot prototype.

### 2. Direct Transcript Context Injection vs. Vector Database (RAG)
**Trade-off:** We pass the entire transcript string (truncated safely to 15,000 characters) directly into the LLM context query instead of chunking it into an external Vector DB like Pinecone/Chroma.
- **Pros:** Massively reduces complexity. No embeddings to calculate, no external vector networking required. The LLM has the "whole picture" of the video.
- **Cons:** Subject to the "Lost in the Middle" phenomenon for extremely long podcasts, and consumes more input tokens per query. 
- *Why:* `gpt-3.5-turbo` now has a 16k context window natively which safely covers about 95% of standard YouTube videos, making traditional RAG overkill for this scope.

### 3. Webhooks vs. Long Polling
**Trade-off:** The bot uses `app.run_polling()` instead of setting up Telegram Webhooks.
- **Pros:** Runs perfectly behind NATs, firewalls, and local development environments without needing ngrok or a public SSL cert.
- **Cons:** Slightly less efficient at extreme scale compared to event-driven webhooks.
### 4. OpenClaw Proxy vs Direct API Call
**Trade-off:** Our code allows switching between routing requests through a local OpenClaw proxy or calling the OpenRouter API directly.
- **Pros of OpenClaw:** Enables hardware-agnostic local testing, easy model swapping, and offline development with open-source LLMs without touching the backend code. Acts as a unified gateway holding your master configurations.
- **Cons:** Running OpenClaw alongside the bot locally requires extra RAM overhead and managing the local token connection (`http://127.0.0.1:18791`).
- *Why:* We structured `llm.py` so that OpenClaw is the preferred gateway pattern, ensuring maximum deployment flexibility and avoiding lock-in to a strict cloud vendor.
