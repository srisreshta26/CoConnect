import json
import streamlit as st
import agent, db, gemini_client as gc

st.set_page_config(page_title="CoConnect", page_icon="🤝", layout="wide")
db.init_db()
agent.seed_if_empty()

# ---------------- session state ----------------
S = st.session_state
S.setdefault("history", [])
S.setdefault("state", agent.new_state())
S.setdefault("request_id", None)
S.setdefault("match_signature", None)
def reset_chat():
    S.history = []
    S.state = agent.new_state()
    S.request_id = None
    S.match_signature = None


def handle_user_text(text, name, phone):
    # Hide previous suggestions immediately while a new message is processed.
    S.request_id = None
    S.match_signature = None

    S.history.append({"role": "user", "text": text})
    reply, S.state = agent.run_turn(S.history, S.state)
    S.history.append({"role": "assistant", "text": reply})

    if S.state.get("ready") and gc.last_error is None:
        signature = tuple(
            S.state.get(key)
            for key in (
                "business_type",
                "real_need",
                "town",
                "budget_min",
                "budget_max",
                "search_text",
            )
        )

        if any(signature):
            S.request_id = agent.start_matching(name, phone, S.state)
            S.match_signature = signature



# ---------------- sidebar ----------------
with st.sidebar:
    st.title("🤝 CoConnect")
    st.caption("Growth starts with a conversation")
    if gc.MOCK:
        st.warning("Offline demo mode (no GEMINI_API_KEY). Add one in .env for real Gemini.")
    else:
        if gc.last_error:
            st.error("Gemini connection failed. Please retry your message.")
        else:
            st.success(f"Gemini configured: {gc.CHAT_MODEL}")
    st.subheader("Entrepreneur")
    ent_name = st.text_input("Name", "Suresh")
    ent_phone = st.text_input("Phone (shared only after a double yes)", "+91 90000 22001")

    if st.button("↺ New conversation"):
        reset_chat(); st.rerun()
    if st.button("⚠ Reset whole demo database"):
        db.reset_db(); agent.seed_if_empty(); reset_chat(); st.rerun()

tab_ent, tab_helper, tab_hood = st.tabs(["🧑‍🍳 Entrepreneur (WhatsApp)", "🛠️ Helper (WhatsApp)", "🔍 Under the hood"])

# ---------------- entrepreneur tab ----------------
with tab_ent:
    if not S.history:
        st.info("Say hello in any Indian language, or mixed with English. Try: *Naanu ond app beku, customers repair status nodbekku.*")
    for m in S.history:
        with st.chat_message("user" if m["role"] == "user" else "assistant", avatar=None if m["role"] == "user" else "🤝"):
            st.write(m["text"])
    text = st.chat_input("Type a message…")
    if text:
        handle_user_text(text, ent_name, ent_phone)
        st.rerun()

    if S.state.get("real_need") and S.state.get("ready"):
        st.success(f"💡 What we think you really need: {S.state['real_need']}")


    if S.request_id:
        # Expire unanswered requests after 24 hours
        db.expire_stale_matches()

        all_matches = db.matches_for_request(S.request_id)

        # Check whether one helper has already been selected
        chosen_match_id = next(
            (m["id"] for m in all_matches if db.reveal_contacts(m["id"])),
            None
        )

        st.subheader("Suggested helpers")

        for m in db.visible_matches(S.request_id):
            with st.container(border=True):
                badge = "✅ Checked" if m["verified"] else "⏳ Not yet checked"

                st.markdown(
                    f"**{m['helper_name']}** · {badge} · "
                    f"₹{m['price_min']:,}-{m['price_max']:,} · {m['town']}"
                )
                st.write(m["reason"])

                unlocked = db.contacts_unlocked(m)
                contact_info = db.reveal_contacts(m["id"])

                if m["helper_status"] == "reject":
                    st.error("They can't take this on. Here is the next suggestion below.")

                elif m["helper_status"] == "expired":
                    st.warning("No reply in 24 hours. Moving on to the next match.")

                elif contact_info:
                    st.success(
                        f"🤝 Selected helper: {contact_info['helper_name']} · "
                        f"Phone: {contact_info['helper_phone']}"
                    )

                    if st.button("🚩 Report a problem", key=f"rep{m['id']}"):
                        db.report(m["id"])
                        st.toast("Reported. Thank you.")

                elif unlocked:
                    st.success("Both sides agreed!")

                    if chosen_match_id is None:
                        if st.button("Choose this helper", key=f"choose{m['id']}", type="primary"):
                            if db.choose_helper(S.request_id, m["id"]):
                                st.toast("Helper selected!")
                            else:
                                st.error("Could not select this helper.")
                            st.rerun()
                    else:
                        st.info("Another helper has already been selected.")

                elif m["ent_status"] == "agree":
                    st.info("Waiting for their answer… (details stay private until both say yes)")

                    c1, c2 = st.columns(2)

                    if c1.button("Withdraw", key=f"wd{m['id']}"):
                        db.set_entrepreneur_choice(m["id"], "none")
                        st.rerun()

                    if c2.button("⏱ Demo: simulate 24h no reply", key=f"to{m['id']}"):
                        db.set_helper_choice(m["id"], "expired")
                        st.rerun()

                else:
                    if st.button("Connect", key=f"cn{m['id']}", type="primary"):
                        db.set_entrepreneur_choice(m["id"], "agree")
                        st.rerun()

