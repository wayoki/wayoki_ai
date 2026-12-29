import re

def normalize(text):
    result = ''
    if isinstance(text, dict):
        result += text["text"]
    elif isinstance(text, list):
        for arr in text:
            if isinstance(arr, str):
                result += arr
            elif isinstance(arr, dict):
                result += arr["text"]
    elif isinstance(text, str):
        result += text
    return result.strip()

def split_session(messages, gap):
    sessions = []
    new_session = []
    prev_timestamp = None
    for message in messages:
        timestamp = message['timestamp']
        if prev_timestamp is not None:
            diff = timestamp - prev_timestamp
            if diff > gap:
                sessions.append(new_session)
                new_session = []
        prev_timestamp = timestamp
        new_session.append(message)
    if new_session:
        sessions.append(new_session)
    return sessions

def merge_messages(session, gap):
    merged = []
    for message in session:
        if merged and merged[-1]["role"] == message["role"] and message["timestamp"] - merged[-1]["last_timestamp"] <= gap:
            merged[-1]["ids"].append(message["id"])
            merged[-1]["reply_ids"].append(message["reply_to"])
            merged[-1]["text"] += "\n" + message["text"]
        else:
            merged.append(message.copy())
            merged[-1]["ids"] = [message["id"]]
            merged[-1]["reply_ids"] = [message["reply_to"]]
        merged[-1]["last_timestamp"] = message["timestamp"]
    return merged

def build_message_index(messages):
    index = {}
    for message in messages:
        index[message["id"]] = message
    return index

def chronology(messages):
    prev_timestamp = None
    errors = 0
    for message in messages:
        if prev_timestamp is not None:
            diff = message["timestamp"] - prev_timestamp
            if diff < 0:
                errors += 1
        prev_timestamp = message["timestamp"]
    return errors

def censor(text, rules):
    for hook in rules["hooks"]:
        text = re.sub(hook, rules["edit"], text, flags=re.IGNORECASE)
    return text

def category(chat_id, groups):
    if chat_id in groups["family"]:
        return "family"
    elif chat_id in groups["friends"]:
        return "friends"
    else:
        return "default"

