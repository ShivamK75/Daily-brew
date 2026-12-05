# AI session logs

Raw transcripts of every Claude Code session used to build this project, in chronological order.

| File | Started | What happened |
|---|---|---|
| `2026-12-02-session-8da43a6e.md` | 2 Dec | Main build: planning, Brew Buddy baseline + BM25 retrieval, eval, storefront UI, accounts, checkout, switching from Part C to Part A |
| `2026-12-04-session-054e394f.md` | 4 Dec | Short run-the-app session (start the server locally) |
| `2026-12-04-session-cceb1a42.md` | 4 Dec | Cut "Mine" down to retrieval only (see the decision in `AI_NOTES.md`), re-ran the eval |
| `2026-12-05-session-ffa7b1cc.md` | 5 Dec | CLAUDE.md rewrite, design skills setup, docs |

## How these were produced
Claude Code stores each session as a `.jsonl` file under `~/.claude/projects/`. Each one was converted to Markdown:

- User and assistant messages are **verbatim**, typos included.
- Tool calls are shortened to one line each (tool name + description). Tool output and screenshots are left out,
  which takes the main session from about 150 MB to about 250 KB.
- API keys, secrets and my email address are replaced with `[REDACTED]` / `[user-email]`.
- Subagent side-chains are left out; their results show up in the main thread.

Nothing else is edited or removed.
