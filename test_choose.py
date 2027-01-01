import agent, db
db.init_db()
agent.seed_if_empty()

rid = db.create_request("Test Shop", "+91 90000 00000", {})
db.create_matches(rid, [(1, 0.9, "test"), (2, 0.8, "test")])
ms = db.matches_for_request(rid)
a, b = ms[0]["id"], ms[1]["id"]
for m in (a, b):
    db.set_entrepreneur_choice(m, "agree")
    db.set_helper_choice(m, "agree")

print("before choosing:", db.reveal_contacts(a))
print("choose first:", db.choose_helper(rid, a))
print("chosen helper:", db.reveal_contacts(a))
print("other helper:", db.reveal_contacts(b))