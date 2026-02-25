import os
import requests
import json
from dotenv import load_dotenv

load_dotenv()

OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")
# HTTP endpoint as fallback if WS is not used directly, or if they have an OpenClaw HTTP proxy
HTTP_ENDPOINT = os.getenv("LLM_HTTP_ENDPOINT", "https://openrouter.ai/api/v1/chat/completions")

def generate_summary(transcript: str, language: str = "English", mode: str = "summary") -> str:
    """Generates a structured insight from the transcript based on the mode."""
    system_prompt = "You are an expert YouTube research assistant. You MUST strictly follow the formatting requirements."
    
    lang_instruction = ""
    if language.lower() in ["hindi", "हिंदी"]:
        lang_instruction = "IMPORTANT: You MUST write the ENTIRE response in Hindi."
    elif language.lower() in ["kannada", "ಕನ್ನಡ"]:
        lang_instruction = "IMPORTANT: You MUST write the ENTIRE response in Kannada."
    elif language.lower() != "english":
        lang_instruction = f"IMPORTANT: You MUST write the ENTIRE response in {language}."
        
    # Token Truncation logic based on mode
    truncate_limit = 15000
    if mode == "summary":
        truncate_limit = 8000
    safe_transcript = transcript[:truncate_limit]
        
    if mode == "summary":
        prompt = f"""
{lang_instruction}

Summarize the following video transcript exactly in this structured format:
🎥 Title
📌 5 Key Points
⏱ Important Timestamps
🧠 Core Takeaway

Transcript:
{safe_transcript}
"""
    elif mode == "deepdive":
         prompt = f"""
{lang_instruction}

Write a highly detailed, comprehensive deep dive essay analyzing the arguments, nuances, and underlying themes of this video transcript.
Use multiple paragraphs and rich formatting.

Transcript:
{safe_transcript}
"""
    elif mode == "actionpoints":
        prompt = f"""
{lang_instruction}

Extract a strict bulleted list of 5-10 highly actionable tasks, habits, or steps a user should implement in their own life based on this video transcript.
Format it as a clean checklist.

Transcript:
{safe_transcript}
"""
    else:
        prompt = f"{lang_instruction}\n\nSummarize this transcript:\n{safe_transcript}"

    return _call_llm(system_prompt, [
        {"role": "user", "content": prompt}
    ])

def answer_question(transcript: str, question: str, language: str = "English", history: list = None) -> str:
    """Answers a user question strictly based on the transcript."""
    system_prompt = "You are a strict YouTube research assistant. You answer questions ONLY based on the provided video transcript. Do not hallucinate."
    
    lang_instruction = ""
    if language.lower() in ["hindi", "हिंदी"]:
        lang_instruction = "IMPORTANT: Reply in Hindi."
    elif language.lower() in ["kannada", "ಕನ್ನಡ"]:
        lang_instruction = "IMPORTANT: Reply in Kannada."
    elif language.lower() != "english":
        lang_instruction = f"IMPORTANT: Reply in {language}."

    # Prevent massive context blowouts by roughly truncating the transcript if it's insanely long
    # (Though we already limit it to 15k chars earlier, this provides double safety)
    safe_transcript = transcript[:15000]

    sys_content = f"""
{system_prompt}

{lang_instruction}

RULES:
1. Answer the user's question clearly using ONLY the provided context.
2. If the answer is NOT found in the video transcript context below, you MUST reply exactly with:
"This topic is not covered in the video."

VIDEO TRANSCRIPT CONTEXT:
{safe_transcript}
"""

    messages = [{"role": "system", "content": sys_content}]
    
    # Inject conversational history if present
    if history:
        for msg in history:
            messages.append(msg)
            
    # Add current question
    messages.append({"role": "user", "content": question})

    return _call_llm(system_prompt, messages, pass_messages_directly=True)

def _call_llm(system_prompt: str, user_prompt_or_messages, pass_messages_directly=False) -> str:
    """
    Helper function to call the configured LLM endpoint via HTTP.
    Uses OpenRouter or a custom local HTTP endpoint.
    """
    headers = {
        "Content-Type": "application/json",
    }
    
    if OPENROUTER_API_KEY and OPENROUTER_API_KEY != "your_openrouter_api_key_here":
        headers["Authorization"] = f"Bearer {OPENROUTER_API_KEY}"
    else:
        # Fallback dummy token for local OpenClaw bypass if auth=token is on
        headers["Authorization"] = f"Bearer token"
        
    if pass_messages_directly:
        messages = user_prompt_or_messages
    else:
        messages = user_prompt_or_messages
        
    data = {
        "model": "gpt-3.5-turbo",  # Default model or grab from env
        "messages": messages
    }
    
    # Ensure system prompt is explicitly set if passed safely via user_prompt list wrapping
    if not pass_messages_directly and isinstance(user_prompt_or_messages, list):
        data["messages"] = [{"role": "system", "content": system_prompt}] + user_prompt_or_messages
    
    try:
        response = requests.post(HTTP_ENDPOINT, headers=headers, json=data, timeout=60)
        response.raise_for_status()
        result = response.json()
        return result['choices'][0]['message']['content']
    except Exception as e:
        print(f"LLM Error: {e}")
        return "Sorry, I couldn't generate a response at the moment."
