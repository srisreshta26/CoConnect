"""All Gemini calls live here. Falls back to an offline mock if no API key (or on API error),
so the demo never breaks. Set GEMINI_API_KEY in .env for the real thing."""
import hashlib, json, math, os, re
from dotenv import load_dotenv

load_dotenv()
API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
CHAT_MODEL = os.getenv("GEMINI_CHAT_MODEL", "gemini-2.5-flash")
EMBED_MODEL = os.getenv("GEMINI_EMBED_MODEL", "gemini-embedding-001")
MOCK = not API_KEY
last_error = None

if not MOCK:
    from google import genai
    from google.genai import types
    _client = genai.Client(api_key=API_KEY)

STATE_KEYS = ["language", "business_type", "need_category", "stated_request", "real_need",
              "town", "budget_min", "budget_max", "search_text", "helper_brief"]
CATEGORIES = ["marketing", "design", "photography", "video", "technical", "content", "finance", "other"]

ANALYZE_PROMPT = f"""You are CoConnect, a friendly WhatsApp assistant that helps small entrepreneurs in India
find the right freelancer, small agency or local organisation. You talk like a helpful neighbour, not a form.

You get the chat so far and the state collected so far. Return ONLY JSON with these keys:
- language: the user's language, e.g. "Kannada", "Hindi-English mix"
- reply: your next WhatsApp message, in the SAME language/mix the user writes in (use the user's script).
  Max 2 short sentences. If something is still missing, ask exactly ONE gentle question for the most
  important missing item (what they need, then town, then budget in rupees). No lists, no forms.
- business_type: e.g. "repair shop", "bakery" (null if unknown)
- need_category: one of {CATEGORIES}
- stated_request: what they literally asked for
- real_need: what they most likely actually need, in plain words. Read between the lines: if the stated
  request is bigger or costlier than their budget/business needs, say the simpler real need.
- town, budget_min, budget_max (integers in INR, null if unknown)
- ready: true only when you know the need, town and a budget
- search_text: an English description of the ideal helper (skills, business context) for semantic search
- helper_brief: a 1-2 sentence anonymous brief for the helper: business type, need, budget, language.
  NO names, phone numbers or exact location (use the region only).
When ready is true, your reply must tell the user the real need in simple words (e.g. "You may not need a
full app. A simple tracking page with WhatsApp updates fits your budget.") and say you are finding people.
Keep values from the previous state unless the user changed them."""

# ------------------------------------------------------------------ analyze
def analyze(history, prior_state):
    """Analyse a conversation without silently pretending an API failure succeeded."""
    global last_error
    last_error = None

    if MOCK:
        result = _mock_analyze(history, prior_state)
        result["_source"] = "offline_mock"
        return result

    try:
        convo = "\n".join(
            f"{'User' if m['role'] == 'user' else 'CoConnect'}: {m['text']}"
            for m in history
        )
        prompt = (
            f"Previous state: {json.dumps(prior_state, ensure_ascii=False)}"
            f"\n\nChat:\n{convo}"
        )

        resp = _client.models.generate_content(
            model=CHAT_MODEL,
            contents=prompt,
            config=types.GenerateContentConfig(
                system_instruction=ANALYZE_PROMPT,
                response_mime_type="application/json",
                temperature=0.3
            )
        )

        raw = (resp.text or "").strip()
        raw = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw).strip()
        data = json.loads(raw)

        if not isinstance(data, dict):
            raise ValueError("Gemini returned an invalid response.")

        result = dict(prior_state or {})

        for key in STATE_KEYS:
            value = data.get(key)
            if key in ("budget_min", "budget_max"):
                if value is not None:
                    value = int(value)
                    if value < 0:
                        raise ValueError("Invalid negative budget.")
            elif value is not None and not isinstance(value, str):
                raise ValueError(f"Invalid value for {key}.")
            result[key] = value

        result["reply"] = data.get("reply")
        if not isinstance(result["reply"], str) or not result["reply"].strip():
            raise ValueError("Gemini did not provide a valid reply.")

        # A model's ready flag alone is not enough to start matching.
        result["ready"] = (
            data.get("ready") is True
            and bool(result.get("real_need"))
            and bool(result.get("town"))
            and result.get("budget_max") is not None
        )
        result["_source"] = "live_gemini"
        return result

    except Exception as e:
        last_error = repr(e)
        return {
            **(prior_state or {}),
            "reply": "I'm having trouble connecting right now. Please try sending that message again in a moment.",
            "ready": False,
            "_source": "api_error"
        }

# ------------------------------------------------------------------ embeddings
def embed(text):
    global last_error
    if not MOCK:
        try:
            r = _client.models.embed_content(model=EMBED_MODEL, contents=text)
            return list(r.embeddings[0].values)
        except Exception as e:
            last_error = repr(e)
    return _hash_embed(text)

def explain_matches(state, helpers):
    """One call -> one plain-language reason per helper, using ONLY facts in their profile."""
    global last_error
    if not MOCK:
        try:
            profiles = [{"i": i, "name": h["name"], "service": h["service"], "town": h["town"],
                         "price": f"{h['price_min']}-{h['price_max']}", "languages": h["languages"],
                         "bio": h["bio"]} for i, h in enumerate(helpers)]
            prompt = (f"Entrepreneur need: {state.get('real_need')}. Business: {state.get('business_type')}. "
                      f"Town: {state.get('town')}. Budget: {state.get('budget_min')}-{state.get('budget_max')} INR. "
                      f"Language: {state.get('language')}.\nHelpers: {json.dumps(profiles, ensure_ascii=False)}\n"
                      "For each helper write ONE sentence (max 22 words) saying why they fit, in simple English. "
                      "Use only facts in the profile; never invent anything. "
                      'Return JSON: {"reasons": ["...", ...]} in the same order.')
            resp = _client.models.generate_content(
                model=CHAT_MODEL, contents=prompt,
                config=types.GenerateContentConfig(response_mime_type="application/json", temperature=0.2))
            reasons = json.loads(resp.text)["reasons"]
            if len(reasons) == len(helpers):
                return reasons
        except Exception as e:
            last_error = repr(e)
    return [_template_reason(state, h) for h in helpers]

