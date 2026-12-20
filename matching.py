"""Meaning-based matching: embeddings + simple budget/town rules."""
import numpy as np

def cosine(a, b):
    a, b = np.asarray(a, dtype=float), np.asarray(b, dtype=float)
    if a.shape != b.shape or not a.any() or not b.any():
        return 0.0
    return float(a @ b / (np.linalg.norm(a) * np.linalg.norm(b)))

def rank(state, query_embedding, helpers, top_k=5):
    bmax = state.get("budget_max")
    town = (state.get("town") or "").lower()
    scored = []
    for h in helpers:
        # Budget rule: helper's minimum price must fit the entrepreneur's maximum budget
        if bmax and h["price_min"] > bmax * 1.2:
            continue
        score = cosine(query_embedding, h["embedding"])
        if town and town in h["town"].lower():
            score += 0.15                      # local helpers first
        if h.get("trust"):
            score += 0.02 * h["trust"]         # small trust nudge (0-5 scale)
        scored.append((h, score))
    scored.sort(key=lambda x: x[1], reverse=True)
    return scored[:top_k]
