| store line | task | DIAG-006 mechanism | failed files | records class | try 1 | try 2 | same? | pair s (1, 2) | red gate s | pair / gate |
|---|---|---|---|---|---|---|---|---|---|---|
| 16443 | SEL-076 | T | 1 | unshared | flake | flake | yes | 44, 40 | 2141 | 0.02, 0.02 |
| 17455 | SEL-094 | G | 0 | unclassed | the red gate named no failed file: nothing runs (unclassed) |  |  |  | 1 |  |
| 17515 | SEL-094 | G | 0 | unclassed | the red gate named no failed file: nothing runs (unclassed) |  |  |  | 0 |  |
| 17686 | SEL-099 | G | 0 | unclassed | the red gate named no failed file: nothing runs (unclassed) |  |  |  | 0 |  |
| 19533 | SEL-136 | G | 52 | branch | none | none | yes | 604, 607 | 1929 | 0.31, 0.31 |
| 20329 | SEL-145 | T | 1 | unshared | flake | flake | yes | 56, 57 | 2465 | 0.02, 0.02 |
| 20391 | SEL-148 | T | 1 | main | flake | flake | yes | 50, 49 | 2320 | 0.02, 0.02 |
| 22539 | DIAG-004 | T | 1 | unshared | flake | flake | yes | 356, 315 | 3309 | 0.11, 0.10 |
| 22565 | SEL-155 | T | 1 | unshared | flake | flake | yes | 162, 176 | 3687 | 0.04, 0.05 |
| 22611 | SEL-162 | T | 1 | unshared | flake | flake | yes | 153, 165 | 3655 | 0.04, 0.05 |
| 22651 | SEL-166 | T | 1 | main | flake | flake | yes | 136, 161 | 3700 | 0.04, 0.04 |
| 22756 | DIAG-008 | T | 1 | unshared | flake | flake | yes | 385, 343 | 3565 | 0.11, 0.10 |
| 22809 | SEL-168R | B | 1 | unshared | branch | branch | yes | 19, 21 | 2479 | 0.01, 0.01 |
| 22934 | SEL-204 | B | 3 | unshared | branch | branch | yes | 453, 436 | 2648 | 0.17, 0.16 |

blocks in the checkpoint: 14; blocks whose files ran: 11; same class on both tries: 11 of 11
pair seconds: median 162, max 607 (n 22 pairs)
red gate seconds of the blocks run: median 2648; a quarter 662
pair / red gate: median 0.044, max 0.315
classes by DIAG-006 mechanism (each list one block's tries):
  B: [['branch', 'branch'], ['branch', 'branch']]
  G: [['none', 'none']]
  T: [['flake', 'flake'], ['flake', 'flake'], ['flake', 'flake'], ['flake', 'flake'], ['flake', 'flake'], ['flake', 'flake'], ['flake', 'flake'], ['flake', 'flake']]
