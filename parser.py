import json

with open('dataset/result.json') as file:
    data = json.load(file)

my_id = data["personal_information"]["user_id"]
from_my_id = "user" + str(my_id)
common = 0
service = 0
my = 0
other = 0
empty = 0
forwarded = 0
full = 0
filtered = {}
blacklist = {777000}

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

def split_session(messages, gap=21600):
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

def merge_messages(session):
    merged = []

    for message in session:
        if merged and merged[-1]["role"] == message["role"]:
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

for chat in data["chats"]["list"]:
    if chat["type"] != "personal_chat":
        continue

    chat_id = chat["id"]

    if chat_id in blacklist:
        continue

    filtered[chat_id] = []

    for message in chat["messages"]:
        if message["type"] == "message":
            common += 1
            if message.get("from_id"):
                if not message.get("forwarded_from"):
                    if message.get("text"):
                        text = normalize(message.get("text"))
                        if not text:
                            continue
                        full += 1
                        new_message = {
                            "id": message["id"], 
                            "role": "assistant" if message["from_id"] == from_my_id else "user", 
                            "text": text, 
                            "timestamp": int(message["date_unixtime"]), 
                            "reply_to": message.get("reply_to_message_id")
                        }
                        filtered[chat_id].append(new_message)
                        if message["from_id"] == from_my_id:
                            my += 1
                        elif message["from_id"] != from_my_id:
                            other += 1
                    else:
                        empty += 1
                else:
                    forwarded += 1
        elif message["type"] == "service":
            service += 1


processed = {}
count = 0
session_count = 0
id_count = 0
replies_found = 0
replies_missing = 0

for chat_id, messages in filtered.items():
    if not messages:
        continue

    sessions = split_session(messages)
    processed[chat_id] = []
    message_index = build_message_index(messages)

    for session in sessions:
        session_count += 1
        merged_session = merge_messages(session)
        for c in merged_session:
            c["reply_context"] = []
            for reply_id in c["reply_ids"]:
                if reply_id is not None:
                    original = message_index.get(reply_id)
                    if original is not None:
                        replies_found += 1
                        c["reply_context"].append(original)
                    else:
                        replies_missing += 1
            id_count += len(c["ids"])
            assert len(c["ids"]) == len(c["reply_ids"])
        count += len(merged_session)
        processed[chat_id].append(merged_session)

assert full == id_count

