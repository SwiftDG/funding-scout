# Funding Scout

Reads a grant or competition listing against one startup profile, checks eligibility clause by
clause, quotes the source text for every clause, and **verifies that each quote actually appears in
the source**. It drafts a pitch and short form answers. It never submits anything. The founder
approves, edits or rejects each opportunity and each draft before it enters the shortlist.

Built for the HETIC *AI Agents for Founders* Challenge 2026.

---

## The problem

In December 2026 our team lost the Learnstar Startup Challenge, worth ₦1.5 million. We never
applied. The listing sat in a chat and nobody checked it before it closed.

The obvious diagnosis — "checking eligibility is slow" — is wrong. One of us can paste a listing
into an AI chat and have an answer in about three minutes. The check isn't slow. It just doesn't
happen: it isn't anyone's job, there's no list of what's pending, and no deadline is visible
anywhere.

There's a second problem that only appears once checking is fast. If your answer comes from a chat
in three minutes, you have no way to know whether the rule it quoted is actually in the document.
Models do produce confident, well-worded requirements that aren't there, and at three minutes a
check nobody goes back to the source.

So this is built for two things, and speed is not one of them: make the check happen and be owned,
and make the answer checkable.

## What it does

1. You describe your startup once. It's saved and reused for every listing.
2. You add as many listings as you have — pasted rules, or public URLs it fetches — and press
   **Check them**. Each listing is one model call. The batch runs without you.
3. For each, the agent returns one row per requirement across ten fixed categories, each with a
   verdict, its reasoning, and a quote from the source. Categories the listing doesn't mention are
   reported as *not stated* rather than silently skipped.
4. **Every quote is then checked in plain Python against the source text.** Found word for word is
   *exact*. A close match is flagged with its similarity score. A quote that isn't in the source is
   marked *unverified*, the clause's verdict is downgraded to *unclear*, and any blocker resting on
   it moves to a separate "could not confirm" list.
5. Results land in a **queue ordered by what needs attention first** — still actionable and closing
   soonest at the top, closed at the bottom. Each row shows who it's waiting on and how many days
   are left, and the page counts how many have nobody assigned.
6. **Human checkpoint.** An item leaves the list only when you press Keep it or Drop it with a note.
   "Need to know more" keeps it waiting, because it's still waiting on a person. The draft pitch is an
   editable text box, not a finished answer. The application itself is always submitted by you, on
   the funder's own site.

Steps 4 and 5 are the point. Step 4 turns "trust the model" into "check the model". Step 5 means an
opportunity can't quietly expire with nobody's name on it — which is how we lost the ₦1.5 million.

## Models used at runtime

Free tiers only. No paid credits, no paid plan, no card.

| Role | Model | Provider | Free-tier limits at the time of writing |
|---|---|---|---|
| Primary | `gemini-3.5-flash-lite` | Google AI Studio (Gemini API free tier) | about 10 requests/min, 500 requests/day per project |
| Fallback | `openai/gpt-oss-20b` | GroqCloud free tier | 10 requests/min, 100 requests/day per model (reduced on 14 Dec 2026) |

One analysis is one model call, measured at 933 input and 1,212 output tokens on a 1,100-character listing. A transient failure from the primary (HTTP 500, 502, 503 or 504, or
a timeout) is retried once on the same provider after a short pause, since a free tier under load
returns "model overloaded" fairly often and it usually clears in seconds. A 429 is a quota, not a
blip, so it is not retried. If the primary is still failing, the app moves to the fallback, and the
response records which provider answered and how many calls the run took. Flash-Lite is chosen over the full Flash models deliberately: the free quota on Flash is far
too small for judges to test a live demo.

## Run it locally

Python 3.11 or newer.

```bash
git clone https://github.com/SwiftDG/funding-scout.git
cd funding-scout
python -m venv .venv && source .venv/bin/activate     # Windows: .venv\Scripts\activate
pip install -r requirements.txt

cp .env.example .env                                  # then paste your key into .env
export $(grep -v '^#' .env | xargs)                   # Windows: set the variables by hand

uvicorn main:app --reload
```

