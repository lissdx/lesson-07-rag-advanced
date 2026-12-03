# Plain retrieval, top 10: NovaOpsChunk against NovaOpsChunkSentencePacking

One run, the question as it is, embedding, vector search with the access filter only. Compared by file at each position.

| Question | Same file at position (of 10) | Same files (Jaccard) | Identical order | Expected file rank A / B |
| --- | --- | --- | --- | --- |
| SEV_3YR | 6 | 0.75 | no | 1 / 1 |
| MOON_PT | 5 | 0.25 | no | 1 / 1 |
| LEAVE_PRIMARY | 4 | 0.75 | no | 1 / 1 |
| PTO_ROLLOVER | 4 | 1.00 | no | 1 / 1 |
| K401_MATCH | 6 | 0.80 | no | 1 / 1 |
| ONE21_CADENCE | 2 | 0.60 | no | 1 / 1 |
| TERM_STEPS | 3 | 0.43 | no | 1 / 1 |
| XSRC_SEV_TERM | 4 | 0.75 | no | 1 / 1 |
| L6_VAC_CARRY | 4 | 0.75 | no | 1 / 1 |
| L6_SEV_CAP | 5 | 0.60 | no | 1 / 1 |
| L6_HOLIDAY_PAYOUT | 2 | 0.75 | no | 2 / 1 |
| L6_LEAVING_LAPTOP_VACATION | 3 | 1.00 | no | 1 / 1 |
| L6_CONTRACTOR_LAPTOP | 4 | 0.50 | no | 1 / 1 |
| L6_MONITOR | 3 | 0.67 | no | 1 / 1 |
| L6_O4_MEETING | 8 | 0.67 | no | 1 / 1 |
| L6_EQUITY_HELP | 6 | 0.67 | no | 1 / 1 |
| L6_ONE21_PREP_MANAGER | 7 | 0.67 | no | 1 / 1 |
| L6_PROMO | 2 | 0.67 | no | 2 / 1 |
| L6_SEV_TIMING | 4 | 0.60 | no | 1 / 1 |
| L6_PROMO_DECLINED | 6 | 0.50 | no | 1 / 1 |
| PROMO_REPORT_MANAGER | 1 | 0.57 | no | 3 / 1 |
| REWRITE_TIMEOFF_QUIT | 3 | 0.75 | no | 2 / 1 |
| REWRITE_SIDE_JOB_LAPTOP | 5 | 0.40 | no | 1 / 1 |
| RECENCY_SEV_2024 | 6 | 0.75 | no | 1 / 1 |

## The ten positions per question

### SEV_3YR

If I've worked here for 3 years and get laid off, how much severance do I get?

Expected: hb/severance.md

| # | NovaOpsChunk | cosine | NovaOpsChunkSentencePacking | cosine | Same |
| --- | --- | --- | --- | --- | --- |
| 1 | hb/severance.md | 0.551 | hb/severance.md | 0.528 | = |
| 2 | hb/severance.md | 0.541 | hb/severance.md | 0.495 | = |
| 3 | hb/severance.md | 0.517 | hb/severance.md | 0.477 | = |
| 4 | hb/severance.md | 0.478 | hb/severance.md | 0.391 | = |
| 5 | hb/severance.md | 0.475 | hb/benefits-and-perks.md | 0.318 |  |
| 6 | hb/severance.md | 0.372 | hb/benefits-and-perks.md | 0.311 |  |
| 7 | hb/stateFMLA.md | 0.328 | hb/stateFMLA.md | 0.302 | = |
| 8 | hb/benefits-and-perks.md | 0.327 | hb/stateFMLA.md | 0.297 |  |
| 9 | hb/benefits-and-perks.md | 0.324 | hb/benefits-and-perks.md | 0.289 | = |
| 10 | hb/managing-work-devices.md | 0.323 | hb/stateFMLA.md | 0.284 |  |

### MOON_PT

Can I take a part-time job at another software company?

Expected: hb/moonlighting.md

