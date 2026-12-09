# SEL-204 Part A step 1: what the sources say about a Part's reading

Read 2026-12-09 by the SEL-204 session (task `0c6c975e`). The task's Network header is `none`, so no source was fetched
in this session. External sources are read through the receipts and summaries AD-037 and AD-032 hold; what is stated
from the standard's well-known text, and not from a held copy, is marked so.

## The search that was run first (CLAUDE.md doctrine, section 1)

- `seldon prior-art search --graphs "earned value cost performance index stability status date variance analysis"`
  (2026-12-09): 55 rows from `seldon-biblio` (release `seldon_biblio_graph_20261111_sel037`) and 43 from `library`
  (release `library_graph_20261203_sq178_relocate`). None is an earned-value source; the nearest is
  `doc_nasa_swe_072_1` ("the project manager shall regularly hold reviews of software schedule activities, status,
  performance metrics"). The graphs hold no EVM text.
- `seldon prior-art search --internal "CPI huddle milestone part_complete earned value"`: two hits, both seldon:
  `docs/design/AD-037_in_process_quality_control_for_dispatched_sessions.md:215` (R6) and
  `docs/decisions/register/00256_seldon-ad-037-r6_accept.yaml`. No other repository decided a Part reading.

So the held sources are AD-037's (its web receipt for PMI 2003, `https://www.pmi.org/learning/library/earned-value-controlling-forecasting-performance-7653`,
retrieved 2026-10-11, and ANSI/EIA-748 as it names it), AD-032 FC-10 and FC-15 with their Shewhart and Montgomery
citations, and SEL-158 with its two addenda and RESULT.

## What each says

### ANSI/EIA-748 and PMI 2003 (AD-037 section 2, "Earned value")

AD-037 holds: CPI = earned value / actual cost; "both compare work done against budget at milestones".

- **(a) When earned value is read.** At a *status date* (the data date, the cut-off of a reporting period). The
  budgeted cost of work performed is the budget of all work complete *by that date*, and the actual cost is the cost
  booked through the same date. Earned value and actual cost are therefore read at one instant over one set of
  completed work. (Standard EVM practice; stated from the standard, not a held copy.) The station's old rule broke
  this: it paired the tokens of the session at the time of the *last* record written (the status date) with the
  shares of only the Parts whose records came *before* this one in the file, so three Parts completed by one status
  date got three different readings.
- **(b) Who explains a variance and when.** ANSI/EIA-748's analysis guidelines: at least once per reporting period
  the manager responsible for the work (the control account manager) explains variances past the program's
  thresholds, with their reasons and the corrective action. (Stated from the standard, not a held copy.) The
  explanation is given by the one who did the work, while the work can still be steered. DIAG-003 found the
  opposite: every cpi huddle since FRICTION-002 was written within seconds of the Stop gate's last record or after
  the finish, when the session that could answer it was ending or gone, and none was closed.
- **(c) A hand limit against a computed one.** EVM variance thresholds are set by the program (by hand). The same
  literature finds the early reading unstable: the cumulative CPI of a contract changes little once the work is
  about 20% complete and is not a stable estimate before then (Christensen and Heise 1993, stated from knowledge, not
  a held copy). A first Part here carries the launch's reading-in (tokens at a launch's first Part record: median
  about 132,000, never under 42,844; `docs/evidence/diag003/by_size_and_week.txt`), which no Part's share budgets.

### AD-032 FC-10 and FC-15 (held: `docs/design/AD-032_factory_control_design.md` lines 93, 111, 138)

- **(c)** "Control limits computed from the process separate common-cause from assignable-cause variation (Shewhart
  1931). Specification limits come from the customer and are a different thing (Montgomery 2020)." FC-10: each rated
  stage carries specification limits and control limits "computed from its own baseline"; "A first reading is
  reported, not gated"; a reading outside the control limits but within specification "opens a huddle without
  stopping".
- **FC-15:** "Every job ... records estimate, actual and their ratio. The release report charts the ratio as an
  individuals chart with control limits (FC-10)." The unit charted is the **job**, not a Part within it.
- **(a) and (b):** silent on the status date; FC-29 says the huddle diagnoses the cause one level down, which needs
  someone who can read that level while it is there.

### AD-037-R6 (c) and R8 (held)

- R6 (c): "CPI below 0.8 opens a huddle without stopping. No measured basis; FC-15's charted ratio replaces it once
  10 tasks exist." The condition it set is met: the stores hold 1,391 launches with a final reading (DIAG-003), and
  `stations.chart` draws R8's chart from `qc.chart_min_points` (10) rows.
- R8: CPI is charted per project; "A first reading is reported, not gated."

### SEL-158, ADDENDUM 01, ADDENDUM 02 and RESULT (held: `cc_tasks/2026-12-06_SEL-158_*`)

- The spend reading against the estimate is a **look**, written once per launch as `spend_estimate_passed`; the
  points are **parameters** computed from the measured spread of actual over estimate (ADDENDUM 01); and ADDENDUM 02,
  on the operator's words: "We are only monitoring ... The records are there to be charted"; "Add no new detector."
- So the launch already has one spend signal, read once per launch, from a parameter of the record.

## What this task does with them

- **(a) Do what they say.** Earned at a reading is the planned share of every Part whose `part_complete` carries a
  token count no higher than the reading's: every Part complete by the status date is earned (EVM's status date).
  Parts recorded together get one reading.
- **(b) Do what they say, as far as this machine can.** A reading is taken for every launch, once after the session
  exits and before the merge round, so the record is complete when the merge round and the check-in read it. The
  session cannot be asked after it exits; the variance it would explain is the job's, read by the check-in from
  SEL-158's `spend_estimate_passed` and FC-15's chart. No Part-level explanation is asked for, because (c) shows the
  Part-level reading is not a stable signal to explain.
- **(c) Do what they say.** The hand line 0.8 is retired as R6 (c) itself said it would be. FC-10's computed control
  limits belong to FC-15's chart, whose unit is the job; a Part reading is not a rational subgroup of that process (a
  first Part carries the launch's reading-in, a last Part the whole), so limits computed over Part readings would mix
  two processes (Shewhart's rational subgrouping; Montgomery). The milestone keeps its `cpi` as a row for R8's chart.
- **Departure, with its evidence:** FC-10's "outside control limits but within specification opens a huddle" is not
  built here for the job-level chart either. The job's spend signal already exists as SEL-158's parameterised look,
  and ADDENDUM 02 forbids a new detector ("Add no new detector"); whether a job-level control-limit excursion should
  also open a huddle is the operator's future design (ADDENDUM 02 item 3) and is named as an open item in the RESULT.
