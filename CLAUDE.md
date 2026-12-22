# Build prompt: rebooking suggestion service

Goal: for each cancelled booking, suggest one new flight (or split) that an agent can confirm.
Stack: FastAPI, Supabase (Postgres), OpenRouter. No UI.

Rules of the design
1. Code decides what is allowed (`app/rules.py`, waiver clauses 2.1-4.4). The model only picks among those options.
2. A party of 4 with 3 adjacent seats is never "together". Offer 3+1 or a split, list the violation, require consent.
3. Suggestions hold no seats. Only `confirm_rebooking` changes inventory, atomically.
4. If the model fails or returns an unknown id, use the top rules-ranked option.
5. Never send passenger names to the model. Never commit `.env` or passenger data.
6. Unknown facts (connection times, adult per split group) become flags, not guesses.

Done when: `pytest` passes, `scripts/check_keys.py` prints 200 twice, and BKG-10011 returns a flagged 3+1 option.
