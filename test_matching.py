from matching import rank

state = {
    "budget_max": 15000,
    "town": "Bengaluru"
}

query_embedding = [0.8, 0.6]

helpers = [
    {
        "name": "Freelancer A",
        "embedding": [0.8, 0.6],
        "price_min": 12000,
        "town": "Bengaluru",
        "trust": 5
    }
]

results = rank(state, query_embedding, helpers)

for helper, score in results:
    print(helper["name"], round(score, 2))
