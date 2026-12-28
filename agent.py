"""Conversation + matching logic. Independent of the UI: a WhatsApp Business API webhook
can call the same functions, so moving off Streamlit is a connection step, not a rebuild."""
import json
import db, gemini_client as gc, matching

def new_state():
    s = {k: None for k in gc.STATE_KEYS}
    s["ready"] = False
    return s

def run_turn(history, state):
    out = gc.analyze(history, state)

    # Never merge incomplete or failed AI extraction into the saved state.
    if out.get("_source") == "api_error":
        merged = dict(state)
        merged["ready"] = False
        return out.get("reply", "Please try again."), merged

    merged = dict(state)
    for k in gc.STATE_KEYS + ["ready"]:
        if k in out:
            merged[k] = out[k]

    return out.get("reply", ""), merged

def start_matching(name, phone, state, top_k=5):
    request_id = db.create_request(name, phone, state)
    query = state.get("search_text") or state.get("real_need") or state.get("stated_request") or ""

    ranked = matching.rank(
        state,
        gc.embed(query),
        db.all_helpers(),
        top_k
    )

    results = []

    for helper, score in ranked:
        reason = (
            f"{helper['service']} in {helper['town']}, "
            f"within ₹{helper['price_min']:,}-₹{helper['price_max']:,}, "
            f"speaks {helper['languages']}."
        )
        results.append((helper["id"], score, reason))

    db.create_matches(request_id, results)
    return request_id

def helper_brief(request_state):
    return request_state.get("helper_brief") or "A small business owner needs help."

def seed_if_empty():
    if db.helper_count():
        return
    with open("data/seed_helpers.json", encoding="utf-8") as f:
        for h in json.load(f):
            text = f"{h['service']}. {h['bio']} Town: {h['town']}. Languages: {', '.join(h['languages'])}."
            db.add_helper(h, gc.embed(text))

def register_helper(h):
    """Simulated registration: a portfolio link triggers the 'Checked' badge (real check = future work)."""
    h["verified"] = 1 if str(h.get("portfolio", "")).startswith("http") else 0
    text = f"{h['service']}. {h['bio']} Town: {h['town']}. Languages: {h['languages']}."
    return db.add_helper(h, gc.embed(text))
