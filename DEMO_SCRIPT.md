# 3-minute demo script

Target: **2 minutes 45 seconds**. Spoken words below total about 400, which is a comfortable pace.
Record at 1920×1080, browser zoom 110% so the clause text is readable on a phone.

**Before you hit record**
- Deployed app open and warmed up (load it once and wait out the Render cold start).
- Startup profile already filled in — don't spend demo time typing it.
- The list empty, so judges see it fill up during the run.
- One browser tab. No API keys, no `.env`, no email, no notifications on screen.
- Do a full practice run first so the model latency doesn't surprise you.

---

### 0:00 – 0:25 · The real problem

> In December we lost a startup challenge worth one and a half million naira. We never applied.
> The listing sat in a chat and nobody checked it before it closed.
>
> And I want to be honest about why, because our first answer was wrong. We assumed checking
> eligibility was slow. It isn't — I can paste a listing into an AI chat and get an answer in about
> three minutes. The problem is that nobody did it. It wasn't anyone's job, and nothing was
> counting down.
>
> There's a second problem too. When the answer takes three minutes, nobody goes back to the
> document to check whether the rule the AI quoted is actually in there. This is Funding Scout.

### 0:25 – 0:45 · One profile, many listings

*Scroll to "The startup". Point at the filled fields. Then click "Use three samples".*

> You describe your startup once. Sector, stage, country, whether you're registered with the CAC,
> founder's age, team size. It's saved — you never type it again.
>
> Then you add every listing you've got. I'm loading three. Put a name in here for who's reviewing
> them, and check them in one go.

*Type "David" in the "who reviews these" box. Click **Check them**.*

### 0:45 – 1:10 · The batch and the queue

*Let the progress bar run. Don't talk over the whole thing — let a beat of silence sit.*

> One model call per listing, on a free tier. I can walk away while this runs.

*Results land. Point at the line under the masthead.*

> And here's the part that matters to me. Three waiting on a decision, one closing within three
> days, one with nobody assigned. The red is the only colour on the page, and it only ever means
> something needs attention.
>
> The order isn't by how good they look. It's by what I can still act on, soonest deadline first.
> The accelerator that already closed is at the bottom. Nothing here can quietly expire, because
> it sits in this list with a name and a clock on it until someone actually decides.

### 1:10 – 1:55 · Inside one — slow down here

*Click the top row to expand. Scroll slowly through the clauses.*

> One row per requirement. Deadline, registration, founder age, team size, sector, AI rules — ten
> categories every time, and where the listing says nothing, it says "not stated" instead of
> guessing.
>
> Every finding carries the quote from the listing, set in the serif so you can see at a glance
> whose words they are. Underneath each quote it tells you whether it was found in the source text,
> word for word.

*Collapse it. Open the Sahel Agritech one. Scroll to the "could not confirm" banner.*

> Because sometimes it isn't. After the model answers, plain Python goes back to the source and
> looks for every quote it claimed.
>
> This clause failed that check — the sentence isn't in the listing. So the verdict gets downgraded
> to unclear, and it's pulled out of the confirmed blockers into "could not confirm". Read this one
> yourself.
>
> That's the difference between an AI that shows you a source and one you can actually check.

### 1:55 – 2:30 · The human checkpoint

*Scroll to the boxed decision panel at the foot of the finding. Pause on the heading.*

> Then it stops. Nothing has been sent anywhere, and nothing can be — the agent has no credentials,
> no browser, and no submit action anywhere in the code.
>
> Here's the draft pitch. It's a text box, not an answer.

*Edit the pitch visibly. Type a note.*

> I edit it, I write down why I'm deciding what I'm deciding, and I choose.

*Click **Drop it**. Show it move to Decided. Then open another row and click **Need to know more**.*

> Dropped, with the reason recorded. And if I'm not ready, "need to know more" keeps it in the list,
> because it's still waiting on a person. It doesn't get to disappear just because I looked at it.

### 2:30 – 2:45 · Close

*Scroll to the colophon line at the foot of the page.*

> One model call per listing, free tier, no card. Gemini Flash-Lite, with Groq as a fallback when
> the daily limit runs out.
>
> It doesn't decide anything. It reads the rules, shows you the sentence, proves the sentence is
> real, and makes sure somebody's name is on the decision.

---

**Upload:** YouTube, **Unlisted** (not Private — judges must be able to open it without being
invited). Title: `Funding Scout — AI Agents for Founders Challenge, HETIC 2026`. Paste the Devpost
link in the description.

**Check before submitting the link:** open it in a private browsing window and confirm it plays.
