# SME Digitization Index: Sudurpashchim Province, Nepal

Every web agency pitch to a small business owner is some version of "go digital, grow your
business." Mine included. Nobody backs that up with actual local evidence, so I'm collecting
it myself: does digital adoption (a website, online payments, inventory software) actually
correlate with revenue growth for small businesses in far-western Nepal, or are shop owners
paying agencies like mine for tools that don't move the needle?

## Why this, specifically

National-level "digital divide" studies on Nepal exist, but none of them break down below
district aggregates, and none cover Sudurpashchim Province at all. I have something those
studies don't: real relationships with business owners in and around Dhangadhi, several of
them already Inara Tech clients, who'll actually talk to me and let me ask about their numbers.

## Method

1. Survey 40 to 80 small businesses (retail, trade, agro, services) in Dhangadhi and
   Sudurpashchim on:
   - current digitization level (website, digital payments, inventory/accounting software,
     active social media), see `survey/questionnaire.md`
   - self-reported revenue trend over the last 12 months
   - basic firm info (sector, age, employee count)
2. Score each business on a composite Digitization Index, 0 to 100, see
   `analysis/digitization_index.py`
3. Check whether the index correlates with revenue growth (Pearson and Spearman, since
   revenue trend is an ordinal self-report, not a clean continuous number), then run that
   same relationship adjusted for firm age and sector via OLS, with 95% confidence intervals
4. Report what I find, even if it's "no correlation" or "not estimable with this sample size."
   Those are real, useful answers too, not failures to hide

## Running the analysis

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python analysis/digitization_index.py data/responses_template.csv  # fails on purpose, only SAMPLE rows exist
python -m pytest  # 23 tests: input validation, scoring, correlation, and the regression
```

## Status

- [ ] Finalize survey instrument
- [ ] Collect responses (target: 40-80 businesses)
- [ ] Clean and score data
- [ ] Run the correlation/regression
- [ ] Write up what it actually shows

## Layout

```
survey/      the questionnaire used for data collection
data/        raw and cleaned responses (template only until real data comes in)
analysis/    scoring and statistical analysis
```

## Caveats, stated up front

This is exploratory, not causal. Self-reported ordinal revenue trends and a convenience sample
of businesses with Inara Tech ties cannot establish that digitization causes revenue growth,
only whether the two move together in this sample. The regression's confidence intervals also
assume independent, equally-variable residuals, an assumption worth stating rather than hiding.

## On the data

`data/responses_template.csv` right now has only column headers and rows marked **SAMPLE**, to
show the schema. No real responses yet. Every number that ends up in this repo is either from
an actual survey response (business names anonymized) or explicitly marked as a placeholder.
Nothing here gets presented as real until it is.
