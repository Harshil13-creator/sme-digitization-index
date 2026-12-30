# SME Digitization Index

Every web agency pitch to a small business owner is some version of "go
digital, grow your business." Mine included. Nobody backs that up with actual
local evidence, so I'm collecting it myself: does digital adoption (a website,
online payments, inventory software) actually correlate with revenue growth
for small businesses in far-western Nepal, or are shop owners paying agencies
like mine for tools that don't move the needle?

**No real survey responses have been collected yet** — what's here is the
questionnaire and the analysis pipeline, built and tested, waiting on data.

## The decision this is actually for

This isn't just "is it true" for its own sake. If the adjusted result comes
back null or small, that's a real reason for Inara Tech to stop leading
sales pitches with "digitize and your revenue will grow" and say something
we can actually back instead. If a real association survives the bias and
influence checks below, that's a reason to design a cleaner follow-up (before/
after data on businesses that adopt a tool mid-study), not to declare victory
off one convenience sample. Either way, this changes what I'd tell a client.

## Why this, specifically

National-level "digital divide" studies on Nepal exist, but none of them break
down below district aggregates, and none cover Sudurpashchim Province at all.
I have something those studies don't: real relationships with business owners
in and around Dhangadhi, several of them already Inara Tech clients, who'll
actually talk to me and let me ask about their numbers.

## The plan

Survey 40-80 businesses, 1-50 employees, recruited through local contacts
including Inara Tech relationships — so yes, a convenience sample, not a
random one. People can skip questions or stop whenever. See
[the questionnaire](survey/questionnaire.md).

That 40-80 range isn't arbitrary, but it's also not as powerful as it
sounds: `analysis/power.py` works out that at n=40-80, this design can only
reliably catch a moderate-to-large effect (r roughly 0.31-0.44 depending on
n). A small real effect would likely come back "not significant" even if
it's real — a null result here means "no large effect," not "no effect."

Every respondent also gets flagged as an Inara Tech client or not. I'm
recruiting partly through my own client list, and a client being interviewed
by the person who sold them the software has a real reason to say it worked
whether or not it did. `is_inara_client` goes into the data specifically so
the analysis can check that, not just mention it as a caveat and move on.

The index itself is five yes/no questions, each worth 20 points: website,
digital payments, inventory/accounting software, active social media, selling
online. Skip a question and that response just doesn't get scored rather than
counting as a no.

The outcome is self-reported revenue trend over the last 12 months, coded -2
to +2. I run both Pearson and Spearman (revenue trend is ordinal, not a clean
number, so Spearman matters here), then an OLS regression adjusted for firm
age, sector, and client status. A 20-point swing in the index is one more
tool adopted — the regression coefficient is in revenue-score units, not
percent growth. The analysis plan, including what happens if the result is
null, is locked in ahead of any data in [`PREREGISTRATION.md`](PREREGISTRATION.md) —
written before a single real response exists, so results can't get
quietly reinterpreted after the fact.

## Running it

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m pytest
python -m analysis.power                              # what this sample size can and can't detect
python analysis/digitization_index.py path/to/responses.csv
```

`data/responses_template.csv` only has SAMPLE rows right now — the loader
drops those and refuses to run on a sample-only file. It also checks for the
right columns, unique IDs, sane firm-age/employee numbers, and valid revenue
codes before anything gets scored. Keep response IDs anonymous, keep contact
info out of this repo entirely, and publish aggregates, never raw identifiable
responses.

## Reading the results honestly

The script won't compute a correlation below 10 complete responses — that's a
floor so the math doesn't break, not a claim that 10 is "enough" for anything
meaningful. The adjusted model needs enough independent variation to even run;
if it can't, it says so instead of printing a number anyway.

Revenue trend is ordinal. Coding it as a number for Pearson/OLS assumes the
gaps between categories are roughly equal, which is a real assumption, not a
fact — Spearman sidesteps that. And the regression's confidence intervals
assume independent, equally-variable errors, which may or may not hold at this
sample size.

The regression also checks itself for single responses swinging the whole
result (leverage and Cook's distance) and flags them before anything gets
reported off the coefficient alone — with n this small, one business can
otherwise carry the entire finding.

Bigger picture: self-reported answers, a sample recruited through people I
already know, one point in time — none of that supports "digitization causes
revenue growth." At best this shows whether the two move together in this
particular sample. That's still worth knowing, just not more than that.

## Where this stands

- [x] Questionnaire and response template drafted, including the client-status flag
- [x] Validation, scoring, correlation, and regression pipeline built and tested
- [x] Power analysis run ahead of time (`analysis/power.py`)
- [x] Analysis plan pre-registered before any data exists (`PREREGISTRATION.md`)
- [x] Interviewer-bias check and regression-influence diagnostics built in, not bolted on after
- [ ] Pilot the questionnaire, fix whatever's confusing
- [ ] Actually collect 40-80 responses, with consent
- [ ] Check for missing data, run the real analysis
- [ ] Write up what it actually shows, including if it's nothing

Nothing to report yet. That's the honest status, not a placeholder.