Open <http://localhost:8000>. Press **Load a sample listing** to try it without finding one.

Get a free Gemini key at <https://aistudio.google.com/apikey> (no card). A Groq key, if you want the
fallback, is at <https://console.groq.com/keys>.

### Environment variables

| Variable | Required | Default |
|---|---|---|
| `GEMINI_API_KEY` | one of the two | — |
| `GROQ_API_KEY` | one of the two | — |
| `GEMINI_MODEL` | no | `gemini-3.5-flash-lite` |
| `GROQ_MODEL` | no | `openai/gpt-oss-20b` |
| `PORT` | no | `8000` |
| `DB_PATH` | no | `./funding_scout.db` |

No key is committed to this repository. `.env` is in `.gitignore`.

## Deploy

**Render (free web service):** new Web Service from this repo, runtime Python 3,
build `pip install -r requirements.txt`, start
`uvicorn main:app --host 0.0.0.0 --port $PORT`, then add `GEMINI_API_KEY` under Environment.
Free instances sleep after inactivity, so the first request after a quiet period takes
roughly 50 seconds. SQLite lives on the instance's disk and is cleared on redeploy; the shortlist is
a demonstration store, not durable storage.

## Tests

```bash
python test_smoke.py      # quote verification and the HTTP surface, no API key needed
python test_e2e_mock.py   # full pipeline against a stubbed model, including an invented quote
```

`test_e2e_mock.py` runs a three-listing batch against a stubbed model. It feeds in a deliberately
invented clause ("All applicants must hold a valid VAT registration certificate") and asserts it is
caught, downgraded and kept out of the confirmed blockers; it also checks deadline parsing, queue
ordering, and that an approved item leaves the queue while "needs more info" stays in it.

## Architecture

```mermaid
flowchart TD
    A[Startup profile<br/>typed once, reused] --> C
    B[Listings 1..N<br/>pasted text or public URLs] --> C
    C[FastAPI /api/analyse<br/>one call per listing] --> D{Free-tier model}
    D -->|primary| E[Gemini 3.5 Flash-Lite]
    D -->|on 429 or error| F[Groq gpt-oss-20b]
    E --> G[Clause-by-clause JSON]
    F --> G
    G --> H[Quote verifier<br/>plain Python, no model]
    H --> I[Exact / near / unverified<br/>unverified clauses downgraded]
    I --> M[Deadline parsed, days left<br/>queue ordered by urgency]
    M --> J[[QUEUE — awaiting a decision<br/>owner named, deadline counting down]]
    J --> K[[HUMAN CHECKPOINT<br/>approve, edit or reject, with a note]]
    K -->|approved or rejected| L[(Decided, SQLite)]
    K -->|needs more info| J
    K -.->|never| Z[Funder's application form<br/>the founder submits this themselves]
```

## Limits

- It reads the text it is given. A listing that hides its rules behind JavaScript, a login or a PDF
  must be pasted in by hand.
- It does not search for opportunities. You bring the listing; it reads it.
- Verdicts on a correctly quoted clause can still be wrong — the quote check confirms the quote is
  real, not that the reasoning about it is sound.
- The queue makes waiting visible to whoever opens the page. It does not yet notify or chase the
  person whose name is on an item.
- Deadline dates come from what the listing says; time zones are not resolved.
- The queue and shortlist are per-deployment, not per-user. There are no accounts.

## Declared dependencies and AI assistance

Libraries: FastAPI, Uvicorn, httpx, Pydantic. Standard library: `sqlite3`, `difflib`, `re`, `json`.
No frontend framework and no build step — the interface is one HTML file.

This project was built with AI assistance. See `DEVPOST.md` for the full AI Disclosure Statement.

## Licence

MIT.
