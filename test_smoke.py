"""Checks that do not need an API key: quote verification and the HTTP surface."""
import json
from fastapi.testclient import TestClient
import agent, main

SRC = """Applications close on 30 January 2027 at 23:59 WAT.
Applicants must be incorporated companies registered with the Corporate Affairs
Commission (CAC) in Nigeria. The lead founder must be at least 21 years of age.
Teams must have between two and six members."""

def test_quote_checks():
    exact = agent.verify_quote("The lead founder must be at least 21 years of age.", SRC)
    assert exact["status"] == "exact", exact
    curly = agent.verify_quote("Applications close on 30 January 2027 at 23:59 WAT.", SRC)
    assert curly["status"] == "exact", curly
    near = agent.verify_quote("Teams must have between two and six member.", SRC)
    assert near["status"] in ("exact", "near"), near
    fake = agent.verify_quote("Applicants must hold a university degree in engineering.", SRC)
    assert fake["status"] == "unverified", fake
    empty = agent.verify_quote("", SRC)
    assert empty["status"] == "empty"
    print("quote verification: exact/curly/near/unverified/empty all behave")

def test_downgrade():
    analysis = {"clauses": [
        {"category": "founder_age", "requirement": "21+", "verdict": "fail",
         "quote": "The lead founder must be at least 21 years of age.", "blocker": True,
         "reasoning": "Founder is 18."},
        {"category": "sector", "requirement": "Degree required", "verdict": "fail",
         "quote": "Applicants must hold a university degree in engineering.", "blocker": True,
         "reasoning": "Invented clause."},
    ]}
    out = agent.apply_verification(analysis, SRC)
    assert out["clauses"][0]["verdict"] == "fail"
    assert out["clauses"][1]["verdict"] == "unclear", "invented quote must be downgraded"
    assert out["quote_check_summary"]["unverified"] == 1
    assert "deadline" in out["coverage_gaps"]
    assert out["blockers"] == ["21+"], out["blockers"]
    assert out["unconfirmed_blockers"] == ["Degree required"]
    print("unverified clause downgraded; coverage gaps reported:", len(out["coverage_gaps"]))

def test_http():
    c = TestClient(main.app)
    assert c.get("/").status_code == 200
    h = c.get("/api/health").json()
    print("health:", h["ok"], h["providers_configured"])
    r = c.post("/api/analyse", json={"profile": {"country": "Nigeria"}, "source_text": "x" * 50})
    assert r.status_code == 400 and "100 characters" in r.json()["detail"]
    r = c.post("/api/analyse", json={"profile": {}, "source_text": "y" * 500})
    assert r.status_code == 400, r.json()
    r = c.post("/api/decision", json={"run_id": "nope", "decision": "approved"})
    assert r.status_code == 404
    assert c.get("/api/shortlist").json()["count"] == 0
    print("http surface: index, health, validation, 404 and shortlist all correct")

def test_transient_retry():
    """A 503 from the primary is retried once on the same provider."""
    import asyncio, httpx
    calls = {"n": 0}

    async def flaky(prompt):
        calls["n"] += 1
        if calls["n"] == 1:
            raise httpx.HTTPStatusError(
                "overloaded",
                request=httpx.Request("POST", "https://example.invalid"),
                response=httpx.Response(503),
            )
        return '{"clauses": [], "overall": "unclear"}', {"provider": "stub", "model": "stub"}

    agent.RETRY_BACKOFF_SECONDS = (0, 0)
    attempts = []
    out, meta = asyncio.run(agent._call_with_retry("gemini", flaky, "prompt", attempts))
    assert calls["n"] == 2, "a 503 must be retried"
    assert out is not None and attempts[0]["outcome"] == "HTTP 503, retrying"

    # A 429 is a quota, not a blip: no retry.
    calls["n"] = 0

    async def quota(prompt):
        calls["n"] += 1
        raise httpx.HTTPStatusError(
            "quota",
            request=httpx.Request("POST", "https://example.invalid"),
            response=httpx.Response(429),
        )

    attempts = []
    out, _ = asyncio.run(agent._call_with_retry("gemini", quota, "prompt", attempts))
    assert calls["n"] == 1, "a 429 must not be retried"
    assert out is None and "limit reached" in attempts[0]["outcome"]
    print("retry: 503 retried once, 429 not retried")


test_quote_checks(); test_downgrade(); test_transient_retry(); test_http()
print("\nALL SMOKE TESTS PASSED")
