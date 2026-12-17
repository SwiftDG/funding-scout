# Only you can do these

Deadline: **Fri 18 Dec 2026, 17:00 Lagos (= 17:00 Paris).** Aim to submit by **12:00 Friday**.

## Right now — the one thing that can kill this (15 min)

- [ ] **Message John** (omaji2007@gmail.com) and get a yes. Draft text is at the bottom of this file.
      A team of one is ineligible: the rules require 2 to 4 members.
- [ ] **Register on Devpost** — click "Join hackathon" on `ai-agents-founders-hetic-26.devpost.com`.
- [ ] **Create the team and invite John.** He has to accept before you submit, not after.
- [ ] Email s.salem1@hetic.fr to ask which deadline time is right — the page says 17:00 Paris in the
      rules and 23:00 CET in the header. Don't wait for the answer; work to 17:00.

## Keys (10 min)

- [ ] Gemini key: <https://aistudio.google.com/apikey> — sign in with Google, create key, no card.
- [ ] Groq key (optional fallback): <https://console.groq.com/keys>
- [ ] Put both in the host's environment variables. **Never in the repo, the video or a screenshot.**

## Repo (15 min)

- [ ] New **public** GitHub repo under `SwiftDG`, e.g. `funding-scout`.
- [ ] Push the files I sent you. `.gitignore` already excludes `.env` and the database.
- [ ] After pushing: open the repo on GitHub and search it for `AIza` and `gsk_` to be sure no key
      got in. If one did, revoke it at the provider and make a new one — don't just delete the commit.
- [ ] Put the repo URL into `DEVPOST.md` where it says `[your public repo URL]`.

## Deploy (30–45 min)

- [ ] Render → New Web Service → connect the repo.
      Build: `pip install -r requirements.txt`
      Start: `uvicorn main:app --host 0.0.0.0 --port $PORT`
      Environment: `GEMINI_API_KEY`, and `GROQ_API_KEY` if you made one.
- [ ] Open the live URL. The top line should say which providers are configured.
- [ ] Press "Load 3 samples" and run a real batch check. **Time three runs with your phone** and put the number
      into the Time-Saved Report where it says `[fill in]`.
- [ ] Run one real listing too — a grant page you can find — so you know the URL fetch works.
- [ ] Check the queue counters are right, and that "Needs more info" keeps an item in the queue.
- [ ] Tell me what broke. Don't debug it alone if it's more than ten minutes.

## Video (45–60 min)

- [ ] Follow `DEMO_SCRIPT.md`. Practice once, record twice, keep the better one.
- [ ] **Under 3 minutes.** Over by a second is a rules breach.
- [ ] Warm the app up before recording — a cold Render instance takes ~50 seconds to wake.
- [ ] No keys, no `.env`, no email, no notifications visible on screen.
- [ ] Upload to YouTube as **Unlisted**. Open it in a private window to confirm it plays.

## Devpost project page (30 min)

- [ ] Paste each section from `DEVPOST.md`. Fill every `[bracket]` — there are four.
- [ ] Confirm which Claude plan you used, in the AI Disclosure build-time table. Say it accurately.
- [ ] Upload `architecture.png` as the architecture diagram.
- [ ] Add: the YouTube link, the public repo link, the live demo link.
- [ ] Project page must be in English. It is.
- [ ] Check John is listed as a team member on the submission.

## Before you press Submit

- [ ] Open the live URL in a private browsing window — judges arrive with no session.
- [ ] Open the repo while signed out of GitHub, to confirm it is really public.
- [ ] Open the video while signed out of YouTube.
- [ ] Read the AI Disclosure once more and check every line is true. A false declaration is
      disqualification, and it is the one thing here that is not recoverable.
- [ ] **You press Submit.** I won't.

---

## Draft message to John

Send this yourself — WhatsApp first, then call him if he hasn't replied in 20 minutes.

> John — quick one, time-sensitive. I'm entering an AI hackathon (HETIC, Paris) that closes 5pm
> tomorrow. Prize is €600. It needs a team of at least 2 and I've got the project built already —
> I'm not asking you for any work, just to be on the team so we're eligible. Can I send you a
> Devpost invite now? Just need you to click accept. It's at omaji2007@gmail.com — is that still
> the best email for you?

If he can't do it, you need a second name today, not tomorrow. Anyone enrolled in higher education
and over 18 qualifies.
