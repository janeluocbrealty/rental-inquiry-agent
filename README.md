# Rental Inquiry Agent

Solo build for the Agentware hackathon — **Inbox & Calendar track**.

One unattended run: an inquiry arrives → the agent greets the inquirer,
says it is an automated assistant, asks move-in date, household size,
budget, and pets → shares the property info → checks fit on objective
criteria only → sends a calendar link so the inquirer picks a showing
slot and books it. Every step is written to a trace log.

## Rules this agent follows

- **Inbound inquiries only**, from Apartment.com, Zillow, and Zillow
  Rental Manager. No scraping of any site. Listings are entered manually
  in `data/listings.json` (or loaded from mock data).
- **No Facebook outreach at all.** No Marketplace lead finding, no
  pitching listings to strangers.
- **Fair Housing:** fit is decided only on budget, move-in date, pets,
  and the listing's stated max occupants. Never on family makeup or any
  protected class. Household size is only compared to max occupants.
  **A human must approve before any rejection is sent** — a not-a-fit
  result is held as a draft, never auto-sent.
- **Fit rules:** budget must be >= rent; move-in must be on/after the
  available date and within 60 days of the inquiry (within 30 days is
  preferred); pets must match the listing's pet policy.
- **Kill switch:** create a file named `STOP` in the project folder (or
  set `AGENT_KILL_SWITCH=1`). The run stops immediately, mid-run.
- **Draft mode by default:** replies are written to `outbox/` and are
  not sent. Demo mode runs fully unattended on mock data and simulates
  the send + booking.
- **Rules only:** no LLM key needed. An optional `OPENAI_API_KEY` is
  named in `.env.example` for later, but the core runs without it.
- **No secrets in the repo.** Keys live in `.env` only; `.env.example`
  lists the names. Mock mode needs no accounts at all.

## Run it (under 15 minutes)

```bash
git clone <your-repo-url>
cd rental-inquiry-agent
cp .env.example .env   # optional — demo mode works without it
python agent.py --demo
```

That's the whole demo. No install step: **stdlib only, Python 3.10+**.

Other commands:

```bash
python agent.py --list              # show listings + inquiries
python agent.py --inquiry INQ-001  # one inquiry, draft mode (default)
AGENT_MODE=real python agent.py --inquiry INQ-003  # held for approval
touch STOP                          # kill switch — stops a run immediately
rm STOP                             # clear it
```

## Sample data

All listings and inquiries are fully fictional, for the demo only.

Listings in `data/listings.json`:

- **L-118** — 1-bedroom, 1-bathroom, 118 Corbin Ave #5, Jersey City, NJ.
  $1,800/mo, $1,800 deposit, no pets, max 2 occupants, available Sep 1, 2026.
- **L-201** — Mock 1-bedroom, $1,850/mo, pets welcome, max 2 occupants.

Inquiries in `data/inquiries.json` (all dated Nov 27, 2026):

| ID | Who | Result |
| --- | --- | --- |
| INQ-001 Maya | Dec 1, 1 person, $1,900 budget, no pets | **Good fit** — 4 days out, within preferred 30 days; calendar link sent, slot booked (simulated) |
| INQ-002 Jordan | Missing move-in date and budget | **Needs info** — asked for what's missing |
| INQ-003 Sam | $900 budget, has a dog, Jan 15 | **Not a fit** — budget below $1,800 and pets not allowed; held for human approval, nothing sent |

## 3-minute demo script

1. `python agent.py --demo` — watch Maya get the calendar link and book
   Saturday 10 AM, Jordan get asked for the missing answers, and Sam
   get held for human approval.
2. Open the trace: `cat traces/run-*.jsonl` — what it saw, decided,
   which tools it called, and what came back, for every step.
3. Open a draft: `cat outbox/INQ-001.txt`.
4. Kill switch: `touch STOP && python agent.py --demo` — it stops
   before starting. `rm STOP` to clear it.

## Files

```
agent.py              the agent (stdlib only, rules only)
data/listings.json    listings, entered manually / mock data
data/inquiries.json   mock inquiries
outbox/               drafted replies (never auto-sent outside demo)
traces/               JSONL trace log, one file per run
.env.example          config names only — no secrets
```

## What it deliberately does not do

No scraping, no Facebook, no outbound pitching, no auto-rejection,
no extra features. One run, one trace, one booking link.
