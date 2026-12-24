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
    },
    {
        "name": "Freelancer B",
        "embedding": [0.0, 1.0],
        "price_min": 10000,
        "town": "Bengaluru",
        "trust": 5
    },
    {
        "name": "Freelancer C",
        "embedding": [0.8, 0.6],
        "price_min": 25000,
        "town": "Bengaluru",
        "trust": 5
    }
]

results = rank(state, query_embedding, helpers)

for helper, score in results:
    print(helper["name"], round(score, 2))
