# Daily Brew

A D2C coffee storefront with a support assistant, built as one Flask app.

- **Part B, Brew Buddy:** the starter assistant sends the whole knowledge base to a big model on every question.
  "Mine" sends only the 3 most relevant entries, chosen by a hand-written BM25 retriever. **~66% cheaper, 14/15 good answers**,
  measured from provider usage.
- **Part A, product pages from data:** one template renders every product from JSON, and a config file drives an
  offer banner that switches itself on and off at the right time (server and browser).

No build step, no frontend framework. Python 3.11+, Flask, SQLite, vanilla JS.

---

## Run it in under 5 minutes

```bash
pip install -r requirements.txt
cp .env.example .env        # add LLM_API_KEY (any OpenAI-compatible provider; Groq's free tier works)
python catalog.py           # validates product files, drink files and the offer config
python app.py               # http://localhost:5000
```

- Browsing, cart and chat work as a guest. Sign-in is only asked for at checkout and on the profile page.
- The shop pages work **without** an API key. Brew Buddy (the chat button, bottom-right on every page) needs one.

**Reproduce the Brew Buddy numbers** (about 30 API calls, a few paise):

```bash
python run_eval.py          # writes results_baseline.json and results_mine.json
                            # then score each answer Y/N in eval/scores.csv against eval/expected.md
python -m brewbuddy.report  # prints the results table below
```

---

## Part B: making Brew Buddy cheaper

### Approach: retrieval only
Almost all of the baseline's input tokens are KB text that has nothing to do with the question, and input is what each
question mostly pays for. So "Mine" (`brewbuddy/assistant.py`) changes **one thing**: it retrieves the top 3 of 20 KB
entries and sends only those. Same model, same prompt, same settings as the baseline, so the whole saving comes from retrieval.

**How the retriever ranks** (`brewbuddy/retriever.py`, BM25):
1. Tokenise the question, drop stopwords, apply light stemming.
2. Map synonyms, including Hinglish (`refrigerated → fridge`, `din → day`, `chalega → last`).
3. Score each entry by term frequency × rarity (*pregnancy* outweighs *coffee*), normalised for entry length.
4. Send the top 3. If nothing matches, the model gets an empty KB and, as the prompt tells it, says it isn't sure and offers support.

**Why BM25, not embeddings:** with 20 short entries it needs no extra API calls, model downloads or vector store, and every
ranking can be explained by hand.

### Results

| Version | Avg input tokens | Avg output tokens | Cost per 1,000 questions (₹) | Avg latency (s) | Good answers (of 15) |
|---|---|---|---|---|---|
| Baseline | 1184 | 73 | 37.64 | 4.62 | 15 |
| **Mine** | **265** | 91 | **12.92** | **0.67** | 14 |

One run each of the 15 questions: baseline on 2026-12-03, Mine on 2026-12-05. Table from `python -m brewbuddy.report`.

- **Input tokens −78%** (1184 → 265), **cost −66%** (₹37.64 → ₹12.92 per 1,000 questions).
- **Output tokens went up** (73 → 91). Retrieval doesn't control answer length; one Hindi how-to answer alone used 326.
- **The one miss is Q10** (angry *"coffee hasn't come"*). BM25 didn't rank kb-004 (order hand-off) in the top 3, so the bot
  apologised and offered support but didn't ask for the order number. That's retrieval's core risk: if the right entry isn't
  retrieved, the model can't use it.
- **Latency is rough.** Single runs on different days, and the baseline varied from 0.35 to 10.8 s per question. The cause wasn't measured.

### How the numbers were measured
- **Tokens** come from the provider's `usage` field, never estimated.
- **Cost** (`brewbuddy/pricing.py`):
  ```
  cost per question (₹) = (input_tokens × input_price + output_tokens × output_price) / 1,000,000 × USD_TO_INR
  cost per 1,000 questions = average cost per question × 1,000
  ```
  Both versions use `openai/gpt-oss-120b` on Groq at $0.33 in / $0.71 out per 1M tokens (console.groq.com/docs/models, checked
  2026-12-03), with 1 USD = ₹85. It runs with `reasoning_effort=low`; hidden reasoning tokens are billed as output and are
  included in `completion_tokens`, so they're in the cost. (Groq retired the Llama 3.x models this project started with.)
- **Latency:** for Mine it's the whole pipeline (retrieval + LLM); for the baseline it's the LLM call, as in the starter code.
- **Quality** was scored Y/N by hand against `eval/expected.md`, with a reason per question in `eval/scores.csv`.

### Test set and knowledge base
- **15 questions** (`eval/questions.txt`): 6 normal, 2 medical (pregnancy; heart condition + BP medicine), 1 off-topic (IPL),
  1 angry customer, 2 Hinglish, 1 not answerable from the KB (a café in Bangalore), 2 order-related.
- **20 KB entries** (`kb/*.yaml`): the 5 given, plus storage, brewing, grind size, instant coffee, ingredients, cancellation,
  returns, shipping fees, payments, decaf, products, subscription and offers.

---

## Part A: product pages from data + offer banner

