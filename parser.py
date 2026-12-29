import json
from parser_functions import normalize, split_session, merge_messages, build_message_index, chronology, censor, category

with open("dataset/result.json") as file:
    data = json.load(file)

with open("groups.json") as file:
    groups = json.load(file)

with open("config.json") as file:
    config = json.load(file)

with open("stats.json") as file:
    stats = json.load(file)

with open("censor.json") as file:
    rules = json.load(file)

my_id = data["personal_information"]["user_id"] #int userid
from_my_id = "user" + str(my_id) #str user+id
filtered = {}
processed = {}

for chat in data["chats"]["list"]:
    chat_id = chat["id"]
    if chat["type"] != "personal_chat" or chat_id in groups["blacklist"]:
        continue
    filtered[chat_id] = []
    for message in chat["messages"]:
        if message["type"] == "message":
            stats["total_messages"] += 1
            if message.get("from_id"):
                if not message.get("forwarded_from"):
                    if message.get("text"):
                        text = normalize(message.get("text"))
                        if not text:
                            continue
                        censor_text = censor(text, rules)
                        if censor_text != text:
                            text = censor_text
                            stats["edit"] += 1
                        stats["filtered"] += 1
                        new_message = {
                            "id": message["id"],
                            "role": "assistant" if message["from_id"] == from_my_id else "user",
                            "text": text,
                            "timestamp": int(message["date_unixtime"]),
                            "reply_to": message.get("reply_to_message_id")
                        }
                        filtered[chat_id].append(new_message)
                        if message["from_id"] == from_my_id:
                            stats["my"] += 1
                        else:
                            stats["other"] += 1
                    else:
                        stats["empty"] += 1
                else:
                    stats["forwarded"] += 1
        elif message["type"] == "service":
            stats["service"] += 1

for chat_id, messages in filtered.items():
    if not messages:
        continue
    chat_category = category(chat_id, groups)
    stats["categories"][chat_category]["chats"] += 1
    stats["categories"][chat_category]["messages"] += len(messages)
    stats["errors"] += chronology(messages)
    sessions = split_session(messages, config["session_gap"])
    processed[chat_id] = {
        "category": chat_category,
        "sessions": []
    }
    message_index = build_message_index(messages)
    for session in sessions:
        ids = {message["id"] for message in session}
        stats["total_sessions"] += 1
        stats["categories"][chat_category]["sessions"] += 1 
        merged_session = merge_messages(session, config["merge_gap"])
        for merged in merged_session:
            merged["reply_context"] = []
            assert len(merged["ids"]) == len(merged["reply_ids"])
            for message_id, reply_id in zip(merged["ids"], merged["reply_ids"]):
                if reply_id is not None:
                    now = message_index[message_id]
                    original = message_index.get(reply_id)
                    if original is not None:
                        if now["timestamp"] < original["timestamp"]:
                            stats["leaked"] += 1
                        if reply_id not in ids:
                            stats["cross"] += 1
                        elif reply_id in merged["ids"]:
                            stats["self_reply"] += 1
                        else:
                            merged["reply_context"].append(original)
                        stats["found"] += 1
                    else:
                        stats["missing"] += 1
            stats["processed"] += len(merged["ids"])
        stats["merged"] += len(merged_session)
        processed[chat_id]["sessions"].append(merged_session)

assert stats["filtered"] == stats["processed"]
assert stats["errors"] == 0 and stats["leaked"] == 0

with open("dataset/processed.json", 'w') as file:
    json.dump(processed, file, ensure_ascii=False)

print(json.dumps(stats, indent=4))

