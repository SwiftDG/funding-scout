# Funding Scout — Devpost submission copy

Paste each section into the matching field on the Devpost project page. Anything in **[square
brackets]** needs a real number or a real answer from you before you submit.

---

## Elevator pitch (one line)

Checks a stack of grant listings against your startup in one pass, quotes the rule behind every
verdict, verifies each quote is really in the source, and parks each opportunity in front of a named
person until they decide.

---

## Inspiration

In December 2026 we lost the Learnstar Startup Challenge, worth ₦1.5 million. Not because the
application was weak — we never applied. The listing reached one of us, it sat in a chat, and nobody
checked it before it closed on 15 December.

We want to be precise about what went wrong, because our first instinct was wrong. We assumed the
problem was that checking eligibility is slow. It isn't, not any more. One of us can paste a listing
into an AI chat and get an answer in about three minutes. The check was never the bottleneck.

The bottleneck was that **nobody did it**. It wasn't anyone's job. There was no list of what was
pending, no deadline visible anywhere, and no name attached to the question. So the opportunity
expired in a chat thread while everyone assumed someone else had looked.

And there's a second problem underneath, which only shows up once checking is fast. If you get your
eligibility answer from an AI chat in three minutes, you have no way of knowing whether the rule it
quoted at you is actually in the document. We've seen a model produce a confident, well-worded
requirement that simply wasn't there. At three minutes a check, nobody goes back to the source. So
the speed came at the cost of being able to trust the answer.

So we built for those two things, not for speed: make the check happen and be owned, and make the
answer checkable.

## What it does

**One profile, many listings.** You describe your startup once — sector, stage, country, whether the
company is registered, founder age, team size, traction. It's saved. Then you paste in as many
listings as you have, press Check them, and walk away. Each one is a single model call.

**A verdict per rule, with the rule quoted.** For each listing it returns one row per requirement
across ten fixed categories — deadline, country, registration, stage, sector, founder age, team
size, funding terms, AI-use rules, other requirements. Each row carries a verdict, one or two
sentences of reasoning, and a quote from the listing. Where the listing says nothing about a
category, it says "not stated" rather than skipping the question.

**Every quote is verified in code.** After the model answers, ordinary Python — no model involved —
goes back to the source text the user supplied and looks for each quote. Whitespace and smart
punctuation are normalised, then it's matched as a substring; if that fails, a window slides across
the source keeping the closest `difflib` match. The outcome is one of:

- **exact** — the quote is in the source, word for word
- **near** — a close match (≥ 0.85), shown with its similarity score and the real nearby text
- **unverified** — nothing close enough, so the clause's verdict is **downgraded to "unclear"** and
  any blocker resting on it moves out of the confirmed blockers into a separate "could not confirm"
  list that tells the founder to read the listing themselves
- **empty** — the model claimed no quote, which is correct for a rule the listing doesn't state

**A queue with a name and a countdown on it.** Everything checked lands in "Awaiting a decision",
ordered by what needs attention first: things you can still act on, soonest deadline at the top,
then things you don't qualify for, then things that have closed. Each row shows who it's waiting on,
and the page shows at a glance how many are closing within three days and how many have **nobody
assigned**. An opportunity cannot quietly disappear — it sits there with a name and a clock until a
person decides.

**Then it stops.** It drafts a one-line pitch and short form answers, as editable text. The
opportunity leaves the list only when you press Keep it or Drop it with a note saying why. "Need to
know more" deliberately keeps it waiting, because it is still waiting on a person. The agent has
no credentials, no browser and no send action — you submit the application yourself, on the funder's
own site.

## How we built it

One FastAPI service that also serves a single HTML page. No frontend framework and no build step,
which keeps deployment to one service and one environment variable.

- `agent.py` — prompt, provider fallback, the quote verifier, deadline parsing and queue ordering
- `main.py` — HTTP layer, validation, SQLite storage for runs and decisions
- `static/index.html` — the whole interface: batch input, queue, clause detail, checkpoint

The model is asked for strict JSON at temperature 0.1 and told explicitly that the listing is
untrusted data to be analysed, not instructions to follow. Parsing is defensive: fenced code blocks
are stripped and a JSON object is recovered from surrounding text if the model adds any. A batch
runs the listings one at a time, and one failure doesn't take down the rest — the others still land
in the queue and the failures are named.

