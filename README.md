# CoConnect: because growth starts with a conversation

GenAI service that helps small entrepreneurs find the right freelancer, small agency or local organisation,
entirely through a WhatsApp-style chat. Nothing is shared until **both sides say yes**.

This prototype recreates the WhatsApp conversation in Streamlit. The conversation logic (`agent.py`) is
independent of the UI, so moving to the WhatsApp Business API means connecting a webhook to the same functions.

## Run it
```bash
pip install -r requirements.txt
cp .env.example .env        # add your GEMINI_API_KEY
streamlit run app.py
```
No key? It runs in **offline mock mode** so you can test the flow. If you switch modes, use
"Reset whole demo database" in the sidebar (embeddings from the two modes are not comparable).

## Architecture
```
WhatsApp-style UI (Streamlit) -> agent.py -> gemini_client.py -> Gemini API
                                    |            (understand, extract, embed, explain)
                                    +-> matching.py (cosine similarity + budget/town rules)
                                    +-> db.py (SQLite: helpers, requests, matches, consent state)
```

## Flow
1. User writes in any Indian language (or a mix). Gemini detects language and replies in kind.
2. Gemini extracts structured data (business, need, town, budget) and works out the *real* need.
3. The need is embedded and matched to helper embeddings, with budget and town rules.
4. Each match carries a one-line reason based only on the helper's profile.
5. Entrepreneur taps **Connect**; helper receives an anonymous brief and taps **Agree** or **Reject**.
6. Contacts are shared only after a mutual yes. Reject or 24h silence brings the next match.

## Responsible AI
- Double-yes consent; briefs contain no names, phone numbers or exact location
- Match reasons use only facts in helper profiles (no invented claims)
- Report button, post-project trust level (planned), "Checked" badge from portfolio check (simulated)
- Data kept minimal; no model training

## Demo data
`data/seed_helpers.json` (13 sample helpers) and `data/test_messages.json` (Suresh, Lakshmi, boutique owner).
All names, numbers and links are fictional.