| # | NovaOpsChunk | cosine | NovaOpsChunkSentencePacking | cosine | Same |
| --- | --- | --- | --- | --- | --- |
| 1 | hb/moonlighting.md | 0.497 | hb/moonlighting.md | 0.474 | = |
| 2 | hb/moonlighting.md | 0.470 | hb/moonlighting.md | 0.472 | = |
| 3 | hb/moonlighting.md | 0.463 | hb/moonlighting.md | 0.470 | = |
| 4 | hb/moonlighting.md | 0.444 | hb/moonlighting.md | 0.467 | = |
| 5 | hb/moonlighting.md | 0.426 | hb/making-a-career.md | 0.304 |  |
| 6 | hb/moonlighting.md | 0.399 | hb/severance.md | 0.295 |  |
| 7 | hb/making-a-career.md | 0.334 | hb/making-a-career.md | 0.284 | = |
| 8 | hb/making-a-career.md | 0.317 | hb/getting-started.md | 0.282 |  |
| 9 | hb/managing-work-devices.md | 0.312 | hb/benefits-and-perks.md | 0.280 |  |
| 10 | hb/titles-for-programmers.md | 0.292 | hb/our-rituals.md | 0.280 |  |

### LEAVE_PRIMARY

How much parental leave do I get as the primary caregiver of a new child?

Expected: hb/benefits-and-perks.md, hb/stateFMLA.md

| # | NovaOpsChunk | cosine | NovaOpsChunkSentencePacking | cosine | Same |
| --- | --- | --- | --- | --- | --- |
| 1 | hb/stateFMLA.md | 0.536 | hb/benefits-and-perks.md | 0.510 |  |
| 2 | hb/stateFMLA.md | 0.496 | hb/stateFMLA.md | 0.472 | = |
| 3 | hb/benefits-and-perks.md | 0.468 | hb/stateFMLA.md | 0.462 |  |
| 4 | hb/stateFMLA.md | 0.459 | hb/stateFMLA.md | 0.448 | = |
| 5 | hb/stateFMLA.md | 0.458 | hb/stateFMLA.md | 0.380 | = |
| 6 | hb/benefits-and-perks.md | 0.456 | hb/benefits-and-perks.md | 0.346 | = |
| 7 | hb/stateFMLA.md | 0.425 | hb/benefits-and-perks.md | 0.339 |  |
| 8 | hb/stateFMLA.md | 0.424 | hb/severance.md | 0.328 |  |
| 9 | hb/benefits-and-perks.md | 0.363 | hb/severance.md | 0.292 |  |
| 10 | hb/severance.md | 0.350 | hb/getting-started.md | 0.276 |  |

### PTO_ROLLOVER

How many vacation days do I get each year, and do unused days roll over?

Expected: hb/benefits-and-perks.md

| # | NovaOpsChunk | cosine | NovaOpsChunkSentencePacking | cosine | Same |
| --- | --- | --- | --- | --- | --- |
| 1 | hb/benefits-and-perks.md | 0.642 | hb/benefits-and-perks.md | 0.553 | = |
| 2 | hb/benefits-and-perks.md | 0.479 | hb/benefits-and-perks.md | 0.487 | = |
| 3 | hb/benefits-and-perks.md | 0.443 | hb/benefits-and-perks.md | 0.403 | = |
| 4 | hb/severance.md | 0.408 | hb/stateFMLA.md | 0.391 |  |
| 5 | hb/stateFMLA.md | 0.391 | hb/severance.md | 0.382 |  |
| 6 | hb/severance.md | 0.383 | hb/stateFMLA.md | 0.365 |  |
| 7 | hb/benefits-and-perks.md | 0.372 | hb/stateFMLA.md | 0.356 |  |
| 8 | hb/stateFMLA.md | 0.365 | hb/severance.md | 0.330 |  |
| 9 | hb/severance.md | 0.363 | hb/benefits-and-perks.md | 0.328 |  |
| 10 | hb/stateFMLA.md | 0.362 | hb/stateFMLA.md | 0.323 | = |

### K401_MATCH

Does the company match my 401k contributions?

Expected: hb/benefits-and-perks.md

| # | NovaOpsChunk | cosine | NovaOpsChunkSentencePacking | cosine | Same |
| --- | --- | --- | --- | --- | --- |
| 1 | hb/benefits-and-perks.md | 0.436 | hb/benefits-and-perks.md | 0.399 | = |
| 2 | hb/benefits-and-perks.md | 0.400 | hb/benefits-and-perks.md | 0.367 | = |
| 3 | hb/benefits-and-perks.md | 0.286 | hb/benefits-and-perks.md | 0.294 | = |
| 4 | hb/benefits-and-perks.md | 0.264 | hb/benefits-and-perks.md | 0.245 | = |
| 5 | hb/benefits-and-perks.md | 0.248 | hb/getting-started.md | 0.221 |  |
| 6 | hb/stateFMLA.md | 0.244 | hb/stateFMLA.md | 0.218 | = |
| 7 | hb/our-rituals.md | 0.229 | hb/our-rituals.md | 0.217 | = |
| 8 | hb/getting-started.md | 0.227 | hb/severance.md | 0.210 |  |
| 9 | hb/getting-started.md | 0.225 | hb/our-rituals.md | 0.205 |  |
| 10 | hb/benefits-and-perks.md | 0.217 | hb/stateFMLA.md | 0.203 |  |

