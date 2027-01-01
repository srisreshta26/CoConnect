import agent, db
db.init_db()
agent.seed_if_empty()

db.init_db()
hs = db.all_helpers()[:3]
rid = db.create_request("Flow Shop", "+91 90000 00002", {})
db.create_matches(rid, [(h["id"], 0.9 - 0.1 * i, "test") for i, h in enumerate(hs)])
a, b, c = [m["id"] for m in db.matches_for_request(rid)]

# entrepreneur taps Connect on the first two helpers
db.set_entrepreneur_choice(a, "agree")
db.set_entrepreneur_choice(b, "agree")
# first helper agrees, second rejects, third is never contacted
db.set_helper_choice(a, "agree")
db.set_helper_choice(b, "reject")

assert db.reveal_contacts(a) is None, "contacts leaked before choosing"
assert db.choose_helper(rid, b) is False, "chose a helper who rejected"
assert db.choose_helper(rid, c) is False, "chose a helper never contacted"
assert db.choose_helper(rid, a) is True, "could not choose the agreed helper"
assert db.reveal_contacts(a) is not None, "chosen helper should get contacts"
assert db.reveal_contacts(b) is None, "rejected helper got contacts"
assert db.reveal_contacts(c) is None, "uncontacted helper got contacts"
assert all(db.badge_level(h) in ("Basic", "Checked", "Trusted") for h in db.all_helpers(False))
print("ALL CHECKS PASSED")