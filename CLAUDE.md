# CLAUDE.md

Working context for AI coding agents in this repo. Keep it accurate: if the code and this file
disagree, fix whichever is wrong in the same change.

## Overview
Daily Brew is a D2C coffee storefront built as one Flask app. It has two parts:

1. **Brew Buddy, cost-optimised.** The support assistant answers the same questions as the starter
   (`baseline.py`) at lower cost. Every claim is backed by measured provider usage, not estimates.
2. **Data-driven commerce pages.** Product pages render entirely from JSON. A config-driven offer
   banner is time-boxed (with timezone offsets) on both server and client.

Around these: a shop with search and category filters, a cart, server-priced cash-on-delivery checkout, and accounts with profiles.

## Stack and constraints
- Python 3.11+, Flask, Jinja, SQLite, vanilla CSS/JS. **No frontend build step, no SPA framework, no ORM.**
  This is deliberate: the app ships as source and runs with `python app.py`.
- LLM access goes through the `openai` SDK against any OpenAI-compatible endpoint (Groq
  `openai/gpt-oss-120b` today). Provider, model and prices are configured in `.env`.

## Commands
```bash
pip install -r requirements.txt && cp .env.example .env
python catalog.py      # validates products/, drinks/ (one file per menu item) and config/offer.json; non-zero exit on error
python run_eval.py     # baseline vs optimised on eval/questions.txt; paid API calls, confirm before running
python app.py          # http://localhost:5000
```

## Architecture
| Area | Files | Notes |
|---|---|---|
| Assistant | `brewbuddy/{llm,kb,retriever,assistant,pricing,report}.py` | Hand-written BM25 over `kb/*.yaml`; the top 3 entries (`TOP_K`) go into the baseline prompt |
| Baseline | `baseline.py` | Reference implementation, frozen apart from `call_llm` |
| Evaluation | `eval/`, `run_eval.py`, `results_*.json` | 15 questions, rubric in `expected.md`, manual scores in `scores.csv` |
| Catalog | `catalog.py`, `products/*.json`, `menu.py`, `drinks/*.json` | Single source for every product page; derived values (discount, rating, star bars) computed here |
| Offer | `config/offer.json`, `catalog.active_offer`, `static/offer.js` | Same time-window logic on server and client |
| Orders | `orders.py` | Re-prices from source data; applies shipping/COD rules (kb-014) and offer eligibility (first order, minimum order) |
| Accounts | `accounts.py`, `data/users.db`, `data/avatars/` | werkzeug password hashes; additive `ALTER TABLE` migration |
| Web | `app.py`, `templates/`, `static/` | `LOGIN_REQUIRED` is the single auth allow-list |

## Invariants
**Assistant**
- The optimisation is **retrieval only**: same model, same prompt, smaller context. This keeps the
  comparison clean, so don't add routing, model tiering or caching.
- Token counts come from the provider's `usage` field. Cost = `(in × in_price + out × out_price) / 1e6 × USD_TO_INR`,
  with prices read from `.env`.
- Results are only reported from a recorded run. Quality is scored against `eval/expected.md` alongside cost.

**Data**
- Content lives in JSON, never in templates. Product facts must match the KB (kb-001/005/006/010/011/017);
  `catalog.py` doesn't check this, so cross-check by hand when editing product copy.
- KB entries kb-001 to kb-005 are given inputs and are read-only.
- Slugs are validated against `catalog.SLUG` before any file access; unknown slugs return 404.
- Offer timestamps are ISO 8601 with an explicit offset (`+05:30`). Server and client logic change together.
  Test any date with `?preview=YYYY-MM-DD`.

**Security**
- The server is the source of truth for prices, discounts and eligibility; client totals are display only.
- Auth: only `LOGIN_REQUIRED` endpoints need a session. Pages redirect via `_safe_next` (open-redirect safe);
  `/api/*` returns 401. Orders and avatars are scoped to their owner.
- Uploads are checked by file signature (JPEG/PNG), capped at 3 MB, and stored under a hashed filename.
- `.env`, `data/users.db` and `data/avatars/` are git-ignored.

**Code**
- Timestamps are ISO strings with `T`; build comparison cutoffs with `isoformat()`, not SQLite `datetime()`.
- Jinja: index keys that share a name with a dict method (`row['items']`, not `row.items`).
- Call `_refresh_session` after any profile change.

## Front-end standards
The UI is held to a production design bar without a framework. Project skills live in `.claude/skills/`
(subagents in `.claude/agents/`). Use them for any template or CSS work:

- **Impeccable** (`/impeccable <command> <target>`, [impeccable.style](https://impeccable.style)).
  `audit` or `critique` before visual changes, `polish` before finishing; `harden` and `adapt` for edge
  cases and screen sizes. It enforces typography scale, spacing rhythm, colour contrast and consistent
  states (hover, focus, disabled, empty, error). On Windows, call `scripts/impeccable.cmd`. The design hook
  is deliberately not installed; run the detector on demand.
- **Emil Kowalski's design-engineering skills** ([emilkowalski/skills](https://github.com/emilkowalski/skills)):
  `emil-design-eng` for interaction polish, `animate` to build motion, `review-animations` to critique it,
  and `animation-performance` for jank. Animations use `transform`/`opacity` only, ease-out curves,
  short UI transitions, interruptible interactions and full `prefers-reduced-motion` support.

House rules:
- The dark café palette lives as CSS custom properties in `:root` in `static/style.css`. Use the variables
  for new styles; inline SVG artwork is the only place with literal colours.
- Scroll reveals go through `static/motion.js` (`data-anim` → `.in`); component motion is CSS. No animation libraries.
- Every animation has a `prefers-reduced-motion` fallback, in CSS and in each script that animates.
- Accessibility: semantic landmarks (`header`, `nav`, `main`, `footer`). Account menu, cart drawer, chat,
  search and dialogs close on Escape. `aria-hidden` goes on decorative duplicates (such as the scrolling offer track).
  New interactive elements need a visible `:focus-visible` style.
- Mobile-first (`min-width` breakpoints); check pages at 375 px and 1440 px.
- Images: public domain (CC0/PDM) only, so no credit line is needed. Photos are resized to about 900 px JPG;
  artwork is SVG or transparent WebP.

## Workflow skills
| Skill | When |
|---|---|
| `/run` | Verify every UI change in the running app, signed out and signed in |
| `/code-review` | Before each submission-ready change |
| `/security-review` | Any change to auth, sessions, uploads, checkout or routing |
| `/simplify` | After a feature lands, to remove duplication without changing behaviour |
| `dataviz` | The cost and quality comparison on `/results` |

## Definition of done
1. `python catalog.py` exits 0.
2. Affected pages verified in the browser (guest and signed in, mobile and desktop).
3. Assistant changes: state whether the eval was re-run; numbers only come from `results_*.json`.
4. This file updated if structure or rules changed.

## Never
- Commit `.env` or keys · edit kb-001 to kb-005 · change `baseline.py` logic
- Add frameworks, ORMs or a build step · put product copy in HTML
- Show internal assignment labels in the UI · report unmeasured numbers