### ONE21_CADENCE

How often should I hold 1:1s with a brand-new report?

Expected: mp/1-1s.md

| # | NovaOpsChunk | cosine | NovaOpsChunkSentencePacking | cosine | Same |
| --- | --- | --- | --- | --- | --- |
| 1 | mp/1-1s.md | 0.696 | mp/1-1s.md | 0.664 | = |
| 2 | mp/1-1s.md | 0.608 | mp/1-1s.md | 0.570 | = |
| 3 | mp/onboarding.md | 0.593 | mp/1-1s.md | 0.566 |  |
| 4 | mp/giving-feedback.md | 0.522 | mp/1-1s.md | 0.523 |  |
| 5 | mp/1-1s.md | 0.522 | mp/onboarding.md | 0.492 |  |
| 6 | mp/1-1s.md | 0.517 | mp/onboarding.md | 0.491 |  |
| 7 | mp/1-1s.md | 0.505 | mp/onboarding.md | 0.464 |  |
| 8 | mp/1-1s.md | 0.491 | hb/getting-started.md | 0.449 |  |
| 9 | mp/onboarding.md | 0.482 | hb/getting-started.md | 0.445 |  |
| 10 | mp/manager-standards.md | 0.479 | mp/giving-feedback.md | 0.444 |  |

### TERM_STEPS

What steps do I need to take before terminating a report for underperformance?

Expected: mp/underperformance-and-terminations.md

| # | NovaOpsChunk | cosine | NovaOpsChunkSentencePacking | cosine | Same |
| --- | --- | --- | --- | --- | --- |
| 1 | mp/underperformance-and-terminations.md | 0.659 | mp/underperformance-and-terminations.md | 0.665 | = |
| 2 | mp/underperformance-and-terminations.md | 0.622 | mp/underperformance-and-terminations.md | 0.582 | = |
| 3 | mp/coaching.md | 0.536 | mp/README.md | 0.540 |  |
| 4 | mp/underperformance-and-terminations.md | 0.535 | mp/underperformance-and-terminations.md | 0.500 | = |
| 5 | mp/README.md | 0.517 | mp/performance-management-model.md | 0.478 |  |
| 6 | mp/1-1s.md | 0.503 | mp/navigating-difficult-conversations.md | 0.476 |  |
| 7 | mp/underperformance-and-terminations.md | 0.490 | mp/README.md | 0.468 |  |
| 8 | mp/README.md | 0.484 | mp/coaching.md | 0.465 |  |
| 9 | mp/README.md | 0.471 | mp/underperformance-and-terminations.md | 0.455 |  |
| 10 | mp/underperformance-and-terminations.md | 0.460 | mp/giving-feedback.md | 0.447 |  |

### XSRC_SEV_TERM

A report is being let go for underperformance after 2 years - how many weeks of severance are they owed, and how should I handle the final conversation?

Expected: hb/severance.md, mp/underperformance-and-terminations.md

| # | NovaOpsChunk | cosine | NovaOpsChunkSentencePacking | cosine | Same |
| --- | --- | --- | --- | --- | --- |
| 1 | hb/severance.md | 0.584 | hb/severance.md | 0.594 | = |
| 2 | hb/severance.md | 0.550 | mp/underperformance-and-terminations.md | 0.547 |  |
| 3 | hb/severance.md | 0.539 | mp/underperformance-and-terminations.md | 0.515 |  |
| 4 | mp/navigating-difficult-conversations.md | 0.533 | mp/navigating-difficult-conversations.md | 0.507 | = |
| 5 | mp/underperformance-and-terminations.md | 0.519 | mp/underperformance-and-terminations.md | 0.506 | = |
| 6 | hb/severance.md | 0.516 | hb/severance.md | 0.505 | = |
| 7 | mp/underperformance-and-terminations.md | 0.506 | mp/navigating-difficult-conversations.md | 0.498 |  |
| 8 | mp/underperformance-and-terminations.md | 0.505 | hb/severance.md | 0.489 |  |
| 9 | mp/navigating-difficult-conversations.md | 0.504 | mp/README.md | 0.457 |  |
| 10 | mp/underperformance-and-terminations.md | 0.496 | hb/severance.md | 0.445 |  |

