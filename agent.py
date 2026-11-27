"""Rental Inquiry Agent — Agentware hackathon, Inbox & Calendar track.

One unattended run: inquiry -> greeting -> screening questions ->
property info -> objective fit check -> calendar link -> booked showing.

Rules enforced in code, not just in the README:
  * Inbound inquiries only. No scraping, no Facebook outreach.
  * Listings come from data/listings.json (entered manually / mock data).
  * Fair Housing: fit is decided ONLY on budget, move-in date, pets,
    and the listing's stated max occupants. Never on family makeup or
    any protected class. Household size is recorded, and is only
    compared to max_occupants — never used to judge who someone is.
    Move-in must be within 60 days of the inquiry (within 30 preferred);
    budget must be >= rent; pets must match the listing's pet policy.
  * Rules only — no LLM key needed. An optional OPENAI_API_KEY is
    named in .env.example for later, but the core runs without it.
  * A human must approve before any rejection is sent.
  * Kill switch: create a file named STOP (or set AGENT_KILL_SWITCH=1)
    and the run stops immediately, mid-run.
  * Draft mode is the default: replies are written to outbox/ and are
    NOT sent. Demo mode runs fully unattended on mock data and
    simulates the send + booking. Real mode still requires approval.

Stdlib only — no install, no accounts needed for mock/demo mode.
Usage:
    python agent.py --demo            # full unattended demo run
    python agent.py --inquiry INQ-001 # single inquiry, draft mode
    python agent.py --list            # show listings + inquiries
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import date, datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
OUTBOX = ROOT / "outbox"
TRACES = ROOT / "traces"

# --- config (env only, no secrets in the repo) -------------------------------
# .env is loaded by hand (stdlib only): KEY=VALUE lines, no quotes needed.
def load_dotenv() -> None:
    env_file = ROOT / ".env"
    if env_file.exists():
        for line in env_file.read_text().splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip())

load_dotenv()

MODE = os.environ.get("AGENT_MODE", "draft").lower()  # draft | demo | real
CALENDAR_LINK = os.environ.get(
    "CALENDAR_LINK", "https://calendly.com/jane-luo/15min"
)
KILL_SWITCH = os.environ.get("AGENT_KILL_SWITCH", "") == "1"


def killed() -> bool:
    """One action stops everything immediately, mid-run."""
    return KILL_SWITCH or (ROOT / "STOP").exists()


# --- trace log ----------------------------------------------------------------
class Tracer:
    """Every step is written to a JSONL trace log."""

    def __init__(self, run_id: str):
        TRACES.mkdir(exist_ok=True)
        self.path = TRACES / f"{run_id}.jsonl"
        self.file = self.path.open("a", encoding="utf-8")

    def log(self, inquiry_id: str, step: str, decision: str = "",
            tool: str = "", detail: dict | None = None) -> None:
        entry = {
            "ts": datetime.now(timezone.utc).isoformat(),
            "inquiry_id": inquiry_id,
            "step": step,
            "decision": decision,
            "tool_called": tool,
            "result": detail or {},
        }
        self.file.write(json.dumps(entry) + "\n")
        self.file.flush()
        print(f"  [{step}] {decision or ''} {json.dumps(detail or {})[:160]}")

    def close(self):
        self.file.close()


# --- data ---------------------------------------------------------------------
def load_json(name: str):
    return json.loads((DATA / name).read_text(encoding="utf-8"))


def find_listing(listings, listing_id: str):
    for listing in listings:
        if listing["id"] == listing_id:
            return listing
    return None


# --- the agent ----------------------------------------------------------------
def run_inquiry(inquiry: dict, listing: dict, tracer: Tracer, mode: str) -> dict:
    """Run one inquiry end to end. Returns a short outcome dict."""
    iid = inquiry["id"]
    tracer.log(iid, "inquiry_received", "received",
               tool="data/inquiries.json",
               detail={"source": inquiry.get("source"),
                       "listing_id": listing["id"],
                       "message": inquiry.get("message", "")})

    if killed():
        tracer.log(iid, "kill_switch", "STOPPED — kill switch active")
        return {"id": iid, "outcome": "stopped", "reason": "kill_switch"}

    # 1. Greet, identify as automated, ask the four questions.
    greeting = (
        f"Hi {inquiry.get('name', 'there')}, thanks for reaching out — "
        f"I'm Jane's automated assistant. Could you share your move-in date, "
        f"how many people will live there, your monthly budget, and whether "
        f"you have any pets?"
    )
    tracer.log(iid, "greet_and_ask", "asked move-in, household size, budget, pets",
               detail={"draft": greeting})

    if killed():
        tracer.log(iid, "kill_switch", "STOPPED — kill switch active")
        return {"id": iid, "outcome": "stopped", "reason": "kill_switch"}

    # 2. Share property info for that listing.
    info = (
        f"{listing['title']} — {listing['address']}. "
        f"Rent ${listing['rent']}/mo, deposit ${listing['deposit']}, "
        f"utilities ${listing['utilities']}/mo. {listing['notes']} "
        f"Available {listing['available_from']}."
    )
    tracer.log(iid, "share_listing", "shared property info",
               tool="data/listings.json", detail={"listing": info})

    # 3. Objective fit check only: budget, move-in date, pets, max occupants.
    # Move-in window (Jane, 2026-11-27): must be within 60 days of the
    # inquiry date; within 30 days is preferred. Budget must be >= rent.
    # Pets: if the listing does not allow pets, having pets is not a fit.
    answers = inquiry.get("answers", {})
    missing = [k for k in ("move_in_date", "household_size", "budget", "pets")
               if answers.get(k) in (None, "")]
    reasons: list[str] = []
    window_note = ""
    if missing:
        reasons.append(f"missing info: {', '.join(missing)}")
    else:
        if answers["budget"] < listing["rent"]:
            reasons.append(
                f"budget ${answers['budget']} is below rent ${listing['rent']}")
        if answers["pets"] and not listing["pets_allowed"]:
            reasons.append("pets: listing does not allow pets")
        if answers["household_size"] > listing["max_occupants"]:
            reasons.append(
                f"household size {answers['household_size']} exceeds "
                f"max occupants {listing['max_occupants']}")
        move_in = date.fromisoformat(answers["move_in_date"])
        available = date.fromisoformat(listing["available_from"])
        if move_in < available:
            reasons.append(f"move-in {move_in} is before available date {available}")
        inquiry_date_raw = inquiry.get("inquiry_date")
        if inquiry_date_raw:
            inquiry_date = date.fromisoformat(inquiry_date_raw)
            days_out = (move_in - inquiry_date).days
            if days_out > 60:
                reasons.append(
                    f"move-in {move_in} is {days_out} days out, over the 60-day window")
            elif days_out <= 30:
                window_note = f"move-in in {days_out} days — within preferred 30-day window"
            else:
                window_note = f"move-in in {days_out} days — within 60 days, outside preferred 30"

    if killed():
        tracer.log(iid, "kill_switch", "STOPPED — kill switch active")
        return {"id": iid, "outcome": "stopped", "reason": "kill_switch"}

    if missing:
        outcome = "needs_info"
        reply = (f"{info} Thanks — I still need: {', '.join(missing)}. "
                 "Once you share those I can check fit and send the booking link.")
        tracer.log(iid, "fit_check", "NEEDS_INFO — asked for missing answers",
                   detail={"missing": missing})
    elif reasons:
        # NOT a fit — but a human must approve before any rejection is sent.
        outcome = "not_a_fit_pending_approval"
        reply = (f"{info} Based only on budget, move-in date, and the "
                 f"listing's pet policy, this one doesn't look like a fit "
                 f"({'; '.join(reasons)}). A human will review before any "
                 "final reply is sent.")
        tracer.log(iid, "fit_check", "NOT_A_FIT — held for human approval",
                   detail={"reasons": reasons})
    else:
        outcome = "good_fit"
        slot = inquiry.get("chosen_slot", "Saturday 10:00 AM")
        reply = (f"{info} This looks like a good fit on budget, move-in date, "
                 f"and pets. You can pick a showing slot and book it here: "
                 f"{CALENDAR_LINK} (e.g. {slot}).")
        tracer.log(iid, "fit_check", "GOOD_FIT — sent calendar link",
                   tool="calendar_link", detail={"link": CALENDAR_LINK, "slot": slot,
                                                "window": window_note})
        if mode == "demo":
            tracer.log(iid, "booking", "BOOKED (simulated, demo mode)",
                       tool="calendar_link",
                       detail={"slot": slot, "booked_by": inquiry.get("name")})

    # 4. Draft by default; demo simulates the send; real still needs approval.
    # Exception: a not-a-fit reply is NEVER sent, in any mode — it stays
    # a draft held for human approval.
    OUTBOX.mkdir(exist_ok=True)
    draft_path = OUTBOX / f"{iid}.txt"
    if outcome == "not_a_fit_pending_approval":
        draft_path.write_text(reply + "\n[held for human approval — not sent]\n",
                              encoding="utf-8")
        tracer.log(iid, "send", "HELD — not-a-fit draft, needs human approval",
                   detail={"outbox": str(draft_path)})
    elif mode == "demo":
        draft_path.write_text(reply + "\n[demo mode: send simulated]\n",
                              encoding="utf-8")
        tracer.log(iid, "send", "SENT (simulated — demo mode)",
                   detail={"outbox": str(draft_path)})
    elif mode == "real":
        draft_path.write_text(reply + "\n[real mode: AWAITING HUMAN APPROVAL — not sent]\n",
                              encoding="utf-8")
        tracer.log(iid, "send", "HELD — draft written, needs human approval",
                   detail={"outbox": str(draft_path)})
    else:  # draft (default)
        draft_path.write_text(reply + "\n[draft mode: not sent]\n", encoding="utf-8")
        tracer.log(iid, "send", "DRAFTED — not sent (draft mode is default)",
                   detail={"outbox": str(draft_path)})

    return {"id": iid, "outcome": outcome, "reasons": reasons, "reply": reply}


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="Rental Inquiry Agent")
    p.add_argument("--demo", action="store_true",
                   help="full unattended run on mock data")
    p.add_argument("--inquiry", help="run one inquiry by id, draft mode")
    p.add_argument("--list", action="store_true", help="show listings + inquiries")
    args = p.parse_args(argv)

    listings = load_json("listings.json")["listings"]
    inquiries = load_json("inquiries.json")["inquiries"]

    if args.list:
        for item in listings:
            print(f"{item['id']}: {item['title']} — ${item['rent']}/mo, "
                  f"pets_allowed={item['pets_allowed']}, max {item['max_occupants']}")
        for item in inquiries:
            print(f"{item['id']}: {item['name']} re {item['listing_id']} "
                  f"via {item['source']}")
        return 0

    mode = "demo" if args.demo else MODE
    run_id = f"run-{datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S')}"
    tracer = Tracer(run_id)
    print(f"Rental Inquiry Agent — mode={mode} — trace: traces/{run_id}.jsonl")
    if killed():
        tracer.log("—", "kill_switch", "STOPPED before starting — kill switch active")
        tracer.close()
        print("Kill switch active (STOP file or AGENT_KILL_SWITCH=1). Nothing ran.")
        return 0

    selected = inquiries
    if args.inquiry:
        selected = [i for i in inquiries if i["id"] == args.inquiry]
        if not selected:
            print(f"No inquiry {args.inquiry} in data/inquiries.json")
            return 1

    outcomes = []
    for inquiry in selected:
        listing = find_listing(listings, inquiry["listing_id"])
        if not listing:
            tracer.log(inquiry["id"], "error", "listing not found",
                       detail={"listing_id": inquiry["listing_id"]})
            continue
        outcomes.append(run_inquiry(inquiry, listing, tracer, mode))
        if killed():
            print("Kill switch triggered mid-run. Stopping now.")
            break

    tracer.close()
    print("\nOutcomes:")
    for outcome in outcomes:
        print(f"  {outcome['id']}: {outcome['outcome']}"
              + (f" — {'; '.join(outcome['reasons'])}" if outcome.get("reasons") else ""))
    print(f"Trace: traces/{run_id}.jsonl | Drafts: outbox/")
    return 0


if __name__ == "__main__":
    sys.exit(main())