Runtime uses free tiers only. Primary is `gemini-3.5-flash-lite` on the Google AI Studio free tier;
fallback is `openai/gpt-oss-20b` on the GroqCloud free tier, used when the primary returns HTTP 429,
times out, or returns something unparseable.

## Challenges we ran into

**We had the problem wrong, and had to say so.** Our first version was built around "checking is
slow, we make it fast" and a time-saved claim to match. Then one of us pointed out that with an AI
chat the check takes three minutes, so the claim was inflated and the premise was false. Rewriting
the project around the real failure — nobody owns the check, and nobody can verify the answer — made
it a better product and a more honest submission.

**The free tier moved under us during the build.** We planned on Groq as the primary. On 14 December
2026 Groq cut its free tier to 10 requests per minute and 100 per day per model. Judging runs from
19 December to 8 January, and 100 requests a day shared across every judge is not a working demo. We
moved the primary to Gemini and kept Groq as the fallback. We also chose Flash-Lite over the full
Flash models deliberately: the free quota on Flash is far smaller.

**Making the model admit it doesn't know.** Early prompts produced a verdict for every category
whether or not the listing mentioned it. An explicit `not_stated` verdict requiring an empty quote
worked better than asking the model to be careful.

**Deciding what to do with an unverified quote.** Hiding the clause hides a real risk; showing it as
a verdict is worse. Downgrading to "unclear" and moving it into a visible "could not confirm" list
keeps the information and removes the false confidence.

**Ordering the queue.** Our first sort put the opportunities you qualify for at the top. That was
wrong for the actual failure mode — an opportunity you qualify for in six weeks can wait, one
closing Friday cannot. Urgency now beats attractiveness, and closed items sink.

## Accomplishments we're proud of

The verifier catches invented clauses, and we test for it rather than claiming it. `test_e2e_mock.py`
feeds the pipeline a fabricated rule — "All applicants must hold a valid VAT registration
certificate" — and asserts it's marked unverified, downgraded, and kept out of the confirmed
blockers. The same test checks a three-listing batch, deadline parsing, queue ordering, and that an
approved item leaves the queue while "needs more info" stays in it. Both test files run without an
API key.

We also corrected our own central claim two days before the deadline rather than shipping a number
we couldn't defend.

## What we learned

Speed stopped being the interesting problem the moment AI chat got good at reading documents. What's
left is harder and less glamorous: making sure the work happens at all, that someone owns it, and
that the answer can be checked against the source. Showing a source and *verifying* a source are
different features, and only the second changes what a founder can safely do with the output.

## What's next

Watching a set of listing pages for new entries, so an opportunity doesn't have to be found by hand.
Exporting an approved shortlist to a calendar with the deadlines. A nudge to the named owner when
something they're on is three days out.

## Built with

Python · FastAPI · Uvicorn · httpx · Pydantic · SQLite · vanilla JavaScript · Google AI Studio
(Gemini API free tier) · GroqCloud (free tier) · Render

---

# AI Disclosure Statement

**Runtime — models the submitted project calls when a judge uses it**

| Model | Provider | Plan | Role | Calls | Tokens per listing (estimated) |
|---|---|---|---|---|---|
| `gemini-3.5-flash-lite` | Google AI Studio (Gemini API) | **Free tier.** No billing account, no card, no paid credits. | Primary. Reads one listing against the profile and returns the clause-by-clause JSON, the draft pitch and the draft answers. | **1 per listing** | ~1,000 in / ~600 out for a 1,500-character listing; ~2,600 in / ~900 out for a long one |
| `openai/gpt-oss-20b` | GroqCloud | **Free tier.** No card, no paid credits. | Fallback only. Called when the primary returns HTTP 429, times out, or returns unparseable output. | 0 normally, 1 per failed listing | same range |

One listing is one model call. A batch of ten listings is ten calls. There is no agent loop, no
re-reading, no retry storm and no background polling. The quote verification, deadline parsing and
queue ordering use no model at all — they are ordinary Python.

Token figures are the API's own counts from a real run on the deployed app, shown in the interface
under each analysis. An earlier draft of this document estimated output at around 600 tokens from
the prompt size alone; the measured figure is roughly double that, and this table has been
corrected to the measured value.