def _template_reason(state, h):
    return (f"{h['service']} in {h['town']}, within ₹{h['price_min']:,}-{h['price_max']:,}, "
            f"speaks {h['languages']}.")

# ------------------------------------------------------------------ offline mock
_TOWNS = ["Hubballi", "Dharwad", "Belagavi", "Mysuru", "Bengaluru", "Mangaluru", "Chennai"]
_CAT_WORDS = {
    "technical": ["app", "website", "software", "tracking", "billing", "status", "ವೆಬ್", "ಆಪ್"],
    "marketing": ["instagram", "promotion", "promote", "customers", "reach", "ads", "ಪ್ರಚಾರ", "ಇನ್ಸ್ಟಾ"],
    "photography": ["photo", "ಫೋಟೋ"],
    "design": ["logo", "poster", "packaging", "design"],
    "video": ["reel", "video"],
}

def _detect_language(t):
    if re.search(r"[\u0C80-\u0CFF]", t): return "Kannada"
    if re.search(r"[\u0900-\u097F]", t): return "Hindi"
    if re.search(r"[\u0B80-\u0BFF]", t): return "Tamil"
    if re.search(r"[\u0C00-\u0C7F]", t): return "Telugu"
    low = t.lower()
    if any(w in low for w in ["naanu", "beku", "nanna", "nodbekku", "illa "]): return "Kannada-English mix"
    if any(w in low for w in ["mera", "chahiye", "nahi", "mujhe", "hai "]): return "Hindi-English mix"
    return "English"

def _mock_analyze(history, prior):
    user_messages = [m["text"].strip() for m in history if m["role"] == "user"]
    text = " ".join(user_messages)
    low = text.lower()
    out = dict(prior or {})
    out["language"] = _detect_language(history[0]["text"]) if history else "English"
    out["stated_request"] = out.get("stated_request") or history[0]["text"]
    for cat, words in _CAT_WORDS.items():
        if any(w in low or w in text for w in words):
            out["need_category"] = cat; break
    out["need_category"] = out.get("need_category") or "other"
    last_assistant = next(
        (m["text"] for m in reversed(history) if m["role"] == "assistant"),
        ""
    )

    if user_messages and "which town" in last_assistant.lower():
        candidate = user_messages[-1].strip()
        aliases = {
            "huballi": "Hubballi",
            "hubli": "Hubballi",
            "munnekolala": "Munnekollal",
        }
        if candidate and len(candidate) <= 80:
            out["town"] = aliases.get(candidate.lower(), candidate.title())
    else:
        for t in _TOWNS:
            if t.lower() in low:
                out["town"] = t
    if "repair" in low: out["business_type"] = "repair shop"
    elif "bakery" in low or "ಬೇಕರಿ" in text: out["business_type"] = "bakery"
    elif "boutique" in low: out["business_type"] = "boutique"
    nums = [int(n.replace(",", "")) for n in re.findall(r"\d[\d,]{2,}", text)]
    if len(nums) >= 2: out["budget_min"], out["budget_max"] = min(nums), max(nums)
    elif nums: out["budget_min"], out["budget_max"] = 0, nums[0]
    bmax = out.get("budget_max")
    if out["need_category"] == "technical" and re.search(r"\bapp\b|ಆಪ್", text, re.I) and bmax and bmax <= 20000:
        out["real_need"] = "A simple job-tracking page where customers get repair status on WhatsApp (a full app is too costly)"
    else:
        out["real_need"] = out.get("real_need") or f"Help with {out['need_category']}: {out['stated_request']}"
    out["ready"] = bool(out.get("town") and bmax and out["need_category"] != "other")
    if not out["need_category"] or out["need_category"] == "other":
        out["reply"] = "Tell me a little more: what are you finding hard in your business right now?"
    elif not out.get("town"):
        out["reply"] = "Got it! Which town is your business in?"
    elif not bmax:
        out["reply"] = "Thanks. Roughly what budget do you have for this, in rupees?"
    else:
        out["reply"] = ("You may not need a full app. A simple tracking page with WhatsApp updates fits your budget. "
                        "Finding people for you now..." if "tracking" in out["real_need"]
                        else "Understood. Let me find people who can help.")
    out["search_text"] = f"{out.get('business_type') or 'small business'} {out['real_need']} {out['need_category']}"
    out["helper_brief"] = (f"A {out.get('business_type') or 'small business'} owner near {out.get('town') or 'your area'} "
                           f"needs: {out['real_need']}. Budget ₹{out.get('budget_min') or 0:,}-{bmax or 0:,}. "
                           f"Language: {out['language']}.")
    return out

def _hash_embed(text, dim=256):
    vec = [0.0] * dim
    for tok in re.findall(r"[a-z0-9\u0900-\u0DFF]+", text.lower()):
        for t in {tok, tok[:5]}:
            vec[int(hashlib.md5(t.encode()).hexdigest(), 16) % dim] += 1.0
    n = math.sqrt(sum(v * v for v in vec)) or 1.0
    return [v / n for v in vec]
