
"""Meaning-based matching: embeddings + budget and location rules."""
import numpy as np


# Known locality-to-city relationships.
# Add more verified mappings as the helper database grows.
LOCALITY_TO_CITY = {
    "marathahalli": "bengaluru",
}


def cosine(a, b):
    a = np.asarray(a, dtype=float)
    b = np.asarray(b, dtype=float)

    if a.shape != b.shape or not a.any() or not b.any():
        return 0.0

    return float(a @ b / (np.linalg.norm(a) * np.linalg.norm(b)))


def rank(state, query_embedding, helpers, top_k=5):
    bmax = state.get("budget_max")
    town = (state.get("town") or "").strip().lower()
    requested_city = LOCALITY_TO_CITY.get(town, town)

    scored = []

    for h in helpers:
        price_min = h.get("price_min") or 0

        # Exclude helpers whose minimum price exceeds the budget.
        if bmax is not None and price_min > bmax:
            continue

        score = cosine(query_embedding, h["embedding"])

        helper_town = (h.get("town") or "").strip().lower()

        # Exact town match gets a small bonus.
        if town and helper_town == town:
            score += 0.12

        # Recognised locality-to-city match gets a smaller bonus.
        elif requested_city and helper_town == requested_city:
            score += 0.08

        # Small trust bonus.
        if h.get("trust"):
            score += 0.01 * h["trust"]

        scored.append((h, score))

    scored.sort(key=lambda item: item[1], reverse=True)

    return scored[:top_k]