### L6_VAC_CARRY

Can I carry over unused vacation days to next year?

Expected: hb/benefits-and-perks.md

| # | NovaOpsChunk | cosine | NovaOpsChunkSentencePacking | cosine | Same |
| --- | --- | --- | --- | --- | --- |
| 1 | hb/benefits-and-perks.md | 0.591 | hb/benefits-and-perks.md | 0.460 | = |
| 2 | hb/benefits-and-perks.md | 0.375 | hb/benefits-and-perks.md | 0.385 | = |
| 3 | hb/severance.md | 0.364 | hb/stateFMLA.md | 0.348 |  |
| 4 | hb/benefits-and-perks.md | 0.351 | hb/severance.md | 0.339 |  |
| 5 | hb/severance.md | 0.340 | hb/stateFMLA.md | 0.308 |  |
| 6 | hb/stateFMLA.md | 0.324 | hb/stateFMLA.md | 0.304 | = |
| 7 | hb/severance.md | 0.321 | hb/benefits-and-perks.md | 0.303 |  |
| 8 | hb/stateFMLA.md | 0.315 | hb/severance.md | 0.280 |  |
| 9 | hb/stateFMLA.md | 0.308 | hb/stateFMLA.md | 0.276 | = |
| 10 | hb/managing-work-devices.md | 0.303 | hb/benefits-and-perks.md | 0.257 |  |

### L6_SEV_CAP

I have 7 completed years and my role is eliminated. How many weeks of severance do I get?

Expected: hb/severance.md

| # | NovaOpsChunk | cosine | NovaOpsChunkSentencePacking | cosine | Same |
| --- | --- | --- | --- | --- | --- |
| 1 | hb/severance.md | 0.613 | hb/severance.md | 0.554 | = |
| 2 | hb/severance.md | 0.597 | hb/severance.md | 0.483 | = |
| 3 | hb/severance.md | 0.533 | hb/severance.md | 0.476 | = |
| 4 | hb/severance.md | 0.476 | hb/severance.md | 0.387 | = |
| 5 | hb/severance.md | 0.463 | hb/benefits-and-perks.md | 0.278 |  |
| 6 | hb/severance.md | 0.358 | hb/benefits-and-perks.md | 0.271 |  |
| 7 | hb/managing-work-devices.md | 0.343 | hb/getting-started.md | 0.266 |  |
| 8 | hb/benefits-and-perks.md | 0.310 | hb/stateFMLA.md | 0.264 |  |
| 9 | hb/benefits-and-perks.md | 0.297 | hb/stateFMLA.md | 0.262 |  |
| 10 | hb/stateFMLA.md | 0.287 | hb/stateFMLA.md | 0.260 | = |

### L6_HOLIDAY_PAYOUT

Are unused holidays paid out when I leave?

Expected: hb/severance.md

| # | NovaOpsChunk | cosine | NovaOpsChunkSentencePacking | cosine | Same |
| --- | --- | --- | --- | --- | --- |
| 1 | hb/benefits-and-perks.md | 0.542 | hb/severance.md | 0.475 |  |
| 2 | hb/severance.md | 0.497 | hb/benefits-and-perks.md | 0.473 |  |
| 3 | hb/severance.md | 0.484 | hb/stateFMLA.md | 0.460 |  |
| 4 | hb/stateFMLA.md | 0.457 | hb/severance.md | 0.433 |  |
| 5 | hb/benefits-and-perks.md | 0.429 | hb/benefits-and-perks.md | 0.430 | = |
| 6 | hb/benefits-and-perks.md | 0.405 | hb/stateFMLA.md | 0.421 |  |
| 7 | hb/severance.md | 0.405 | hb/benefits-and-perks.md | 0.386 |  |
| 8 | hb/stateFMLA.md | 0.404 | hb/severance.md | 0.359 |  |
| 9 | hb/managing-work-devices.md | 0.388 | hb/stateFMLA.md | 0.358 |  |
| 10 | hb/severance.md | 0.377 | hb/severance.md | 0.335 | = |

### L6_LEAVING_LAPTOP_VACATION

I am leaving the company. What happens to my laptop and my unused vacation?