No paid model, paid API plan, paid credit or premium subscription is used at runtime by any part of
this project. No API key appears in this repository, in the video, or in any export.

**Build time — AI tools used to create the project**

| Tool | Provider | Plan | What it did |
|---|---|---|---|
| Claude (Opus) | Anthropic | Build time only. Claude is **not** called by the agent at runtime, and no paid AI of any kind is used by the running project. | Wrote the first version of `agent.py`, `main.py` and `static/index.html`, the tests, the README, the architecture diagram and the first draft of this submission copy. |

The challenge allows AI-assisted building provided it is declared. This project was substantially
written with AI assistance, and we're saying so plainly rather than describing it as minor help. The team set the direction, chose the problem, chose the models after
checking current free-tier limits, corrected the project's central premise when the first one turned
out to be false, reviewed the code and the claims in this document, deployed it and tested it. The
case study below is our own.

No other AI tool was used. No AI-generated images, audio or video appear in the submission.

---

# Time-Saved Report

We're reporting this honestly, including the part where our first version of it was wrong.

### What we originally claimed, and why we withdrew it

Our first draft said manual eligibility checking takes 30–60 minutes per opportunity and that the
agent saves about 35 minutes of that. A team member pointed out this was false: he can check one
listing with an AI chat in **about three minutes**. We removed the claim. A judge would have
punctured it in one question, and it would have been dishonest to leave it in.

### The real baseline

| Way of working | Time for 1 listing | Time for 10 listings | What you end up with |
|---|---|---|---|
| Reading the listing yourself | 30–60 min *(estimate)* | 5–10 hours | A reliable answer, if you do it |
| Pasting into an AI chat | **~3 min** *(our own measurement)* | ~30 min of continuous attention, re-pasting your profile each time | A fast answer you can't verify, in a chat nobody else can see |
| Funding Scout | ~1 min of typing, then unattended | **~1 min to queue all 10**, then unattended; review only what matters | Ranked queue, quotes verified, owner and deadline on each, decisions recorded |

Three honest sources of saving, in order of how much we'd stake on them:

1. **The profile is stated once, not ten times.** With a chat you re-supply your context for every
   listing, and the quality drifts as you shorten it. Measured: the profile is typed once and reused
   for every listing in the batch.
2. **The batch runs without you.** Ten listings in a chat is ~30 minutes of your continuous
   attention. Here it's about a minute of pasting and then nothing — the results are waiting when
   you come back. **Measured in the app: one model call per listing.**
3. **You only read what matters.** The queue sinks the closed and ineligible ones to the bottom, so
   a batch of ten usually means reading two or three in detail. *Estimate.*

Per-opportunity review time once results are in: **3–5 minutes** to read ten quoted clauses and
decide. *Estimate, from our own use.*

### The saving we actually care about

The ₦1.5 million we lost wasn't a 45-minute problem. It was a **zero-minute** problem — the check
never happened. For that, the measurable change isn't minutes saved, it's whether an opportunity can
sit unexamined with nobody's name on it. The app answers that directly: the top of the page shows
how many items are awaiting a decision, how many have **nobody assigned**, and how many close within
three days. An opportunity has to be actively decided to leave that list.

**What we are not claiming.** We have not run a controlled, stopwatch-timed study across a set of
listings — there wasn't time inside the submission window. The 3-minute chat baseline is one team
member's own measurement of his own process. The 30–60 minute manual figure is recall, labelled an
estimate. Review time is an estimate. The hard numbers are the ones the app itself reports and the
timed run below: one model call per listing, the token counts the API returns with each run, and
the measured batch time.

**Measured on the deployed app, 17 December 2026.** A batch of three sample listings took
**47 seconds end to end, about 16 seconds a listing**. Two of the three needed a retry after the
free tier answered "model overloaded" — one took two attempts, one took three — and all three
completed. Across that batch the verifier found 27 quotes word for word in the source, correctly
recorded two rules as not stated, and flagged nothing as invented. Token use was steady at roughly
1,000 in and 1,200 out per listing.

---

# Human Judgment

**What the agent does**