# ---------------- helper tab ----------------
with tab_helper:
    helpers = db.all_helpers(verified_only=False)
    names = {h["id"]: h["name"] for h in helpers}
    default = next((h["id"] for h in helpers if h["name"].startswith("Divya")), helpers[0]["id"])
    hid = st.selectbox("Log in as helper", list(names), index=list(names).index(default), format_func=names.get)
    st.subheader("Incoming requests")
    inbox = db.helper_inbox(hid)
    if not inbox:
        st.caption("No requests yet. Tap Connect on this helper in the Entrepreneur tab.")
    for m in inbox:
        with st.container(border=True):
            st.write(f"📩 {agent.helper_brief(m['req_state'])}")
            st.caption("No contact details are included in this brief.")
            if m["helper_status"] == "none":
                c1, c2 = st.columns(2)
                if c1.button("Agree", key=f"ag{m['id']}", type="primary"):
                    db.set_helper_choice(m["id"], "agree"); st.rerun()
                if c2.button("Reject", key=f"rj{m['id']}"):
                    db.set_helper_choice(m["id"], "reject"); st.rerun()
            else:
                st.write(f"Your answer: **{m['helper_status']}**")
                if m["helper_status"] in ("agree", "reject") and st.button("Change my mind", key=f"ch{m['id']}"):
                    db.set_helper_choice(m["id"], "reject" if m["helper_status"] == "agree" else "agree"); st.rerun()
                contacts = db.reveal_contacts(m["id"])

                if contacts:
                    st.success(
                        f"Contacts shared. {contacts['entrepreneur_name']}: "
                        f"{contacts['entrepreneur_phone']}"
                    )

    with st.expander("➕ Register as a helper (one time)"):
        with st.form("reg"):
            n = st.text_input("Name"); svc = st.text_input("What do you offer?")
            town = st.text_input("Town"); langs = st.text_input("Languages (comma separated)", "English, Kannada")
            c1, c2 = st.columns(2)
            pmin = c1.number_input("Price from (₹)", 0, 1000000, 5000, 500)
            pmax = c2.number_input("Price to (₹)", 0, 1000000, 25000, 500)
            bio = st.text_area("Short bio"); link = st.text_input("GitHub / portfolio link")
            phone = st.text_input("Phone")
            if st.form_submit_button("Register") and n and svc and town:
                agent.register_helper(dict(name=n, service=svc, category="other", town=town, price_min=pmin,
                                           price_max=pmax, languages=langs, bio=bio, portfolio=link, phone=phone, trust=3))
                st.success("Registered. A link triggers the simulated portfolio check (Checked badge)."); st.rerun()

# ---------------- under the hood ----------------
with tab_hood:
    st.subheader("What Gemini understood (structured extraction)")
    st.json(S.state)
    if S.request_id:
        st.subheader("Ranked matches (embedding similarity + rules)")
        st.dataframe([{"helper": m["helper_name"], "score": round(m["score"], 3), "entrepreneur_choice": m["ent_status"],
                       "helper_choice": m["helper_status"]} for m in db.matches_for_request(S.request_id)])
    st.caption(f"Mode: {'offline mock' if gc.MOCK else 'Gemini ' + gc.CHAT_MODEL}  ·  Embeddings: {'hash mock' if gc.MOCK else gc.EMBED_MODEL}")