Expected: hb/managing-work-devices.md, hb/severance.md

| # | NovaOpsChunk | cosine | NovaOpsChunkSentencePacking | cosine | Same |
| --- | --- | --- | --- | --- | --- |
| 1 | hb/managing-work-devices.md | 0.623 | hb/severance.md | 0.493 |  |
| 2 | hb/severance.md | 0.537 | hb/severance.md | 0.490 | = |
| 3 | hb/managing-work-devices.md | 0.483 | hb/managing-work-devices.md | 0.458 | = |
| 4 | hb/severance.md | 0.480 | hb/managing-work-devices.md | 0.444 |  |
| 5 | hb/benefits-and-perks.md | 0.471 | hb/stateFMLA.md | 0.417 |  |
| 6 | hb/severance.md | 0.419 | hb/benefits-and-perks.md | 0.409 |  |
| 7 | hb/managing-work-devices.md | 0.410 | hb/managing-work-devices.md | 0.399 | = |
| 8 | hb/managing-work-devices.md | 0.398 | hb/benefits-and-perks.md | 0.398 |  |
| 9 | hb/stateFMLA.md | 0.386 | hb/benefits-and-perks.md | 0.391 |  |
| 10 | hb/benefits-and-perks.md | 0.374 | hb/managing-work-devices.md | 0.375 |  |

### L6_CONTRACTOR_LAPTOP

As a contractor, when must I return my laptop?

Expected: hb/managing-work-devices.md

| # | NovaOpsChunk | cosine | NovaOpsChunkSentencePacking | cosine | Same |
| --- | --- | --- | --- | --- | --- |
| 1 | hb/managing-work-devices.md | 0.660 | hb/managing-work-devices.md | 0.682 | = |
| 2 | hb/managing-work-devices.md | 0.639 | hb/managing-work-devices.md | 0.614 | = |
| 3 | hb/managing-work-devices.md | 0.515 | hb/managing-work-devices.md | 0.473 | = |
| 4 | hb/managing-work-devices.md | 0.480 | hb/managing-work-devices.md | 0.472 | = |
| 5 | hb/managing-work-devices.md | 0.469 | hb/severance.md | 0.434 |  |
| 6 | hb/managing-work-devices.md | 0.460 | hb/getting-started.md | 0.366 |  |
| 7 | hb/getting-started.md | 0.428 | hb/our-internal-systems.md | 0.363 |  |
| 8 | hb/getting-started.md | 0.396 | hb/severance.md | 0.353 |  |
| 9 | hb/severance.md | 0.383 | hb/getting-started.md | 0.345 |  |
| 10 | hb/titles-for-programmers.md | 0.370 | hb/benefits-and-perks.md | 0.314 |  |

### L6_MONITOR

Can I buy a 200 USD monitor and get reimbursed?

Expected: hb/benefits-and-perks.md, hb/managing-work-devices.md

| # | NovaOpsChunk | cosine | NovaOpsChunkSentencePacking | cosine | Same |
| --- | --- | --- | --- | --- | --- |
| 1 | hb/benefits-and-perks.md | 0.450 | hb/benefits-and-perks.md | 0.394 | = |
| 2 | hb/managing-work-devices.md | 0.344 | hb/benefits-and-perks.md | 0.356 |  |
| 3 | hb/benefits-and-perks.md | 0.341 | hb/managing-work-devices.md | 0.308 |  |
| 4 | hb/benefits-and-perks.md | 0.327 | hb/getting-started.md | 0.278 |  |
| 5 | hb/managing-work-devices.md | 0.288 | hb/managing-work-devices.md | 0.248 | = |
| 6 | hb/getting-started.md | 0.271 | hb/titles-for-ops.md | 0.222 |  |
| 7 | hb/managing-work-devices.md | 0.260 | hb/benefits-and-perks.md | 0.217 |  |
| 8 | hb/titles-for-ops.md | 0.258 | hb/stateFMLA.md | 0.207 |  |
| 9 | hb/managing-work-devices.md | 0.258 | hb/managing-work-devices.md | 0.204 | = |
| 10 | hb/our-internal-systems.md | 0.239 | hb/managing-work-devices.md | 0.203 |  |

### L6_O4_MEETING

What should an O4 do after a meeting?

Expected: hb/titles-for-ops.md

