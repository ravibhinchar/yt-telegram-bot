# A simple dict to store sessions per user
# Key: user_id
# Value: dict with keys: 'transcript', 'last_video_id', 'language', 'message_history'

sessions = {}

def get_session(user_id):
    if user_id not in sessions:
        sessions[user_id] = {
            'transcript': None,
            'last_video_id': None,
            'language': 'English',
            'message_history': []
        }
    return sessions[user_id]

def update_session(user_id, transcript=None, last_video_id=None, language=None, add_message=None):
    session = get_session(user_id)
    if transcript is not None:
        session['transcript'] = transcript
        # Reset history when a new video is sent
        session['message_history'] = []
    if last_video_id is not None:
        session['last_video_id'] = last_video_id
    if language is not None:
        session['language'] = language
    if add_message is not None:
        session['message_history'].append(add_message)
        # Keep only the last 6 messages (3 turns)
        if len(session['message_history']) > 6:
            session['message_history'] = session['message_history'][-6:]
    
    sessions[user_id] = session

def clear_session(user_id):
    if user_id in sessions:
        del sessions[user_id]
