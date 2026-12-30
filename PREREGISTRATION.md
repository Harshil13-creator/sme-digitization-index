# Pre-registration

Written 30 Dec 2026, before a single real survey response exists. The point of
writing this now instead of after seeing results: it's easy to find *some*
story in any dataset if you go looking after the fact. Locking in the plan
first means a null result can't quietly turn into "well actually sector X
shows it" once the data's in.

## The question

Does a small business's digitization level predict its self-reported revenue
trend, in this sample, after adjusting for firm age, sector, and whether the
business is an Inara Tech client?

## Primary hypothesis

H1: `digitization_index` has a nonzero adjusted association with
`revenue_score` (the OLS coefficient in `adjusted_revenue_association`'s
`digitization_per_20_points` estimate).

H0: no such association (coefficient's 95% CI includes 0).

## Primary outcome and test

- Outcome: `revenue_score`, from self-reported `revenue_trend`, -2 to +2.
- Test: the adjusted OLS coefficient and its 95% CI, as already implemented
  in `analysis/digitization_index.py::adjusted_revenue_association`.
- Significance threshold: alpha = 0.05, two-tailed.
- The simple Pearson/Spearman correlations are reported too, but the adjusted
  regression is the one that answers the actual question — the others are
  context, not the headline number.

## What's checked before the primary result is trusted at all

1. **Interviewer bias** (`interviewer_bias_check`): do Inara Tech clients
   report different revenue scores or digitization levels than non-clients,
   for reasons that look more like "telling the interviewer what he wants to
   hear" than real variation? If this check comes back with a real gap
   (p < 0.1, deliberately a looser bar than the primary test, because missing
   this would be worse than missing the primary result), that gets reported
   *before* the main coefficient, not buried after it.
2. **Influence diagnostics** (`influence_diagnostics`): is any single
   response, via leverage or Cook's distance, single-handedly producing the
   result? With n in the 40-80 range, one outlier can do that. If responses
   are flagged, they get looked at individually before the coefficient is
   reported as anything more than "sensitive to a couple of data points."

## Known power limitation, stated before data collection

`analysis/power.py` says this sample can only reliably detect r >= ~0.31-0.44
in the 40-80 range. A "not significant" result here is evidence of "no large
effect," not evidence of "no effect at all" — that distinction goes in the
write-up regardless of which way the result comes out.

## What will NOT happen after seeing the data

- No swapping the primary outcome for a different cut of the data (by sector,
  by client status, by revenue band) because the headline result didn't come
  out significant. Secondary breakdowns can be reported, but labeled as
  exploratory and secondary, not promoted to the main finding.
- No dropping "inconvenient" responses without the influence diagnostics
  actually flagging them first.
- No deciding, after the fact, that a different confidence level or test
  would have looked better.

## What changes if the result comes back null, small, or large

- **Null or small, not statistically distinguishable from zero**: report it
  as such. This also means Inara Tech's own sales pitch ("digitize and grow")
  isn't supported by this data, and that gets said plainly, not softened.
- **A real, non-trivial association survives both checks above**: still
  can't claim causation from a cross-sectional convenience sample, but it's
  real enough to justify designing a cleaner follow-up (e.g., before/after
  data for businesses that adopt a tool mid-study) rather than concluding
  anything stronger from this study alone.
- Either way, the interviewer-bias and influence checks get reported
  regardless of what the headline number says.