| # | NovaOpsChunk | cosine | NovaOpsChunkSentencePacking | cosine | Same |
| --- | --- | --- | --- | --- | --- |
| 1 | hb/titles-for-ops.md | 0.488 | hb/titles-for-ops.md | 0.468 | = |
| 2 | hb/titles-for-ops.md | 0.473 | hb/titles-for-ops.md | 0.462 | = |
| 3 | hb/titles-for-ops.md | 0.453 | hb/titles-for-ops.md | 0.461 | = |
| 4 | hb/titles-for-ops.md | 0.442 | hb/titles-for-ops.md | 0.445 | = |
| 5 | hb/titles-for-ops.md | 0.437 | hb/titles-for-ops.md | 0.421 | = |
| 6 | hb/titles-for-ops.md | 0.433 | hb/our-rituals.md | 0.402 |  |
| 7 | hb/titles-for-ops.md | 0.415 | hb/titles-for-ops.md | 0.402 | = |
| 8 | hb/titles-for-ops.md | 0.414 | hb/titles-for-ops.md | 0.401 | = |
| 9 | hb/titles-for-ops.md | 0.413 | hb/titles-for-ops.md | 0.399 | = |
| 10 | hb/our-rituals.md | 0.411 | hb/how-we-work.md | 0.397 |  |

### L6_EQUITY_HELP

Do I need to disclose helping a friend's startup for equity only?

Expected: hb/moonlighting.md

| # | NovaOpsChunk | cosine | NovaOpsChunkSentencePacking | cosine | Same |
| --- | --- | --- | --- | --- | --- |
| 1 | hb/moonlighting.md | 0.414 | hb/moonlighting.md | 0.402 | = |
| 2 | hb/moonlighting.md | 0.395 | hb/moonlighting.md | 0.387 | = |
| 3 | hb/moonlighting.md | 0.392 | hb/moonlighting.md | 0.352 | = |
| 4 | hb/moonlighting.md | 0.386 | hb/moonlighting.md | 0.316 | = |
| 5 | hb/moonlighting.md | 0.358 | hb/severance.md | 0.254 |  |
| 6 | hb/moonlighting.md | 0.298 | hb/titles-for-support.md | 0.253 |  |
| 7 | hb/titles-for-support.md | 0.246 | hb/titles-for-designers.md | 0.245 |  |
| 8 | hb/titles-for-designers.md | 0.233 | hb/titles-for-designers.md | 0.222 | = |
| 9 | hb/titles-for-support.md | 0.229 | hb/titles-for-programmers.md | 0.220 |  |
| 10 | hb/our-internal-systems.md | 0.226 | hb/our-internal-systems.md | 0.218 | = |

### L6_ONE21_PREP_MANAGER

How should a manager prepare for a 1-1?

Expected: mp/1-1s.md

| # | NovaOpsChunk | cosine | NovaOpsChunkSentencePacking | cosine | Same |
| --- | --- | --- | --- | --- | --- |
| 1 | mp/1-1s.md | 0.616 | mp/1-1s.md | 0.629 | = |
| 2 | mp/1-1s.md | 0.591 | mp/1-1s.md | 0.598 | = |
| 3 | mp/1-1s.md | 0.545 | mp/1-1s.md | 0.588 | = |
| 4 | mp/1-1s.md | 0.537 | mp/1-1s.md | 0.542 | = |
| 5 | mp/navigating-difficult-conversations.md | 0.528 | mp/navigating-difficult-conversations.md | 0.507 | = |
| 6 | mp/coaching.md | 0.519 | mp/coaching.md | 0.502 | = |
| 7 | mp/coaching.md | 0.516 | mp/coaching.md | 0.500 | = |
| 8 | mp/giving-feedback.md | 0.515 | mp/navigating-difficult-conversations.md | 0.500 |  |
| 9 | mp/1-1s.md | 0.510 | mp/README.md | 0.491 |  |
| 10 | mp/conclusion.md | 0.506 | mp/giving-feedback.md | 0.488 |  |

### L6_PROMO

How do promotions work?

Expected: hb/making-a-career.md

