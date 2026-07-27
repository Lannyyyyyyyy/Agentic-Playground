#!/usr/bin/env python3
"""
LLM explainer layer — turns a grounded insight JSON into conversational narrative.

Design (phase 2 of the agent):
  * The DETERMINISTIC engine already computed exact, reconciled numbers + the factor
    waterfall. The LLM's ONLY job is to rephrase that into warm, plain-language prose.
  * Anti-hallucination is enforced two ways:
      1. temperature=0 + a strict prompt that forbids inventing/altering numbers.
      2. A post-generation NUMBER-VERIFICATION check: every dollar figure in the
         model's output must appear in the source insight JSON, else we reject and
         fall back to the deterministic template (never ship an unverifiable number).
  * The confidence flag GATES generation:
      - high   -> narrate normally
      - medium -> narrate WITH an explicit "approximate" caveat
      - low    -> do NOT narrate; return a safe fallback (route for review)

Model: Intuit internal gateway, Anthropic-compatible, via LangChain ChatOpenAI
(model="anthropic.claude-opus-4-6-v1", temperature=0). The live call lives behind
call_llm(); the default is an offline deterministic mock so this runs with no gateway.

<LINE REDACTED FOR PUBLIC CLONE>
reach an APPROVED internal LLM endpoint — never an external API.

Usage:
  python3 explain_insight.py --insight path/to/insight.json            # one customer
  python3 explain_insight.py --insights DIR --out DIR                   # batch
  EXPLAINER_BACKEND=llm  python3 explain_insight.py ...                 # use real gateway
  (default backend=mock: deterministic offline rephrase, no network)
"""
from __future__ import annotations
import argparse, json, os, re
from pathlib import Path

# --------------------------------------------------------------------------------------
# 1. Confidence gate
# --------------------------------------------------------------------------------------
def gate(insight):
    """Return (action, caveat) based on the engine's confidence level."""
    level = (insight.get("confidence", {}) or {}).get("level", "unknown")
    if level == "high":
        return "narrate", ""
    if level == "medium":
        return "narrate", ("Note: a few details of this return are approximate, so the exact "
                           "dollar amounts may shift slightly — the overall story holds.")
    # low / unknown -> do not let the LLM narrate an untrustworthy reconstruction
    return "suppress", ""


# --------------------------------------------------------------------------------------
# 2. Grounding prompt
# --------------------------------------------------------------------------------------
SYSTEM_PROMPT = (
    "You are a TurboTax Full Service assistant explaining, in warm plain language, why a "
    "customer's tax refund or balance due changed from 2024 to 2025.\n"
    "STRICT RULES:\n"
    "1. Use ONLY the numbers provided in the JSON. Never invent, estimate, round differently, "
    "or compute new dollar amounts. Every dollar figure you write MUST appear verbatim in the JSON.\n"
    "2. Do not give tax advice or speculate beyond what the data states.\n"
    "3. Lead with what happened (the story), using the dollar amounts as supporting evidence.\n"
    "4. Keep it concise: a 2-3 sentence summary, then the key drivers as short bullets.\n"
    "5. Be encouraging and clear; avoid jargon (explain terms like 'NIIT' in plain words).\n"
    "If a caveat is provided, include it naturally at the end."
)

def build_prompt(insight, caveat):
    """Construct the user message: the grounded facts the model may use."""
    # Hand the model a compact, explicit fact sheet (not the whole raw JSON) so the
    # numbers it's allowed to use are unambiguous.
    o = insight["outcome"]
    facts = {
        "outcome_2024": o["2024"], "outcome_2025": o["2025"],
        "net_change": o["change"],
        "filing_status": insight.get("filing_status", {}),
        "life_events": insight.get("life_events", {}),
        "income": insight.get("income", {}),
        "deduction_explanation": insight.get("deduction", {}).get("explanation", ""),
        "credits_explanation": insight.get("credits_applied", {}).get("explanation", ""),
        "drivers": [
            {"what_happened": f["what_happened"], "impact_on_refund": f["impact_on_refund"]}
            for f in insight.get("what_changed", {}).get("factors", [])
        ],
    }
    msg = ("Write the explanation for this customer using ONLY these facts and numbers:\n\n"
           + json.dumps(facts, indent=2))
    if caveat:
        msg += f"\n\nInclude this caveat at the end: \"{caveat}\""
    return msg