| URL | What it shows |
|---|---|
| `/shop` | Every product and café drink in one grid, with search (typo-tolerant, `?q=`) and category chips (`?cat=`) |
| `/product/classic-cold-brew` | Classic Cold Brew, 200 ml × 6: ₹540, MRP ₹600 |
| `/product/hazelnut-cold-brew` | A second product from a second JSON file, rendered by the **same template** |

**Content is data.** `templates/product.html` contains no product text. Everything comes from `products/<slug>.json`: name, pack,
price, MRP, photo, benefits, ingredients, facts, serving, FAQs and reviews.

- **Validated, not trusted.** `catalog.py` rejects a missing field, a slug that doesn't match its file name, an MRP below the price,
  or a rating outside 1–5, instead of rendering half a page.
- **Derived values are computed, never typed in:** the discount (10% off, save ₹60), the average rating (4.8) and the star bars.
  So the JSON can't contradict itself.
- **Optional fields degrade cleanly.** Hazelnut has `"mrp": null`, so the template drops the MRP line and the discount badge.
- **Facts match the KB** (kb-001/005/006/010/011/017), so the product page and Brew Buddy never disagree.
- The same template also renders all 14 café drinks (`menu.py` + `drinks/<id>.json`).

### Offer banner (`config/offer.json`)
```json
{ "enabled": true, "headline": "Flat 15% off your first order", "code": "BREW15", "percent_off": 15, "min_order": 499,
  "start": "2026-12-01T00:00:00+05:30", "end": "2026-12-31T23:59:59+05:30", "products": ["*"] }
```
- **Server:** rendered only while `start ≤ now ≤ end`. Dates carry their UTC offset, so there's no time-zone guesswork.
- **Browser:** `static/offer.js` re-checks the same window and removes the banner at the end time, so a tab left open overnight
  doesn't show an expired offer. Tested by setting the clock to 23:59:50 on 31 Dec: the banner removed itself 10 s later, without a reload.
- **Preview any day** with `?preview=YYYY-MM-DD`. Checked: 30 Nov hidden, 31 Dec shown, 1 Jan hidden.
- `"products"` scopes the offer to some slugs; `"enabled": false` is a kill switch.
- The product page shows the price with the code applied (₹459), only when the price meets `min_order`.

**Mobile-first:** written for phones first and widened at 640 px and 900 px. Checked at 320, 375, 768 and 1440 px, with no sideways scrolling.

### Releasing this safely on a live store
1. **Preview:** check content on staging, and use `?preview=<date>` to see the banner on its first and last day.
2. **Test:** run `python catalog.py` in CI. A broken product file or offer config fails the build before customers see it.
3. **Release:** content is data, so a release is a reviewed JSON change, not a code deploy. Ship outside peak hours.
4. **Undo:** revert the JSON commit. For the banner alone, `"enabled": false` hides it on the next page load.

---

## The rest of the store
- **Cart** in localStorage, with a slide-in drawer.
- **Checkout:** cash on delivery. `orders.py` re-prices everything on the server and ignores browser prices. It applies the KB
  rules (free shipping over ₹499, else ₹49; ₹30 COD fee; BREW15 = 15% off a first order of ₹499+). Online payment isn't connected.
- **Accounts:** sign-up with any valid email (format-checked, not verified), werkzeug password hashes, and a profile with photo
  crop/upload (file-signature checked, 3 MB cap, served only to its owner), phone and one delivery address.
- **Security basics:** `next=` redirects are validated, orders and avatars are owner-scoped, slugs are regex-checked before any
  file access, and secrets live in `.env` (git-ignored).
- **UI:** dark café theme with scroll and entrance animations. All motion turns off under `prefers-reduced-motion`.
  Photos are public domain (CC0/PDM) or Daily Brew's own.

---

## What I'd do next with another week
1. **Fix the Q10 miss without losing attribution:** add an order-intent check as a *separate, measured* step and report its
   saving and quality on its own.
2. **Add the other cost methods one at a time** (order hand-off with no LLM call, small model for simple questions, caching
   with a TTL) and measure each separately against the same eval.
3. **A bigger eval:** 50+ questions with more Hinglish, typos and multi-intent messages, several runs per version for stable
   latency, and an LLM-as-judge next to the manual scores, with disagreements noted.
4. **Production hardening:** CSRF tokens, login rate limiting, unit tests for `catalog.py` and `orders.py`, and `debug=False` from config.
5. **Commerce:** product image galleries, stock and out-of-stock states, and real online payment with the offer applied at payment.

---

## Repo map
```
app.py                Flask routes; LOGIN_REQUIRED is the auth allow-list
baseline.py           starter assistant (only call_llm filled in)
brewbuddy/            llm client, BM25 retriever, "Mine" pipeline, pricing, report
kb/                   20 knowledge-base entries (YAML)
eval/                 questions, expected answers, manual scores
run_eval.py           runs both versions, writes results_*.json
catalog.py            loads + validates products, drinks and the offer (python catalog.py)
products/ drinks/     one JSON file per product / café drink
config/offer.json     offer banner config
orders.py accounts.py server-side pricing, orders, accounts
templates/ static/    Jinja templates, plain CSS/JS
.claude/              project skills (Impeccable, Emil Kowalski's design-engineering skills)
CLAUDE.md AI_NOTES.md ai-logs/
```