| # | NovaOpsChunk | cosine | NovaOpsChunkSentencePacking | cosine | Same |
| --- | --- | --- | --- | --- | --- |
| 1 | hb/titles-for-support.md | 0.476 | hb/making-a-career.md | 0.514 |  |
| 2 | hb/making-a-career.md | 0.473 | hb/making-a-career.md | 0.475 | = |
| 3 | hb/making-a-career.md | 0.461 | hb/titles-for-programmers.md | 0.439 |  |
| 4 | hb/making-a-career.md | 0.452 | hb/titles-for-support.md | 0.426 |  |
| 5 | hb/making-a-career.md | 0.436 | hb/titles-for-designers.md | 0.411 |  |
| 6 | hb/titles-for-support.md | 0.422 | hb/titles-for-ops.md | 0.407 |  |
| 7 | hb/titles-for-ops.md | 0.417 | hb/titles-for-ops.md | 0.402 | = |
| 8 | hb/titles-for-programmers.md | 0.403 | hb/titles-for-support.md | 0.401 |  |
| 9 | hb/titles-for-support.md | 0.402 | hb/titles-for-QA.md | 0.398 |  |
| 10 | hb/titles-for-support.md | 0.393 | hb/making-a-career.md | 0.388 |  |

### L6_SEV_TIMING

I have 3 completed years and my role is eliminated. How much severance do I get, and when is it paid?

Expected: hb/severance.md

| # | NovaOpsChunk | cosine | NovaOpsChunkSentencePacking | cosine | Same |
| --- | --- | --- | --- | --- | --- |
| 1 | hb/severance.md | 0.588 | hb/severance.md | 0.564 | = |
| 2 | hb/severance.md | 0.585 | hb/severance.md | 0.540 | = |
| 3 | hb/severance.md | 0.568 | hb/severance.md | 0.516 | = |
| 4 | hb/severance.md | 0.550 | hb/severance.md | 0.440 | = |
| 5 | hb/severance.md | 0.518 | hb/benefits-and-perks.md | 0.302 |  |
| 6 | hb/severance.md | 0.418 | hb/benefits-and-perks.md | 0.301 |  |
| 7 | hb/managing-work-devices.md | 0.347 | hb/stateFMLA.md | 0.294 |  |
| 8 | hb/benefits-and-perks.md | 0.319 | hb/stateFMLA.md | 0.280 |  |
| 9 | hb/benefits-and-perks.md | 0.316 | hb/stateFMLA.md | 0.267 |  |
| 10 | hb/stateFMLA.md | 0.315 | hb/getting-started.md | 0.260 |  |

### L6_PROMO_DECLINED

If my promotion packet is declined, what should my manager tell me, and can I transfer to another team instead?

Expected: hb/making-a-career.md

| # | NovaOpsChunk | cosine | NovaOpsChunkSentencePacking | cosine | Same |
| --- | --- | --- | --- | --- | --- |
| 1 | hb/making-a-career.md | 0.542 | hb/making-a-career.md | 0.529 | = |
| 2 | hb/making-a-career.md | 0.492 | hb/making-a-career.md | 0.494 | = |
| 3 | hb/making-a-career.md | 0.481 | hb/making-a-career.md | 0.463 | = |
| 4 | hb/making-a-career.md | 0.474 | hb/titles-for-programmers.md | 0.450 |  |
| 5 | hb/making-a-career.md | 0.450 | hb/making-a-career.md | 0.450 | = |
| 6 | hb/making-a-career.md | 0.437 | hb/making-a-career.md | 0.434 | = |
| 7 | hb/titles-for-programmers.md | 0.414 | hb/titles-for-support.md | 0.392 |  |
| 8 | hb/titles-for-support.md | 0.412 | hb/titles-for-ops.md | 0.384 |  |
| 9 | hb/titles-for-support.md | 0.402 | hb/titles-for-support.md | 0.370 | = |
| 10 | hb/titles-for-designers.md | 0.399 | hb/titles-for-QA.md | 0.369 |  |

### PROMO_REPORT_MANAGER

How do I get one of my reports promoted?

Expected: mp/promotion.md

| # | NovaOpsChunk | cosine | NovaOpsChunkSentencePacking | cosine | Same |
| --- | --- | --- | --- | --- | --- |
| 1 | hb/making-a-career.md | 0.393 | mp/promotion.md | 0.389 |  |
| 2 | hb/titles-for-support.md | 0.389 | hb/titles-for-QA.md | 0.385 |  |
| 3 | mp/promotion.md | 0.383 | hb/making-a-career.md | 0.384 |  |
| 4 | mp/promotion.md | 0.381 | hb/titles-for-support.md | 0.377 |  |
| 5 | mp/promotion.md | 0.371 | hb/titles-for-programmers.md | 0.372 |  |
| 6 | hb/making-a-career.md | 0.371 | hb/titles-for-ops.md | 0.369 |  |
| 7 | mp/promotion.md | 0.370 | mp/promotion.md | 0.367 | = |
| 8 | hb/titles-for-ops.md | 0.369 | mp/promotion.md | 0.366 |  |
| 9 | hb/titles-for-support.md | 0.366 | hb/titles-for-designers.md | 0.359 |  |
| 10 | mp/promotion.md | 0.364 | hb/titles-for-support.md | 0.356 |  |

