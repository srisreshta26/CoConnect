# Database and consent (Person B)

## What it stores
- **helpers:** name, service, category, town, price range, languages, bio, portfolio, phone, verified, trust score and the embedding of the bio.
- **requests:** each entrepreneur's request and its state.
- **matches:** each helper shown to an entrepreneur, with both sides' answers (`ent_status`, `helper_status`) and whether the helper was chosen.

## Sample data
- `data/seed_helpers.json` and `data/extra_helpers.json` hold 33 fictional helpers. No real people's data is used.
- Run `python seed_extra.py` to load them. It skips helpers already in the database, so running it twice is safe.

## Trust badges
`badge_level(h)` gives each helper a level:
- **Basic:** not verified.
- **Checked:** verified (portfolio link provided).
- **Trusted:** verified and trust score 4.5 or more.

Real document verification is future scope.

## Privacy rule: double yes
1. The entrepreneur taps Connect. The helper receives a brief with no contact details.
2. The helper taps Agree or Reject.
3. The entrepreneur compares the helpers who agreed and calls `choose_helper()`.
4. Only then does `reveal_contacts()` return phone numbers, and only for the chosen helper.

## No reply in 24 hours
`expire_stale_matches()` marks a helper as expired if they have not replied in 24 hours. The app then shows the next match.

## Tests
- `python test_choose.py`
- `python test_expiry.py`
- `python test_flow.py` (full consent flow, prints `ALL CHECKS PASSED`)