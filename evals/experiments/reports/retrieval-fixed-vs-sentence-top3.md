# Plain retrieval, top 3: NovaOpsChunk against NovaOpsChunkSentencePacking

One run, the question as it is, embedding, vector search with the access filter only. Compared by file at each position.

| Question | Same file at position (of 3) | Same files (Jaccard) | Identical order | Expected file rank A / B | Expected files in top 3 A / B |
| --- | --- | --- | --- | --- | --- |
| SEV_3YR | 3 | 1.00 | yes | 1 / 1 | 1/1 / 1/1 |
| MOON_PT | 3 | 1.00 | yes | 1 / 1 | 1/1 / 1/1 |
| LEAVE_PRIMARY | 1 | 1.00 | no | 1 / 1 | 2/2 / 2/2 |
| PTO_ROLLOVER | 3 | 1.00 | yes | 1 / 1 | 1/1 / 1/1 |
| K401_MATCH | 3 | 1.00 | yes | 1 / 1 | 1/1 / 1/1 |
| ONE21_CADENCE | 2 | 0.50 | no | 1 / 1 | 1/1 / 1/1 |
| TERM_STEPS | 2 | 0.33 | no | 1 / 1 | 1/1 / 1/1 |
| XSRC_SEV_TERM | 1 | 0.50 | no | 1 / 1 | 1/2 / 2/2 |
| L6_VAC_CARRY | 2 | 0.33 | no | 1 / 1 | 1/1 / 1/1 |
| L6_SEV_CAP | 3 | 1.00 | yes | 1 / 1 | 1/1 / 1/1 |
| L6_HOLIDAY_PAYOUT | 0 | 0.67 | no | 2 / 1 | 1/1 / 1/1 |
| L6_LEAVING_LAPTOP_VACATION | 2 | 1.00 | no | 1 / 1 | 2/2 / 2/2 |
| L6_CONTRACTOR_LAPTOP | 3 | 1.00 | yes | 1 / 1 | 1/1 / 1/1 |
| L6_MONITOR | 1 | 1.00 | no | 1 / 1 | 2/2 / 2/2 |
| L6_O4_MEETING | 3 | 1.00 | yes | 1 / 1 | 1/1 / 1/1 |
| L6_EQUITY_HELP | 3 | 1.00 | yes | 1 / 1 | 1/1 / 1/1 |
| L6_ONE21_PREP_MANAGER | 3 | 1.00 | yes | 1 / 1 | 1/1 / 1/1 |
| L6_PROMO | 1 | 0.33 | no | 2 / 1 | 1/1 / 1/1 |
| L6_SEV_TIMING | 3 | 1.00 | yes | 1 / 1 | 1/1 / 1/1 |
| L6_PROMO_DECLINED | 3 | 1.00 | yes | 1 / 1 | 1/1 / 1/1 |
| PROMO_REPORT_MANAGER | 0 | 0.50 | no | 3 / 1 | 1/1 / 1/1 |
| REWRITE_TIMEOFF_QUIT | 1 | 0.67 | no | 2 / 1 | 1/1 / 1/1 |
| REWRITE_SIDE_JOB_LAPTOP | 2 | 0.50 | no | 1 / 1 | 1/2 / 2/2 |
| RECENCY_SEV_2024 | 3 | 1.00 | yes | 1 / 1 | 1/1 / 1/1 |

## The ten positions per question

### SEV_3YR

If I've worked here for 3 years and get laid off, how much severance do I get?

Expected: hb/severance.md

| # | NovaOpsChunk | cosine | NovaOpsChunkSentencePacking | cosine | Same |
| --- | --- | --- | --- | --- | --- |
| 1 | hb/severance.md | 0.551 | hb/severance.md | 0.528 | = |
| 2 | hb/severance.md | 0.541 | hb/severance.md | 0.495 | = |
| 3 | hb/severance.md | 0.517 | hb/severance.md | 0.477 | = |

### MOON_PT

Can I take a part-time job at another software company?

Expected: hb/moonlighting.md

| # | NovaOpsChunk | cosine | NovaOpsChunkSentencePacking | cosine | Same |
| --- | --- | --- | --- | --- | --- |
| 1 | hb/moonlighting.md | 0.497 | hb/moonlighting.md | 0.474 | = |
| 2 | hb/moonlighting.md | 0.470 | hb/moonlighting.md | 0.472 | = |
| 3 | hb/moonlighting.md | 0.463 | hb/moonlighting.md | 0.470 | = |

### LEAVE_PRIMARY