### REWRITE_TIMEOFF_QUIT

what happens to my time off if I quit?

Expected: hb/severance.md

| # | NovaOpsChunk | cosine | NovaOpsChunkSentencePacking | cosine | Same |
| --- | --- | --- | --- | --- | --- |
| 1 | hb/benefits-and-perks.md | 0.418 | hb/severance.md | 0.402 |  |
| 2 | hb/severance.md | 0.408 | hb/severance.md | 0.368 | = |
| 3 | hb/managing-work-devices.md | 0.386 | hb/benefits-and-perks.md | 0.349 |  |
| 4 | hb/severance.md | 0.380 | hb/stateFMLA.md | 0.348 |  |
| 5 | hb/severance.md | 0.362 | hb/benefits-and-perks.md | 0.346 |  |
| 6 | hb/severance.md | 0.353 | hb/severance.md | 0.329 | = |
| 7 | hb/stateFMLA.md | 0.338 | hb/stateFMLA.md | 0.311 | = |
| 8 | hb/severance.md | 0.337 | hb/stateFMLA.md | 0.303 |  |
| 9 | hb/benefits-and-perks.md | 0.332 | hb/severance.md | 0.289 |  |
| 10 | hb/benefits-and-perks.md | 0.332 | hb/severance.md | 0.281 |  |

### REWRITE_SIDE_JOB_LAPTOP

Can I take a part-time job at another software company, and how long do I have to return my laptop when I leave?

Expected: hb/moonlighting.md, hb/managing-work-devices.md

| # | NovaOpsChunk | cosine | NovaOpsChunkSentencePacking | cosine | Same |
| --- | --- | --- | --- | --- | --- |
| 1 | hb/managing-work-devices.md | 0.587 | hb/managing-work-devices.md | 0.480 | = |
| 2 | hb/managing-work-devices.md | 0.495 | hb/managing-work-devices.md | 0.466 | = |
| 3 | hb/managing-work-devices.md | 0.456 | hb/moonlighting.md | 0.449 |  |
| 4 | hb/moonlighting.md | 0.446 | hb/moonlighting.md | 0.442 | = |
| 5 | hb/moonlighting.md | 0.435 | hb/moonlighting.md | 0.435 | = |
| 6 | hb/moonlighting.md | 0.418 | hb/moonlighting.md | 0.427 | = |
| 7 | hb/moonlighting.md | 0.409 | hb/managing-work-devices.md | 0.424 |  |
| 8 | hb/managing-work-devices.md | 0.408 | hb/severance.md | 0.401 |  |
| 9 | hb/stateFMLA.md | 0.399 | hb/managing-work-devices.md | 0.399 |  |
| 10 | hb/moonlighting.md | 0.397 | hb/benefits-and-perks.md | 0.397 |  |

### RECENCY_SEV_2024

If I've worked here for 3 years and get laid off, how much severance do I get?

Expected: hb/severance.md

| # | NovaOpsChunk | cosine | NovaOpsChunkSentencePacking | cosine | Same |
| --- | --- | --- | --- | --- | --- |
| 1 | hb/severance.md | 0.551 | hb/severance.md | 0.528 | = |
| 2 | hb/severance.md | 0.541 | hb/severance.md | 0.495 | = |
| 3 | hb/severance.md | 0.517 | hb/severance.md | 0.477 | = |
| 4 | hb/severance.md | 0.478 | hb/severance.md | 0.391 | = |
| 5 | hb/severance.md | 0.475 | hb/benefits-and-perks.md | 0.318 |  |
| 6 | hb/severance.md | 0.372 | hb/benefits-and-perks.md | 0.311 |  |
| 7 | hb/stateFMLA.md | 0.328 | hb/stateFMLA.md | 0.302 | = |
| 8 | hb/benefits-and-perks.md | 0.327 | hb/stateFMLA.md | 0.297 |  |
| 9 | hb/benefits-and-perks.md | 0.324 | hb/benefits-and-perks.md | 0.289 | = |
| 10 | hb/managing-work-devices.md | 0.323 | hb/stateFMLA.md | 0.284 |  |
