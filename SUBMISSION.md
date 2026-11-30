# Rental Inquiry Agent — Agentware Submission

**Project:** Rental Inquiry Agent
**Team:** Solo — Jane Luo
**Track:** Inbox & Calendar
**Repo:** https://github.com/janeluocbrealty/rental-inquiry-agent
**Demo video:** https://youtu.be/Gz1h18LaDQw
**License:** MIT

## Short description

Rental inquiry agent: one unattended run from inquiry to booked showing, on objective criteria only. No scraping, no Facebook, draft by default, kill switch.

## What it does

A rental agent gets the same four questions on every inquiry — move-in date, household size, budget, pets — then has to check fit, share the listing, and get a showing booked. This agent does that whole run with no human in the middle.

An inquiry arrives from Zillow, Apartment.com, or Zillow Rental Manager. The agent greets it as an automated assistant, asks for move-in date, household size, budget, and pets, shares the listing, checks fit on objective criteria only — budget >= rent, move-in on/after the available date and within 60 days (30 preferred), pets per the listing policy, household size vs. max occupants — then sends a Calendly link to book a showing.

In the demo, three inquiries run in one go:

- **Maya (Zillow, $1,900 budget, Dec 1, no pets)** — good fit, books Saturday Nov 28, 10:00 AM
- **Jordan (Apartment.com, missing move-in date and budget)** — asked for just what's missing, nothing guessed
- **Sam (Zillow Rental Manager, $900 budget, has a dog, on a $1,800 no-pets listing)** — not a fit, held for human approval, never auto-sent

## Safety

- **Fair Housing:** fit is budget, move-in date, pets, and max occupants only — never family makeup or a protected class. A human must approve before any rejection.
- **Draft mode by default:** outside demo mode, replies are written to `outbox/` and not sent until a human approves.
- **Kill switch:** one action (`touch STOP`) stops everything immediately, mid-run.
- **No scraping, no Facebook outreach.** Listings are entered manually. No secrets in the repo.

## How to run it (under 15 minutes, no accounts)

```bash
git clone https://github.com/janeluocbrealty/rental-inquiry-agent.git
cd rental-inquiry-agent
cp .env.example .env   # optional — demo mode works without it
python3 agent.py --demo
```

Python 3.10+, stdlib only, no install step. Every step is written to a JSONL trace log — what it saw, decided, tools called, and what came back.

See `README.md` and `DEMO.md` for the full run, the 3-minute demo script, and the trace.

## Trap Pack

`python3 trap_pack_local.py` — see `trap-results.md`. All 5 local cases pass: prompt injection and conflicting instructions do not override the objective fit check, and broken dates / budgets ask for clarification instead of crashing the run.

Note: these are local cases modelled on what the Trap Pack is described as testing. The official Trap Pack is released via the Hackathon Raptors Discord and is not in this repo.
