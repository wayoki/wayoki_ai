import json
import random

with open("dataset/processed.json") as file:
    processed = json.load(file)

with open("config.json") as file:
    config = json.load(file)

def flatten_sessions(processed):
    result = []
    for chat_id, chat in processed.items():
        for session in chat["sessions"]:
            result.append({"chat_id": chat_id, "category": chat["category"], "session": session})

    return result

sessions = flatten_sessions(processed)

def split_dataset(sessions, config):
    categories = {
        "family": [],
        "friends": [],
        "default": []
    }
    result = {
        "train": [],
        "val": [],
        "test": []
    }
    for session in sessions:
        categories[session["category"]].append(session)

    random.seed(config["seed"])
    for category in categories.values():
        random.shuffle(category)
        size = len(category)
        result["train"].extend(category[:int(size * config["split"]["train"])])
        result["val"].extend(category[int(size * config["split"]["train"]):int(size * (1 - config["split"]["test"]))])
        result["test"].extend(category[int(size * (1 - config["split"]["test"])):])
    return result

def example(sessions, config):
    result = []
    for session in sessions:
        for i, message in enumerate(session["session"]):
            if i == 0 or message["role"] != "assistant":
                continue
            start = max(0, i - config["context"])
            context = session["session"][start:i]
            history = []
            seen = set()
            for contextik in context:
                content = contextik["text"]
                for replies in contextik["reply_context"]:
                    if replies["timestamp"] >= contextik["timestamp"] or replies["id"] in seen:
                        continue
                    content = f"Цитата: {replies['text']}\n{content}"
                    seen.add(replies["id"])
                seen.update(contextik["ids"])
                history.append({"role": contextik["role"], "content": content})

            result.append({"category": session["category"], "context": history, "target": message["text"]})
    return result

splits = split_dataset(sessions, config)

for name, split in splits.items():
    examples = example(split, config)
    print(name, len(examples))
    with open(f"dataset/{name}.jsonl", "w", encoding="utf-8") as file:
        for item in examples:
            file.write(json.dumps(item, ensure_ascii=False) + "\n")