How much parental leave do I get as the primary caregiver of a new child?

Expected: hb/benefits-and-perks.md, hb/stateFMLA.md

| # | NovaOpsChunk | cosine | NovaOpsChunkSentencePacking | cosine | Same |
| --- | --- | --- | --- | --- | --- |
| 1 | hb/stateFMLA.md | 0.536 | hb/benefits-and-perks.md | 0.510 |  |
| 2 | hb/stateFMLA.md | 0.496 | hb/stateFMLA.md | 0.472 | = |
| 3 | hb/benefits-and-perks.md | 0.468 | hb/stateFMLA.md | 0.462 |  |

### PTO_ROLLOVER

How many vacation days do I get each year, and do unused days roll over?

Expected: hb/benefits-and-perks.md

| # | NovaOpsChunk | cosine | NovaOpsChunkSentencePacking | cosine | Same |
| --- | --- | --- | --- | --- | --- |
| 1 | hb/benefits-and-perks.md | 0.642 | hb/benefits-and-perks.md | 0.553 | = |
| 2 | hb/benefits-and-perks.md | 0.479 | hb/benefits-and-perks.md | 0.487 | = |
| 3 | hb/benefits-and-perks.md | 0.443 | hb/benefits-and-perks.md | 0.403 | = |

### K401_MATCH

Does the company match my 401k contributions?

Expected: hb/benefits-and-perks.md

| # | NovaOpsChunk | cosine | NovaOpsChunkSentencePacking | cosine | Same |
| --- | --- | --- | --- | --- | --- |
| 1 | hb/benefits-and-perks.md | 0.436 | hb/benefits-and-perks.md | 0.399 | = |
| 2 | hb/benefits-and-perks.md | 0.400 | hb/benefits-and-perks.md | 0.367 | = |
| 3 | hb/benefits-and-perks.md | 0.286 | hb/benefits-and-perks.md | 0.294 | = |

### ONE21_CADENCE

How often should I hold 1:1s with a brand-new report?

Expected: mp/1-1s.md

| # | NovaOpsChunk | cosine | NovaOpsChunkSentencePacking | cosine | Same |
| --- | --- | --- | --- | --- | --- |
| 1 | mp/1-1s.md | 0.696 | mp/1-1s.md | 0.664 | = |
| 2 | mp/1-1s.md | 0.608 | mp/1-1s.md | 0.570 | = |
| 3 | mp/onboarding.md | 0.593 | mp/1-1s.md | 0.566 |  |

### TERM_STEPS

What steps do I need to take before terminating a report for underperformance?

Expected: mp/underperformance-and-terminations.md

| # | NovaOpsChunk | cosine | NovaOpsChunkSentencePacking | cosine | Same |
| --- | --- | --- | --- | --- | --- |
| 1 | mp/underperformance-and-terminations.md | 0.659 | mp/underperformance-and-terminations.md | 0.665 | = |
| 2 | mp/underperformance-and-terminations.md | 0.622 | mp/underperformance-and-terminations.md | 0.582 | = |
| 3 | mp/coaching.md | 0.536 | mp/README.md | 0.540 |  |

### XSRC_SEV_TERM

A report is being let go for underperformance after 2 years - how many weeks of severance are they owed, and how should I handle the final conversation?

Expected: hb/severance.md, mp/underperformance-and-terminations.md

| # | NovaOpsChunk | cosine | NovaOpsChunkSentencePacking | cosine | Same |
| --- | --- | --- | --- | --- | --- |
| 1 | hb/severance.md | 0.584 | hb/severance.md | 0.594 | = |
| 2 | hb/severance.md | 0.550 | mp/underperformance-and-terminations.md | 0.547 |  |
| 3 | hb/severance.md | 0.539 | mp/underperformance-and-terminations.md | 0.515 |  |

### L6_VAC_CARRY

Can I carry over unused vacation days to next year?

Expected: hb/benefits-and-perks.md

| # | NovaOpsChunk | cosine | NovaOpsChunkSentencePacking | cosine | Same |
| --- | --- | --- | --- | --- | --- |
| 1 | hb/benefits-and-perks.md | 0.591 | hb/benefits-and-perks.md | 0.460 | = |
| 2 | hb/benefits-and-perks.md | 0.375 | hb/benefits-and-perks.md | 0.385 | = |
| 3 | hb/severance.md | 0.364 | hb/stateFMLA.md | 0.348 |  |

### L6_SEV_CAP

I have 7 completed years and my role is eliminated. How many weeks of severance do I get?

