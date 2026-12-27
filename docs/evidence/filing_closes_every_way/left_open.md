# Filings left open although their answer was finished

Read on 2026-12-27 by `survey.py` in this directory, over the 20 graphs whose checkouts are beside seldon. It looked at every
completed, verified or superseded task and the filings its record or its header names. Every graph could be read.

**Five filings were left open. Seldon's two are closed; three are left for their own repositories.**

| Repository | Filing | Answered by | How it was lost | Now |
|---|---|---|---|---|
| seldon | `d5747148` | SEL-161 (`b7498272`), completed 2026-12-09 | named by `--answers` on the branch, no header | closed by this task |
| seldon | `cdeb2ec7` | SEL-166 (`21c38a01`), superseded by SEL-221 (`2b98947e`), completed 2026-12-10 | the supersede did not carry it | closed by this task |
| factory | `552a6989` | FAC-681 (`79d34489`), completed 2026-12-27 | named by `--answers` on the branch, no header | open |
| icsp_notebook | `6e3aabf5` | ICSP-001 (`fc546228`), completed 2026-12-13 | the same | open |
| icsp_notebook | `466cd51e` | ICSP-001 (`fc546228`) | the same | open |

## How seldon's two were closed

Each answering task's work is on main and its return was already registered in factory, so `seldon cc return` closed the filing by
that return and wrote no second one.

- `d5747148`, by factory FAC-343.
- `cdeb2ec7`, by factory FAC-378, which is SEL-221's return. SEL-166's own code is on main as `d413bce2`, landed by SEL-221.

A second reading found none left open in seldon.

## The three that are left

Their returns are filed too (factory FAC-685 and FAC-434), so one command each closes them. Nothing was written there.

In `/Users/brock/GitHub/factory`:

    seldon cc return 79d34489 --answers factory:552a6989

In `/Users/brock/GitHub/icsp_notebook`:

    seldon cc return fc546228 --answers icsp_notebook:6e3aabf5 --answers icsp_notebook:466cd51e

## What the reading cannot see

A filing whose answer was never recorded anywhere: neither a header nor `--answers`. SEL-122's was one, closed by hand by SEL-129.
