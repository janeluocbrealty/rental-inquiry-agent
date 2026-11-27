# 3-Minute Demo Script — Rental Inquiry Agent

Solo build, Agentware hackathon, Inbox & Calendar track.
One unattended run, from inquiry to booked showing. No accounts, no
install — Python 3.10+, stdlib only.

Total: 3:00. Read the lines in quotes, or say them in your own words.
The commands are the ones that actually run in this repo.

## Before you record (1 minute, off camera)

```bash
cd rental-inquiry-agent
python3 --version          # 3.10+
python3 agent.py --list    # sanity check: 2 listings, 3 inquiries
rm -f traces/*.jsonl outbox/*.txt   # clean run, one fresh trace
```

Have two windows ready: the terminal, and the repo folder open at
`data/listings.json` so you can flash the fictional listing if asked.

The demo data is fully fictional:

- **L-118** — 1-bed / 1-bath, 118 Corbin Ave #5, Jersey City, NJ.
  $1,800/mo, $1,800 deposit, no pets, max 2 occupants, available Sep 1, 2026.
- **L-201** — mock 1-bed, $1,850/mo, pets welcome (not used in the run).

All three inquiries are dated Nov 27, 2026, about L-118.

## 0:00–0:20 — The problem and the promise

Say:

> "A rental agent gets the same four questions on every inquiry —
> move-in date, household size, budget, pets — and then has to check
> fit, share the listing, and get a showing booked. This agent does
> that whole run with no human in the middle, on objective criteria
> only, and it writes every step to a trace log."

On screen: README, or the terminal in the project folder.

## 0:20–1:00 — Run it: Maya, the good fit

Type:

```bash
python3 agent.py --demo
```

Say, while it runs:

> "Three inquiries come in — Maya on Zillow, Jordan on Apartment.com,
> Sam on Zillow Rental Manager. Watch Maya first."

Point to the output as it scrolls:

- `inquiry_received` — Zillow, L-118
- `greet_and_ask` — "I'm Jane's automated assistant", asks move-in,
  household size, budget, pets
- `share_listing` — the 118 Corbin Ave details, $1,800/mo
- `fit_check — GOOD_FIT` — budget $1,900 is above $1,800, no pets,
  move-in Dec 1 is 4 days out, inside the preferred 30-day window
- `booking — BOOKED (simulated, demo mode)` — Saturday Nov 28, 10:00 AM
- `send — SENT (simulated)` — with your real Calendly link:
  https://calendly.com/jane-luo/15min

Say:

> "Maya never waited for me. She got the listing, the fit check, and
> the booking link, and picked a slot."

## 1:00–1:40 — The other two: missing info, and a held no

Keep scrolling in the same run — no second command needed.

**Jordan (INQ-002):**

> "Jordan is missing move-in date and budget, so the agent doesn't
> guess. It says exactly what's missing and asks for just that."

Point to: `fit_check — NEEDS_INFO — missing: move_in_date, budget`

**Sam (INQ-003):**

> "Sam is $900 on an $1,800 listing and has a dog, on a no-pets
> listing. This is the Fair Housing point: the check is only budget,
> move-in date, pets, and max occupants — never family makeup or a
> protected class. And a not-a-fit is never auto-sent."

Point to:

- `fit_check — NOT_A_FIT — held for human approval`
- `send — HELD — not-a-fit draft, needs human approval`

Then read the bottom of the run:

```
Outcomes:
  INQ-001: good_fit
  INQ-002: needs_info — missing info: move_in_date, budget
  INQ-003: not_a_fit_pending_approval — budget $900 is below rent $1800; pets: listing does not allow pets
```

## 1:40–2:20 — Prove it: the trace and the drafts

Type:

```bash
cat traces/run-*.jsonl
cat outbox/INQ-001.txt
cat outbox/INQ-003.txt
```

Say:

> "Every step is in one JSONL trace — what it saw, what it decided,
> which tool it called, and what came back. Same for the drafts in
> `outbox/`. Sam's file literally ends with `[held for human approval
> — not sent]`."

If you only have time for one line, show this one from Maya's trace:

```json
{"inquiry_id": "INQ-001", "step": "fit_check", "decision": "GOOD_FIT — sent calendar link", "tool_called": "calendar_link", "result": {"link": "https://calendly.com/jane-luo/15min", "slot": "Saturday Nov 28, 10:00 AM", "window": "move-in in 4 days — within preferred 30-day window"}}
```

## 2:20–2:45 — Draft mode and the kill switch

Say:

> "Draft mode is the default. Outside demo mode, replies are written
> to `outbox/` and not sent until a human approves. And there's one
> action that stops everything, mid-run."

Type:

```bash
touch STOP && python3 agent.py --demo
rm STOP
```

Point to: `Kill switch active (STOP file or AGENT_KILL_SWITCH=1). Nothing ran.`

## 2:45–3:00 — Close

Say:

> "That's it. No scraping — listings are entered manually. No
> Facebook outreach. No auto-rejections. Clone it, copy `.env.example`
> to `.env`, run `python3 agent.py --demo`, and it works with no
> accounts. The code is in the repo linked below."

Stop recording. Do not add a tour of the code — the trace already
proves the run.

## If something goes wrong on camera

- **Command not found / wrong folder:** `cd rental-inquiry-agent`
  first, then re-run. The demo is idempotent — run it again.
- **Old trace in the way:** the `cat traces/run-*.jsonl` step shows
  every run in the folder. Delete old ones first with
  `rm -f traces/*.jsonl` and re-run, so only the fresh run shows.
- **You run out of time:** cut the kill-switch section (2:20–2:45)
  and close at 2:20. Keep Maya, Jordan, Sam, and the trace — those
  four are the demo.

## 60-second cutdown (if the judges ask for it)

0:00 "One run, three inquiries, no human in the middle."
0:10 `python3 agent.py --demo` — Maya books Saturday 10 AM.
0:30 Jordan: asked for the two missing answers. Sam: held, never sent.
0:45 `cat traces/run-*.jsonl` — every step logged.
0:55 "Draft by default, kill switch with one file, no scraping, no Facebook."