Expected: hb/severance.md

| # | NovaOpsChunk | cosine | NovaOpsChunkSentencePacking | cosine | Same |
| --- | --- | --- | --- | --- | --- |
| 1 | hb/severance.md | 0.613 | hb/severance.md | 0.554 | = |
| 2 | hb/severance.md | 0.597 | hb/severance.md | 0.483 | = |
| 3 | hb/severance.md | 0.533 | hb/severance.md | 0.476 | = |

### L6_HOLIDAY_PAYOUT

Are unused holidays paid out when I leave?

Expected: hb/severance.md

| # | NovaOpsChunk | cosine | NovaOpsChunkSentencePacking | cosine | Same |
| --- | --- | --- | --- | --- | --- |
| 1 | hb/benefits-and-perks.md | 0.542 | hb/severance.md | 0.475 |  |
| 2 | hb/severance.md | 0.497 | hb/benefits-and-perks.md | 0.473 |  |
| 3 | hb/severance.md | 0.484 | hb/stateFMLA.md | 0.460 |  |

### L6_LEAVING_LAPTOP_VACATION

I am leaving the company. What happens to my laptop and my unused vacation?

Expected: hb/managing-work-devices.md, hb/severance.md

| # | NovaOpsChunk | cosine | NovaOpsChunkSentencePacking | cosine | Same |
| --- | --- | --- | --- | --- | --- |
| 1 | hb/managing-work-devices.md | 0.623 | hb/severance.md | 0.493 |  |
| 2 | hb/severance.md | 0.537 | hb/severance.md | 0.490 | = |
| 3 | hb/managing-work-devices.md | 0.483 | hb/managing-work-devices.md | 0.458 | = |

### L6_CONTRACTOR_LAPTOP

As a contractor, when must I return my laptop?

Expected: hb/managing-work-devices.md

| # | NovaOpsChunk | cosine | NovaOpsChunkSentencePacking | cosine | Same |
| --- | --- | --- | --- | --- | --- |
| 1 | hb/managing-work-devices.md | 0.660 | hb/managing-work-devices.md | 0.682 | = |
| 2 | hb/managing-work-devices.md | 0.639 | hb/managing-work-devices.md | 0.614 | = |
| 3 | hb/managing-work-devices.md | 0.515 | hb/managing-work-devices.md | 0.473 | = |

### L6_MONITOR

Can I buy a 200 USD monitor and get reimbursed?

Expected: hb/benefits-and-perks.md, hb/managing-work-devices.md

| # | NovaOpsChunk | cosine | NovaOpsChunkSentencePacking | cosine | Same |
| --- | --- | --- | --- | --- | --- |
| 1 | hb/benefits-and-perks.md | 0.450 | hb/benefits-and-perks.md | 0.394 | = |
| 2 | hb/managing-work-devices.md | 0.344 | hb/benefits-and-perks.md | 0.356 |  |
| 3 | hb/benefits-and-perks.md | 0.341 | hb/managing-work-devices.md | 0.308 |  |

### L6_O4_MEETING

What should an O4 do after a meeting?

Expected: hb/titles-for-ops.md

| # | NovaOpsChunk | cosine | NovaOpsChunkSentencePacking | cosine | Same |
| --- | --- | --- | --- | --- | --- |
| 1 | hb/titles-for-ops.md | 0.488 | hb/titles-for-ops.md | 0.468 | = |
| 2 | hb/titles-for-ops.md | 0.473 | hb/titles-for-ops.md | 0.462 | = |
| 3 | hb/titles-for-ops.md | 0.453 | hb/titles-for-ops.md | 0.461 | = |

### L6_EQUITY_HELP

Do I need to disclose helping a friend's startup for equity only?

Expected: hb/moonlighting.md

| # | NovaOpsChunk | cosine | NovaOpsChunkSentencePacking | cosine | Same |
| --- | --- | --- | --- | --- | --- |
| 1 | hb/moonlighting.md | 0.414 | hb/moonlighting.md | 0.402 | = |
| 2 | hb/moonlighting.md | 0.395 | hb/moonlighting.md | 0.387 | = |
| 3 | hb/moonlighting.md | 0.392 | hb/moonlighting.md | 0.352 | = |

### L6_ONE21_PREP_MANAGER

How should a manager prepare for a 1-1?

Expected: mp/1-1s.md

