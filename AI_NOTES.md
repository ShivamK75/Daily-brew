# AI_NOTES

Built with Claude Code (plus project-level design skills in `.claude/skills/`). Raw transcripts are in [`ai-logs/`](ai-logs/).
The rules I gave the AI are in [`CLAUDE.md`](CLAUDE.md).

## Where the AI got it wrong, and how I caught it

### 1. Retrieval gave a confidently wrong answer to a Hinglish question
**What went wrong:** The first BM25 retriever only lowercased and dropped stopwords. For
*"cold brew kitne din chalega fridge mein?"* the right entry, kb-001 (*finish within 7 days of opening*), wasn't in the
top 3. Instead it returned kb-006 (*unopened lasts 60 days*), so the bot would have said "60 days". That's wrong, and it's a
food-safety answer.

**How it was caught:** An offline check, run before spending any API calls, put all 15 eval questions through the retriever
and printed the top-3 KB ids for each. That's why retrieval is tested offline before any paid eval run.

**Fix:** A small synonym map in `brewbuddy/retriever.py` (`din→day`, `chalega→last`, `refrigerated→fridge`, `banate→make`, …).
kb-001 now ranks in the top 3, and *"instant coffee kaise banate hain?"* moved the right entry (kb-009) from 3rd to 1st.

### 2. "Fixed", but the running app still returned 404
**What went wrong:** After I added my Groq key, the AI found that the Llama models in `.env` had been retired and switched to
`openai/gpt-oss-120b`. Its own test calls passed, so it reported the chat as fixed. In the browser, Brew Buddy still returned 404.
Two causes: the old Flask process was still serving port 5000 with the old model names in memory, and `load_dotenv()` doesn't
override variables that are already set, so even the auto-reload kept the stale values.

**How I caught it:** I used the chat in the real app instead of trusting the AI's test calls.

**Fix:** Killed the stale process and switched every `load_dotenv()` to `load_dotenv(override=True)`. From then on, I had the
AI verify changes through the running server, signed in like a real user.
*Lesson: a test that bypasses the running app can't prove the running app works.*

### 3. Reused component broke on a new field
**What went wrong:** The profile form reused the sign-in page's floating labels, which sit inside the box and slide up on
focus. On the mobile-number field, the sliding label landed on top of the fixed "+91" prefix. Some text also looked smeared,
because the CSS asked for Inter 700, a weight that was never loaded, so the browser faked the bold.

**How I caught it:** I clicked through the fields myself and saw the label jump and overlap. Then I asked the AI to check the
fonts and the glitch on focus.

**Fix:** Static labels above the fields, so nothing moves on focus (a browser test checks the label's position and size are
the same before and after focus), and Inter 700 is now actually loaded.

### Smaller ones
- **An unmeasured explanation in the write-up.** While writing up the results, the AI explained the baseline's slow answers as
  "rate-limit retries", which nothing had measured. It was caught in a review pass against the `CLAUDE.md` rule *never report
  numbers that weren't measured*, and replaced with the measured range (0.35–10.8 s per question) and a note that the cause wasn't measured.
- **One popup larger than the rest** (since replaced by full product pages). The Cold Brew item popup came out bigger because its photo was portrait (600×900) and
  the others were 800×600. Fix: a fixed photo box with `object-fit: cover`.

## A decision I made against the AI's suggestion

**Retrieval only, instead of stacking every cost method.**

The AI's first cheaper pipeline combined three techniques: an order-status router that skipped the LLM, BM25 retrieval, and a switch
to a smaller model. It also offered to add caching and full small/big model routing. That version measured
**~87% cheaper** (₹4.85 per 1,000 questions).

I told it to keep only retrieval and remove everything else (see `ai-logs/2026-12-04-session-cceb1a42.md`). "Mine" now uses
the **same model and the same prompt** as the baseline and only sends fewer KB entries. The measured saving dropped to **~66%**
(₹12.92 per 1,000).

**Why:**
- **Attribution.** With three changes at once, plus a shorter-answer instruction in the prompt, nobody could say which change
  saved what. With one variable, the comparison is clean: the saving is retrieval, and nothing else.
- **Risk.** The regex router answered order questions with a canned reply, and the small model was a quality risk I hadn't
  measured. A smaller, honest number I can defend beats a bigger one I can't explain.
- **Next step, done properly:** add the other methods back one at a time and measure each separately (see README → next steps).

The cost of this choice shows up in the results: Q10 (angry "coffee hasn't come") dropped to a miss, because retrieval didn't pick
the order hand-off entry (the old pipeline scored 15/15). I kept the miss in the table rather than hide it.
