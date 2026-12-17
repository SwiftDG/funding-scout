"""End-to-end run with a stubbed model, so the pipeline is proven before deploy.

Covers: the clause-by-clause output, the quote verifier catching an invented rule,
a batch of three listings, deadline parsing, queue ordering, and the fact that a
decision is required before anything leaves the queue.
"""

import json
from datetime import date, timedelta

from fastapi.testclient import TestClient

import agent
import main

SRC = open("sample_listings/lagos_climate_grant.txt").read()

PROFILE = {
    "startup_name": "OGverse", "sector": "Edtech", "stage": "Pre-seed", "country": "Nigeria",
    "registered": "Yes, CAC registered", "founder_age": "18", "team_size": "2",
    "traction": "400 users",
}

soon = (date.today() + timedelta(days=2)).isoformat()
later = (date.today() + timedelta(days=40)).isoformat()
past = (date.today() - timedelta(days=5)).isoformat()


def fake_payload(name, overall, deadline_iso, include_invented=False):
    clauses = [
        {"category": "deadline", "requirement": "Closing date",
         "quote": "Applications close on 30 January 2027 at 23:59 WAT.",
         "verdict": "pass", "reasoning": "Still open.", "blocker": False},
        {"category": "founder_age", "requirement": "Lead founder must be 21+",
         "quote": "The lead founder must be at least 21 years of age at the date of application.",
         "verdict": "fail", "reasoning": "Profile says 18.", "blocker": True},
        {"category": "company_registration", "requirement": "CAC registration required",
         "quote": "Applicants must be incorporated companies registered with the Corporate Affairs Commission (CAC) in Nigeria.",
         "verdict": "pass", "reasoning": "Profile says CAC registered.", "blocker": False},
        {"category": "team_size", "requirement": "Two to six members",
         "quote": "Teams must have between two and six members, at least one of whom works on the project full time.",
         "verdict": "pass", "reasoning": "Team of two.", "blocker": False},
        {"category": "ai_use_rules", "requirement": "AI use must be declared",
         "quote": "Any application written substantially by an AI system must say so in the declaration section.",
         "verdict": "action_needed", "reasoning": "Add the declaration.", "blocker": True},
    ]
    if include_invented:
        clauses.append({
            "category": "other_requirements", "requirement": "Applicants must be VAT registered",
            "quote": "All applicants must hold a valid VAT registration certificate.",
            "verdict": "fail", "reasoning": "This clause is invented and must be caught.",
            "blocker": True})
    return json.dumps({
        "opportunity_name": name, "deadline_text": "stated in the listing",
        "deadline_iso": deadline_iso, "overall": overall,
        "summary": f"Summary for {name}.", "clauses": clauses,
        "draft_pitch": "OGverse helps Nigerian students find funding they actually qualify for.",
        "draft_answers": [{"question": "What problem do you solve?", "answer": "Missed deadlines."}],
        "missing_from_profile": ["Whether any founder works full time"],
    })


queued_payloads = []


async def fake_call(prompt):
    return queued_payloads.pop(0), {
        "provider": "stub", "model": "stub-1", "input_tokens": 3100, "output_tokens": 640}


agent._call_gemini = fake_call
agent.GEMINI_KEY = "stub"
c = TestClient(main.app)


def run(name, overall, deadline_iso, owner="", invented=False):
    queued_payloads.append(fake_payload(name, overall, deadline_iso, invented))
    r = c.post("/api/analyse", json={"profile": PROFILE, "source_name": name,
                                     "source_text": SRC, "owner": owner})
    assert r.status_code == 200, r.text
    return r.json()


# --- a batch of three, as a founder would actually use it -------------------
a = run("Urgent eligible grant", "likely_eligible", soon, owner="David")
b = run("Distant eligible grant", "likely_eligible", later, owner="David")
d = run("Closed accelerator", "likely_ineligible", past, owner="", invented=True)

print("three listings checked, one model call each")

# the invented clause must have been caught in the third
third = d["analysis"]
assert third["quote_check_summary"]["unverified"] == 1, third["quote_check_summary"]
assert third["clauses"][5]["verdict"] == "unclear", "invented quote must be downgraded"
assert "Applicants must be VAT registered" in third["unconfirmed_blockers"]
assert "Applicants must be VAT registered" not in third["blockers"]
print("invented clause caught, downgraded, and kept out of confirmed blockers")

# --- deadlines ---------------------------------------------------------------
assert a["analysis"]["days_left"] == 2 and a["analysis"]["deadline_status"] == "urgent"
assert b["analysis"]["deadline_status"] == "ok"
assert d["analysis"]["deadline_status"] == "closed"
print("deadlines parsed:", a["analysis"]["days_left"], "/", b["analysis"]["days_left"],
      "/", d["analysis"]["days_left"], "days left")

# --- the queue ---------------------------------------------------------------
q = c.get("/api/queue").json()
assert q["count"] == 3
assert q["closing_within_3_days"] == 1
assert q["unowned"] == 1, q["unowned"]
order = [i["opportunity_name"] for i in q["items"]]
assert order == ["Urgent eligible grant", "Distant eligible grant", "Closed accelerator"], order
print("queue ordered by what needs attention first:", order)
print("  ", q["closing_within_3_days"], "closing within 3 days;", q["unowned"], "with nobody assigned")

# --- the checkpoint ----------------------------------------------------------
dec = c.post("/api/decision", json={"run_id": a["run_id"], "decision": "approved",
                                    "final_pitch": "edited by hand",
                                    "note": "worth it, register first"}).json()
assert dec["submitted_anywhere"] is False
q2 = c.get("/api/queue").json()
assert q2["count"] == 2, "a decided item must leave the queue"

# needs_more_info stays pending, because it is still waiting on a person
c.post("/api/decision", json={"run_id": b["run_id"], "decision": "needs_more_info", "note": "ask John"})
assert c.get("/api/queue").json()["count"] == 2, "needs-more-info must stay in the queue"
print("approved item left the queue; 'needs more info' stayed waiting on a person")

sl = c.get("/api/shortlist").json()
assert sl["count"] == 2
print("decided list holds", sl["count"], "entries with the founder's own note")

print("\nEND-TO-END PIPELINE PASSED")
