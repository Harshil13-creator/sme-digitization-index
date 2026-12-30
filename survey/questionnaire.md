# Survey Instrument: SME Digitization Index

Target: small businesses (1–50 employees) in Dhangadhi / Sudurpashchim Province.
Format: in-person or phone, ~5–7 minutes. Can be run as a Google Form or paper form and transcribed.

## A. Firm characteristics
1. Business sector (retail / trade / agriculture / construction / education / services / other, specify)
2. Years in operation
3. Number of employees (incl. owner)
4. Approximate monthly revenue band (optional, can refuse): <25K / 25K–100K / 100K–500K / 500K+ (NPR)
5. Is this business a current or former Inara Tech client? (yes/no) — record even though it's
   obvious to the interviewer, because it has to be in the data, not just in my head, for the
   interviewer-bias check in the analysis to mean anything.

## B. Digitization level (each scored 0 or 1, unless noted)
5. Does the business have a website? (0/1)
6. Does the business accept digital payments (eSewa, Khalti, bank transfer, card)? (0/1)
7. Does the business use any inventory or accounting software (not just paper ledger)? (0/1)
8. Does the business have an active social media presence used for sales/marketing (not just personal
   profile)? (0/1)
9. Does the business use any online platform for sales (Facebook Marketplace, Daraz, own e-commerce)? (0/1)

## C. Outcome
10. Compared to 12 months ago, has revenue: increased significantly / increased somewhat / stayed the same /
    decreased somewhat / decreased significantly / don't know
11. If digitized in the last 12 months: did the business make any digital adoption (website, payment
    system, inventory tool) in that period? When, and what?

## D. Context (optional, qualitative)
12. What's the biggest obstacle to going digital, if you haven't? (cost / don't see the need / no internet
    / don't know how / other)
13. If digitized: was it worth the cost, in your own words?

## Consent line (read before starting)
"This is for a student research project on small business digitization in Sudurpashchim. Taking part
is voluntary. You can skip any question or stop at any time. This will not affect any service you
receive from Inara Tech. Your business name won't be published; results will be reported in aggregate.
Can I ask a few questions?"

**For Inara Tech clients specifically**: also say so explicitly — "I'm asking you partly because
your business works with my company, and I want to be upfront that this could make you want to tell
me digitization helped even if you're not sure it did. Please answer as honestly as you would to a
stranger." Getting this on the record, and recording who's a client, is what lets the analysis check
whether client answers actually look different from non-client answers, instead of just hoping they
don't.

Only proceed after verbal consent. Do not record the business name, phone number, or payment
details in the response CSV. Use an anonymous response ID.

## Recording responses

- Record `is_inara_client` as `1` or `0` for every response, no exceptions — this is what lets the
  analysis test whether being my client changes the answer, instead of just assuming it doesn't.
- Use `agriculture` for agriculture/agro businesses; use a consistent sector label across interviews.
- Record each digitization answer as `1` for yes, `0` for no, or leave it blank if skipped/unknown.
  All five answers are needed for an index score. A blank is never a no.
- Use revenue codes `increased_significantly`, `increased_somewhat`, `stayed_same`,
  `decreased_somewhat`, `decreased_significantly`, or `dont_know`. Use `dont_know`
  for a skipped revenue question, too; it is excluded from the outcome analysis.
- If a firm is under 12 months old, record `dont_know` for the 12-month outcome rather
  than comparing different reference periods.
- Firm age, employee count, and sector are required by the analysis loader. If a respondent
  skips one, keep the incomplete response separately; do not invent a value to make it load.
- Notes must not contain information that identifies a business or owner. Keep recruitment
  contacts and any service records outside the research repository.