| # | NovaOpsChunk | cosine | NovaOpsChunkSentencePacking | cosine | Same |
| --- | --- | --- | --- | --- | --- |
| 1 | mp/1-1s.md | 0.616 | mp/1-1s.md | 0.629 | = |
| 2 | mp/1-1s.md | 0.591 | mp/1-1s.md | 0.598 | = |
| 3 | mp/1-1s.md | 0.545 | mp/1-1s.md | 0.588 | = |

### L6_PROMO

How do promotions work?

Expected: hb/making-a-career.md

| # | NovaOpsChunk | cosine | NovaOpsChunkSentencePacking | cosine | Same |
| --- | --- | --- | --- | --- | --- |
| 1 | hb/titles-for-support.md | 0.476 | hb/making-a-career.md | 0.514 |  |
| 2 | hb/making-a-career.md | 0.473 | hb/making-a-career.md | 0.475 | = |
| 3 | hb/making-a-career.md | 0.461 | hb/titles-for-programmers.md | 0.439 |  |

### L6_SEV_TIMING

I have 3 completed years and my role is eliminated. How much severance do I get, and when is it paid?

Expected: hb/severance.md

| # | NovaOpsChunk | cosine | NovaOpsChunkSentencePacking | cosine | Same |
| --- | --- | --- | --- | --- | --- |
| 1 | hb/severance.md | 0.588 | hb/severance.md | 0.564 | = |
| 2 | hb/severance.md | 0.585 | hb/severance.md | 0.540 | = |
| 3 | hb/severance.md | 0.568 | hb/severance.md | 0.516 | = |

### L6_PROMO_DECLINED

If my promotion packet is declined, what should my manager tell me, and can I transfer to another team instead?

Expected: hb/making-a-career.md

| # | NovaOpsChunk | cosine | NovaOpsChunkSentencePacking | cosine | Same |
| --- | --- | --- | --- | --- | --- |
| 1 | hb/making-a-career.md | 0.542 | hb/making-a-career.md | 0.529 | = |
| 2 | hb/making-a-career.md | 0.492 | hb/making-a-career.md | 0.494 | = |
| 3 | hb/making-a-career.md | 0.481 | hb/making-a-career.md | 0.463 | = |

### PROMO_REPORT_MANAGER

How do I get one of my reports promoted?

Expected: mp/promotion.md

| # | NovaOpsChunk | cosine | NovaOpsChunkSentencePacking | cosine | Same |
| --- | --- | --- | --- | --- | --- |
| 1 | hb/making-a-career.md | 0.393 | mp/promotion.md | 0.389 |  |
| 2 | hb/titles-for-support.md | 0.389 | hb/titles-for-QA.md | 0.385 |  |
| 3 | mp/promotion.md | 0.383 | hb/making-a-career.md | 0.384 |  |

### REWRITE_TIMEOFF_QUIT

what happens to my time off if I quit?

Expected: hb/severance.md

| # | NovaOpsChunk | cosine | NovaOpsChunkSentencePacking | cosine | Same |
| --- | --- | --- | --- | --- | --- |
| 1 | hb/benefits-and-perks.md | 0.418 | hb/severance.md | 0.402 |  |
| 2 | hb/severance.md | 0.408 | hb/severance.md | 0.368 | = |
| 3 | hb/managing-work-devices.md | 0.386 | hb/benefits-and-perks.md | 0.349 |  |

### REWRITE_SIDE_JOB_LAPTOP

Can I take a part-time job at another software company, and how long do I have to return my laptop when I leave?

Expected: hb/moonlighting.md, hb/managing-work-devices.md

| # | NovaOpsChunk | cosine | NovaOpsChunkSentencePacking | cosine | Same |
| --- | --- | --- | --- | --- | --- |
| 1 | hb/managing-work-devices.md | 0.587 | hb/managing-work-devices.md | 0.480 | = |
| 2 | hb/managing-work-devices.md | 0.495 | hb/managing-work-devices.md | 0.466 | = |
| 3 | hb/managing-work-devices.md | 0.456 | hb/moonlighting.md | 0.449 |  |

### RECENCY_SEV_2024

If I've worked here for 3 years and get laid off, how much severance do I get?

Expected: hb/severance.md

| # | NovaOpsChunk | cosine | NovaOpsChunkSentencePacking | cosine | Same |
| --- | --- | --- | --- | --- | --- |
| 1 | hb/severance.md | 0.551 | hb/severance.md | 0.528 | = |
| 2 | hb/severance.md | 0.541 | hb/severance.md | 0.495 | = |
| 3 | hb/severance.md | 0.517 | hb/severance.md | 0.477 | = |