# --------------------------------------------------------------------------------------
# 3. Model call — live (Opus 4.6 via gateway) or offline mock
# --------------------------------------------------------------------------------------
def call_llm(system_prompt, user_msg):
    """
    Backend selector. EXPLAINER_BACKEND=llm uses the real Intuit gateway; anything
    else (default) uses the deterministic offline mock. Keeping the live call behind
    this one function means the whole pipeline is testable without the gateway, and
    swapping providers touches exactly one place.
    """
    backend = os.environ.get("EXPLAINER_BACKEND", "mock")
    if backend == "llm":
        return _call_llm_gateway(system_prompt, user_msg)
    return _mock_llm(user_msg)


def _call_llm_gateway(system_prompt, user_msg):
    """
    Live call to Intuit's internal Anthropic-compatible gateway via LangChain.
    base_url comes from env (LLM_BASE_URL) — never hardcode the endpoint.
    """
    from langchain_openai import ChatOpenAI  # imported lazily so mock path has no dep
    from langchain_core.messages import SystemMessage, HumanMessage
    base_url = os.environ["LLM_BASE_URL"]  # set per environment
    llm = ChatOpenAI(
        api_key=os.environ.get("LLM_API_KEY", "anything"),
        model="anthropic.claude-opus-4-6-v1",
        base_url=base_url,
        temperature=0,
        max_tokens=4000,
        max_retries=0,
    )
    resp = llm.invoke([SystemMessage(content=system_prompt), HumanMessage(content=user_msg)])
    return resp.content


def _mock_llm(user_msg):
    """
    Deterministic offline 'LLM': assembles a readable narrative from the fact sheet
    using only the provided numbers. Lets the full pipeline (gating + verification)
    run with no network, and is itself hallucination-free by construction.
    """
    facts = json.loads(user_msg.split("\n\n", 1)[1].split("\n\nInclude this caveat")[0])
    o25, o24 = facts["outcome_2025"], facts["outcome_2024"]
    def m(x):
        return ("-$" if (x or 0) < 0 else "$") + f"{abs(x or 0):,.0f}"
    def lbl(o):
        return "a refund of " + m(o["amount"]) if o["label"] == "refund" else (
               "a balance due of " + m(o["amount"]) if o["label"] == "owe" else "an even result")
    lines = [f"Your bottom line went from {lbl(o24)} in 2024 to {lbl(o25)} in 2025 "
             f"(a change of {m(facts['net_change'])}). Here's what drove it:"]
    for d in facts["drivers"][:5]:
        lines.append(f"• {d['what_happened']} ({'+' if d['impact_on_refund']>=0 else '−'}{m(abs(d['impact_on_refund']))})")
    if facts.get("credits_explanation"):
        lines.append(facts["credits_explanation"])
    caveat = ""
    if "Include this caveat at the end:" in user_msg:
        caveat = user_msg.split('Include this caveat at the end:', 1)[1].strip().strip('"')
        lines.append(caveat)
    return "\n".join(lines)


# --------------------------------------------------------------------------------------
# 4. Number-verification guard (the hard anti-hallucination check)
# --------------------------------------------------------------------------------------
# Only verify tokens explicitly marked as MONEY (have a $ sign). Narratives always
# write dollar amounts with '$', so incidental numbers — years (2025), counts
# (3 dependents), percentages — are correctly exempt and don't cause false rejects.
_MONEY_RE = re.compile(r"-?\$\s?\d[\d,]*(?:\.\d+)?")