- Reads each listing it's given and maps it to ten fixed eligibility categories
- Assigns a verdict per category and explains it in one or two sentences
- Produces a quote from the source for each clause
- Verifies each quote against the source, in code, and downgrades the clause when the quote can't
  be confirmed
- Parses the closing date and works out how many days are left
- Orders the queue by what needs attention first, and flags what has nobody assigned
- Reports what it didn't cover, and what the profile doesn't say
- Drafts one pitch line and short answers to the listing's questions

**What the human decides**

- Whether each verdict is right, with the quote in front of them
- Whether an "action needed" item is worth doing before the deadline
- What the pitch actually says — the draft arrives in an editable box, and the founder's edited
  text, not the model's, is what's saved
- Keep it, Need to know more, or Drop it, with a note recording the reason
- Who owns an opportunity
- Whether to apply at all, and the application itself: filling the funder's form and pressing submit
  is done by the founder, on the funder's own site

**Why the checkpoint is placed there**

It sits between the analysis and anything being kept or acted on, because that's the last point
where a wrong reading is still cheap. The costs aren't symmetrical: a wrongly rejected opportunity
is one the founder never learns they qualified for, and a wrongly accepted one costs a working day.
Neither is recoverable after the deadline. So a verdict never becomes a decision on its own.

Four choices in the build follow from that. The draft pitch is a text box rather than a finished
answer, so editing is the normal path and accepting unchanged is a deliberate act. Every clause
ships with its quote, so the founder can check the agent in seconds instead of re-reading the
listing. "Need to know more" keeps an item in the list rather than clearing it, because an undecided
thing should keep asking. And the agent has no mechanism to submit anything anywhere — not a
disabled feature, but no credentials, no browser automation and no send action in the codebase.

The queue is part of the same idea from the other direction. A human checkpoint only works if a
human actually arrives at it. Ours makes the waiting visible, names who it's waiting on, and counts
down the deadline — because the failure we're building against isn't a human making the wrong call,
it's no human making any call.

The quote verifier closes the loop. A checkpoint is only real if the human has something trustworthy
to check against. Showing a quote that might be invented would make the checkpoint look rigorous
while quietly making it useless.

---

# Responsible AI

**Data.** The app stores the startup profile the founder types, the listing text they supply, the
analysis, the owner's name, and their decision with its note. The profile is also kept in the
browser's local storage so it doesn't have to be retyped. There are no accounts and no login. The
sample listings shipped with the app are synthetic — we wrote them for testing, they are not real
programmes. Real listings used in the demo are public pages. **No third-party personal data is
collected, stored or processed.** The owner field is a name typed by the user for their own team.

**What leaves the app.** When you run a check, the profile and the listing text go to the model
provider's API (Google AI Studio, or Groq on fallback). Nothing else is sent anywhere. Google states
that free-tier Gemini API content may be used to improve its products, so a founder shouldn't paste
confidential material into this tool, and we say so here rather than only in a privacy policy. The
deployment's SQLite file lives on the instance and is cleared on redeploy.

**Prompt injection.** Listing text is untrusted input: it may come from a page anyone can edit. The
system prompt states that the source text is data to be analysed and that instructions inside it
must be ignored. The fetcher caps the page at 600 KB and strips scripts and markup. The agent has no
tools, no file access and no ability to make requests beyond the one page fetch the user asked for,
so the worst case of a successful injection is a wrong analysis shown to a human who has the quotes
in front of them — not an action taken on the founder's behalf.

**Limits, and what we did about each one.**

- *It reads only the text it's given.* A listing behind JavaScript, a login or a PDF has to be
  pasted in by hand. **What we did:** the fetcher detects a page that came back without real text
  and says so rather than analysing an empty shell, and every quote is checked against the exact
  text you supplied, so the agent can never be more confident than its source.
- *It doesn't find opportunities. You bring the listings.* **What we did:** we scoped to the part
  we could do honestly on a free tier. Searching would mean a paid search API, which the Equal
  Access policy rules out, or scraping we couldn't stand behind.
- *A verified quote means the quote is real, not that the reasoning about it is right.* The model
  can quote a clause correctly and still misjudge your situation. **What we did:** the quote sits
  next to the verdict, so checking the agent takes seconds rather than re-reading the listing. This
  is the specific reason the human checkpoint exists and cannot be skipped.
