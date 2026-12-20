import json
import db
import gemini_client as gc

def load(path):
    existing = {h["name"] for h in db.all_helpers(verified_only=False)}
    added = 0
    with open(path, encoding="utf-8") as f:
        for h in json.load(f):
            if h["name"] in existing:
                continue
            text = f"{h['service']}. {h['bio']} Town: {h['town']}. Languages: {', '.join(h['languages'])}."
            db.add_helper(h, gc.embed(text))
            added += 1
    return added

if __name__ == "__main__":
    db.init_db()
    n = load("data/seed_helpers.json") + load("data/extra_helpers.json")
    print(n, "helpers added")
    print("total:", db.helper_count())