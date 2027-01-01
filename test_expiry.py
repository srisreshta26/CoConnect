import agent, db
db.init_db()
agent.seed_if_empty()

rid = db.create_request("Expiry Shop", "+91 90000 00001", {})
db.create_matches(rid, [(1, 0.9, "t"), (2, 0.8, "t"), (3, 0.7, "t"), (4, 0.6, "t")])
ms = db.matches_for_request(rid)
db.set_entrepreneur_choice(ms[0]["id"], "agree")

print("after 24h rule, brand new request:", db.expire_stale_matches(24))
print("pretend 24 hours passed:", db.expire_stale_matches(0))
print("first helper status:", db.matches_for_request(rid)[0]["helper_status"])
print("matches shown now:", len(db.visible_matches(rid)))