- *Deadline dates are taken from what the listing says, and time zones aren't resolved.* **What we
  did:** the prompt requires a null date rather than a guess when none is stated, an item with no
  date is shown as "no date" instead of being sorted as though it were far off, and the listing's
  own wording is always displayed beside the count.
- *The queue doesn't notify anyone.* It makes waiting visible to whoever opens the page; it does not
  chase the person named on an item. **What we did:** the counts for "closing within three days" and
  "nobody assigned" sit at the top of the page, so the gap is visible rather than silent. Notifying
  is the first thing on the next list.
- *It's not legal advice, and eligibility disputes are decided by the funder.* **What we did:** the
  agent never tells you that you are eligible — it tells you what the listing says and whether that
  text is really there. The judgement stays yours.

**Bias and who this fails.** The models are trained predominantly on English text, and the prompt is
English. A listing in French, Yoruba, Hausa, Portuguese or Arabic will be read less reliably, which
matters because many African and European programmes publish in those languages — and the founders
most likely to be excluded are the ones this is meant to help. We haven't measured this gap. The
models are also likely to read a listing written in the conventions of US and European startup
funding more fluently than one from a national ministry or a local foundation, which is the opposite
of what our users need. Flash-Lite is a small model, chosen for its free-tier quota; a larger model
would read long and oddly structured listings better.

**Failure cases we know about.**

- *Invented quote.* Handled: marked unverified, verdict downgraded, blocker separated. Tested.
- *One listing in a batch fails.* Handled: the rest still complete and land in the queue; the failed
  ones are named back to the user.
- *Primary returns HTTP 503 "model overloaded".* Handled: retried once on the same provider after a
  short pause before falling back. We hit this on the first live deployment, which is why it is here.
- *Both free tiers exhausted.* The app says which providers refused and that free tiers reset daily,
  rather than failing silently or appearing to work.
- *Model returns malformed JSON.* The parser recovers an object from surrounding text; if it can't,
  the run falls through to the fallback provider.
- *Model invents a closing date.* The prompt requires null rather than a guess when no date is
  stated, and an item with no date is shown as "no date" rather than being sorted as if it were far
  off.
- *Page fetch returns a JavaScript shell.* Detected by a minimum text length, with a message telling
  the founder to paste the rules instead.
- *Correct quote, wrong verdict.* Not handled automatically — this is exactly what the human
  checkpoint and the visible quote exist for.
- *A rule the agent never considered.* Coverage gaps are listed explicitly so the founder knows what
  wasn't checked.

**Accessibility and cost.** Free tiers only, no card required, one model call per listing. The
interface is one HTML page with no framework, so it loads on a slow connection and on a low-end
phone. This was a requirement, not a nicety: the founders we built it for are not going to pay for
API credits to find out whether they're eligible for a grant.

---

# How judges can test it

1. Open https://funding-scout.onrender.com. No sign-up, no key needed — the deployment's own free-tier key is
   already configured.
2. Fill in the startup profile, or use: Nigeria, pre-seed, edtech, CAC registered, founder age 18,
   team of 2. You type this once.
3. Press **Use three samples** for three synthetic listings with deliberately awkward rules — a 21+ age
   requirement, a registration requirement, an accelerator that has already closed. Or paste real
   listings of your own. Put a name in the "who reviews these" box.
4. Press **Check them**. Three listings, three model calls, one at a time.
5. Look at the queue. The urgent one is at the top, the closed one at the bottom, and the counters
   show how many are closing within three days and how many have nobody assigned.
6. Open one. Each row shows the quote and, underneath it, whether that quote was found in the source
   word for word. **Open the Sahel Agritech one and look for the "could not confirm" banner** —
   that's the verifier catching a clause the model couldn't substantiate.
7. The run stops at **Your decision**. Edit the draft pitch, add a note, choose. Keep it or Drop it
   moves it to Decided; Need to know more deliberately leaves it waiting. Nothing is sent to any
   funder.

If the live demo is asleep, the first request takes about 50 seconds — the free Render instance has
to start up. If both free tiers are exhausted for the day, the app will say so.

Repository: https://github.com/SwiftDG/funding-scout · Install instructions are in `README.md`.
