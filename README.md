# CoConnect 🌱

**A GenAI-powered platform connecting small entrepreneurs with verified freelancers and local organisations.**

🚀 **[LAUNCH LIVE APP](https://coconnect-jecurvqt5t72a6bd7ytkzs.streamlit.app)**

💻 [GitHub Repository](https://github.com/srisreshta26/CoConnect)

---

## Project Overview

CoConnect helps small entrepreneurs discover suitable freelancers, agencies and local organisations through a multilingual, conversational AI experience.

**Privacy first:** Contact details are shared only after mutual consent and the entrepreneur selects a helper.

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
## Project Overview

CoConnect is a GenAI-powered platform designed to help small entrepreneurs discover suitable freelancers, small agencies and local organisations through a simple conversational interface.

Instead of navigating complicated service marketplaces, entrepreneurs can explain their needs naturally in their preferred Indian language.

### Key Features

- **Multilingual conversations:** Understands Indian languages and mixed-language messages.
- **AI-powered requirement extraction:** Identifies business needs, location and budget.
- **Smart matching:** Recommends helpers based on relevance, budget and location.
- **Privacy-first connections:** Contact details are revealed only after mutual consent and the entrepreneur selects one helper.
- **Helper verification:** Displays verification levels and portfolio information.
- **Match expiry:** Handles unanswered requests through a 24-hour expiry flow.

### Tech Stack

- Python
- Streamlit
- Google Gemini API
- SQLite
- Git and GitHub

### My Contribution

**Role: Frontend & Integration Developer**

- Developed and integrated the Streamlit user interface.
- Built the entrepreneur and helper interaction flows.
- Integrated the single-helper selection and contact privacy workflow.
- Connected frontend actions with backend database functions.
- Tested consent flows, contact visibility and match expiry behaviour.

### Project Links

- **GitHub Repository:** https://github.com/srisreshta26/CoConnect
- **Live Demo:** [Launch CoConnect App](https://coconnect-jecurvqt5t72a6bd7ytkzs.streamlit.app)

### Project Status

Hackathon prototype — actively developed and tested.
## Application Screenshots

### Entrepreneur Interface
![Entrepreneur Dashboard](screenshots/entrepreneur-dashboard.png)

### Helper Interface
![Helper Dashboard](screenshots/helper-dashboard.png)
## Application Screenshots

### Entrepreneur Interface
![Entrepreneur Dashboard](screenshots/entrepreneur-dashboard.png)

### Helper Interface
![Helper Dashboard](screenshots/helper-dashboard.png)
