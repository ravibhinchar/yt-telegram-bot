import re
import os
import json
from youtube_transcript_api import YouTubeTranscriptApi, TranscriptsDisabled, NoTranscriptFound

MAX_TRANSCRIPT_LENGTH = 15000  # rough limit to avoid hitting LLM context limits

def extract_video_id(url: str) -> str:
    """Extract YouTube video ID from a URL."""
    # Matches various cases like v=..., youtu.be/..., embed/...
    pattern = r'(?:v=|\/)([0-9A-Za-z_-]{11}).*'
    match = re.search(pattern, url)
    if match:
        return match.group(1)
    
    # Another common pattern for youtu.be
    pattern_short = r'youtu\.be\/([0-9A-Za-z_-]{11})'
    match_short = re.search(pattern_short, url)
    if match_short:
        return match_short.group(1)
        
    return None

def fetch_transcript(video_url: str) -> dict:
    """
    Fetches the transcript for a given YouTube video URL.
    Returns a dict with 'success', 'text', and 'error' keys.
    """
    video_id = extract_video_id(video_url)
    
    if not video_id:
        return {"success": False, "error": "That doesn't look like a valid YouTube link."}
        
    cache_path = os.path.join("cache", f"{video_id}.json")
    
    try:
        # Check Cache
        if os.path.exists(cache_path):
            with open(cache_path, 'r', encoding='utf-8') as f:
                transcript_data = json.load(f)
                
            formatted_transcript = ""
            for entry in transcript_data:
                start_time = int(entry['start'])
                minutes = start_time // 60
                seconds = start_time % 60
                text = entry['text'].replace('\n', ' ')
                formatted_transcript += f"[{minutes:02d}:{seconds:02d}] {text}\n"
                
            return {
                "success": True, 
                "text": formatted_transcript, 
                "video_id": video_id
            }

        # Fetch the transcript
        api = YouTubeTranscriptApi()
        transcript_list = api.list(video_id)
        
        # Default is usually english, find any suitable one
        try:
            transcript = transcript_list.find_transcript(['en', 'en-US', 'en-GB'])
        except Exception:
            # Let it pick the very first transcript available natively
            transcript = list(transcript_list)[0]
                
        raw_transcript_data = transcript.fetch()
        
        # Save to Cache
        try:
            with open(cache_path, 'w', encoding='utf-8') as f:
                dict_list = [{"text": e.text, "start": e.start, "duration": e.duration} for e in raw_transcript_data]
                json.dump(dict_list, f, ensure_ascii=False)
        except Exception:
            pass
        
        # Format with timestamps
        formatted_transcript = ""
        for entry in raw_transcript_data:
            start_time = int(entry.start)
            minutes = start_time // 60
            seconds = start_time % 60
            text = entry.text.replace('\n', ' ')
            formatted_transcript += f"[{minutes:02d}:{seconds:02d}] {text}\n"
        
        # Limit size
        if len(formatted_transcript) > MAX_TRANSCRIPT_LENGTH:
            formatted_transcript = formatted_transcript[:MAX_TRANSCRIPT_LENGTH] + "\n...[Transcript truncated due to length]..."
            
        if not formatted_transcript.strip():
            return {"success": False, "error": "Transcript not available."}
            
        return {"success": True, "text": formatted_transcript, "video_id": video_id}
        
    except TranscriptsDisabled:
        return {"success": False, "error": "Subtitles are disabled by the creator for this video."}
    except NoTranscriptFound:
        return {"success": False, "error": "No transcript available for this video."}
    except Exception as e:
        return {"success": False, "error": f"Failed to fetch transcript: {str(e)}"}