def _normalize_money(tok):
    """Extract the integer dollar magnitude from a token like '$1,234' or '-$1,234.00'."""
    digits = re.sub(r"[^\d]", "", tok.split(".")[0])
    return digits if digits else None

def collect_allowed_numbers(insight):
    """Every dollar magnitude that legitimately appears in the source insight."""
    allowed = set()
    def walk(v):
        if isinstance(v, (int, float)):
            allowed.add(str(abs(int(round(v)))))
        elif isinstance(v, dict):
            for x in v.values(): walk(x)
        elif isinstance(v, list):
            for x in v: walk(x)
    walk(insight)
    return allowed

def verify_numbers(text, insight, tolerance=2):
    """
    Return list of unverifiable dollar figures: any money token in `text` whose
    magnitude isn't within `tolerance` of some allowed source number (tolerance
    absorbs rounding like $1,234 vs $1,235). Empty list = clean.
    """
    allowed = collect_allowed_numbers(insight)
    allowed_ints = {int(a) for a in allowed if a.isdigit()}
    bad = []
    for tok in _MONEY_RE.findall(text):
        mag = _normalize_money(tok)
        if mag is None or mag == "":
            continue
        n = int(mag)
        if n == 0:
            continue
        if not any(abs(n - a) <= tolerance for a in allowed_ints):
            bad.append(tok.strip())
    return bad


# --------------------------------------------------------------------------------------
# Orchestration
# --------------------------------------------------------------------------------------
def deterministic_fallback(insight):
    """The engine's own templated headline + drivers — always number-safe."""
    return insight.get("headline", "Your tax outcome changed year over year.")

def explain(insight):
    """
    Produce {narrative, source, confidence, suppressed} for one insight.
    Gating + generation + verification, with safe fallback.
    """
    level = (insight.get("confidence", {}) or {}).get("level", "unknown")
    action, caveat = gate(insight)
    if action == "suppress":
        return {"narrative": None, "source": "suppressed_low_confidence",
                "confidence": level, "suppressed": True}

    prompt = build_prompt(insight, caveat)
    try:
        text = call_llm(SYSTEM_PROMPT, prompt)
    except Exception as e:  # gateway/network failure -> safe fallback
        return {"narrative": deterministic_fallback(insight), "source": f"fallback_error:{type(e).__name__}",
                "confidence": level, "suppressed": False}

    bad = verify_numbers(text, insight)
    if bad:
        # Hallucinated/altered number -> reject the LLM text, ship the safe template.
        return {"narrative": deterministic_fallback(insight),
                "source": "fallback_unverified_numbers", "unverified": bad,
                "confidence": level, "suppressed": False}
    return {"narrative": text, "source": "llm_verified", "confidence": level, "suppressed": False}


def main():
    ap = argparse.ArgumentParser(description="LLM explainer for insight JSON (grounded + verified).")
    ap.add_argument("--insight", help="Single insight JSON file.")
    ap.add_argument("--insights", help="Directory of insight JSON (batch).")
    ap.add_argument("--out", help="Output dir for batch narratives (.txt + .json).")
    args = ap.parse_args()

    if args.insight:
        ins = json.loads(Path(args.insight).read_text())
        res = explain(ins)
        print(json.dumps(res, indent=2))
        return

    if args.insights:
        outdir = Path(args.out or "explanations"); outdir.mkdir(parents=True, exist_ok=True)
        from collections import Counter
        tally = Counter()
        for f in sorted(Path(args.insights).glob("*.json")):
            ins = json.loads(f.read_text())
            res = explain(ins)
            tally[res["source"]] += 1
            (outdir / f"{f.stem}.json").write_text(json.dumps(res, indent=2))
            if res["narrative"]:
                (outdir / f"{f.stem}.txt").write_text(res["narrative"])
        print("explainer results:", dict(tally))
        return
    ap.error("provide --insight or --insights")


if __name__ == "__main__":
    main()
