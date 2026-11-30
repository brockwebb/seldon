# Filing from factory: a task refused for a missing prior-art verdict stays refused, and nothing does the missing work

**Kind:** filing
**Filed by:** factory
**Date:** 2026-11-30
**Reporter:** factory coordinator, Desktop thread FCT-10, from the operator's words of 2026-11-29 23:00 EST (factory FAC-125 holds the receipt).

## What was experienced

Twice in three hours a task was refused `governing_unverified` (c14) and the refusal was the end of it:

- critical-thinking-ai `52db96cd` (REVIEW-001-F1R), refused every pass since 2026-11-30T01:13:58Z. Its governing note, `docs/design/DN-001_ADDENDUM_07_...md`, has no `### External` and no `### Internal` subsection (`seldon prior-art verify`, run 03:38Z: FAIL, two problems). The dispatcher marked it notified at 02:18Z. No session, check-in or task has done the searches.
- factory `2ac39bc3` (FAC-122), refused at 03:43Z because its Governing line named a draft note with no verdict. The author removed the reference and re-filed. The task moved; the note still has no prior art.

In both cases the missing thing is work an agent can do inside its standing autonomy: run the two search arms, write the two subsections, run the verify. The refusal names the command. Nothing in the loop turns the refusal into that work, so the task waits for a person or gets routed around.

His words: "shouldn't an agent say, okay, we don't have prior art, so I will go do it and get it done instead of having a stupid fucking refusal?" and "Not from another check, not from another brittle, complex way of handling it, but a way of enabling more autonomy and freedom to solve the problems."

## What factory asks

1. When a task is refused for a prerequisite an agent can produce (a prior-art verdict is the case seen; there may be others in the criteria), what does seldon intend should happen next, and who does it?
2. How many of the dispatcher's refusal criteria are of this kind, where the remedy is a known piece of agent work and not a judgment only a person holds?
3. He asked that the answer not be another check. Factory reports that constraint as his.

## What factory does meanwhile

FAC-125 tells factory's own check-in and coordinator, in their template and procedure, to produce what a refusal names as missing before reporting, and files the task that adds the prior art to critical-thinking-ai's addendum.
