# git and seldon's path matcher over generated bracket patterns (SEL-304)

Reference: `git check-ignore` on this machine, `core.ignorecase` off. Reproduce one section with
`python docs/evidence/wildmatch_brackets/compare.py <heading>`; "Before" ran the same script over `seldon/core/wildmatch.py` at `b1fcf7c1`.

**The criterion, from the task's step 3:** no disagreement on any pattern seldon reads. One would refute the new `_class`.
**Found:** none. The two patterns refused though git matches something hold a letter outside ASCII inside brackets, and are refused on purpose.

## Before the change

- 4209 patterns, 129 paths each: 542961 pairs, 27 s. git version 2.50.1 (Apple Git-155).
- Patterns read, not refused, that disagree on some path: **1940** (1274 miss a path git matches, 1011 match a path git does not).
- Patterns refused at load: 656, of which git matches some path with 478.

The 40 shortest that disagree:

| Pattern | git matches, seldon does not | seldon matches, git does not |
|---|---|---|
| `a?b` |  | \xe9 \u65e5 |
| `a??b` | \xe9 |  |
| `a[\]b` |  | \\ |
| `a[é]b` |  | \xe9 |
| `a[\]]b` | ] |  |
| `a[!a]b` |  | \xe9 \u65e5 |
| `a[^a]b` |  | \xe9 \u65e5 |
| `a[!d]b` |  | \xe9 \u65e5 |
| `a[^d]b` |  | \xe9 \u65e5 |
| `a[!-]b` |  | \xe9 \u65e5 |
| `a[^-]b` |  | \xe9 \u65e5 |
| `a[!]]b` |  | \xe9 \u65e5 |
| `a[^]]b` |  | \xe9 \u65e5 |
| `a[![]b` |  | \xe9 \u65e5 |
| `a[^[]b` |  | \xe9 \u65e5 |
| `a[!!]b` |  | \xe9 \u65e5 |
| `a[^!]b` |  | \xe9 \u65e5 |
| `a[!^]b` |  | \xe9 \u65e5 |
| `a[^^]b` |  | \xe9 \u65e5 |
| `a[!/]b` |  | \xe9 \u65e5 |
| `a[^/]b` |  | \xe9 \u65e5 |
| `a[!:]b` |  | \xe9 \u65e5 |
| `a[^:]b` |  | \xe9 \u65e5 |
| `a[\-]b` |  | \\ |
| `a[\d]b` |  | \\ |
| `a[!é]b` |  | \u65e5 |
| `a[\é]b` |  | \\ \xe9 |
| `a[!\]]b` | \x01 \x02 \x03 \x04 \x05 \x06 \x07 \x08 and 117 more |  |
| `a[^\]]b` | \x01 \x02 \x03 \x04 \x05 \x06 \x07 \x08 and 117 more |  |
| `a[!\-]b` | \\ | \xe9 \u65e5 |
| `a[^\-]b` | \\ | \xe9 \u65e5 |
| `a[!\d]b` | \\ | \xe9 \u65e5 |
| `a[^\d]b` | \\ | \xe9 \u65e5 |
| `a[a\]]b` | ] a |  |
| `a[d\]]b` | ] d |  |
| `a[!-a]b` | 0 1 2 3 4 5 6 7 and 41 more | - \xe9 \u65e5 |
| `a[^-a]b` | 0 1 2 3 4 5 6 7 and 41 more | - \xe9 \u65e5 |
| `a[!-d]b` | 0 1 2 3 4 5 6 7 and 44 more | - \xe9 \u65e5 |
| `a[^-d]b` | 0 1 2 3 4 5 6 7 and 44 more | - \xe9 \u65e5 |
| `a[!-[]b` | 0 1 2 3 4 5 6 7 and 35 more | - \xe9 \u65e5 |

Refused here though git matches something (the 20 shortest):

| Pattern | git matches | refusal |
|---|---|---|
| `a[f-a]b` | f | x: pattern 'a[f-a]b' does not compile: bad character range f-a at position 7 |
| `a[!--]b` | \x01 \x02 \x03 \x04 \x05 \x06 \x07 \x08 and 117 more | x: pattern 'a[!--]b' does not compile: bad character range /-- at position 3 |
| `a[^--]b` | \x01 \x02 \x03 \x04 \x05 \x06 \x07 \x08 and 117 more | x: pattern 'a[^--]b' does not compile: bad character range /-- at position 3 |
| `a[!-!]b` | \x01 \x02 \x03 \x04 \x05 \x06 \x07 \x08 and 116 more | x: pattern 'a[!-!]b' does not compile: bad character range /-! at position 3 |
| `a[^-!]b` | \x01 \x02 \x03 \x04 \x05 \x06 \x07 \x08 and 116 more | x: pattern 'a[^-!]b' does not compile: bad character range /-! at position 3 |
| `a[\][]b` | [ ] | x: pattern 'a[\\][]b' has an unclosed '[' at 4 |
| `a[\--]b` | - | x: pattern 'a[\\--]b' does not compile: bad character range \\-- at position 7 |
| `a[\-[]b` | - [ | x: pattern 'a[\\-[]b' does not compile: bad character range \\-\[ at position 7 |
| `a[\-!]b` | ! - | x: pattern 'a[\\-!]b' does not compile: bad character range \\-! at position 7 |
| `a[\-/]b` | - | x: pattern 'a[\\-/]b' does not compile: bad character range \\-/ at position 7 |
| `a[\-:]b` | - : | x: pattern 'a[\\-:]b' does not compile: bad character range \\-: at position 7 |
| `a[--!]b` | - | x: pattern 'a[--!]b' does not compile: bad character range --! at position 7 |
| `a[]--]b` | ] | x: pattern 'a[]--]b' does not compile: bad character range \]-- at position 7 |
| `a[]-[]b` | ] | x: pattern 'a[]-[]b' does not compile: bad character range \]-\[ at position 7 |
| `a[]-!]b` | ] | x: pattern 'a[]-!]b' does not compile: bad character range \]-! at position 7 |
| `a[[--]b` | [ | x: pattern 'a[[--]b' does not compile: bad character range \[-- at position 7 |
| `a[[-!]b` | [ | x: pattern 'a[[-!]b' does not compile: bad character range \[-! at position 7 |
| `a[!f-a]b` | \x01 \x02 \x03 \x04 \x05 \x06 \x07 \x08 and 117 more | x: pattern 'a[!f-a]b' does not compile: bad character range f-a at position 4 |
| `a[^f-a]b` | \x01 \x02 \x03 \x04 \x05 \x06 \x07 \x08 and 117 more | x: pattern 'a[^f-a]b' does not compile: bad character range f-a at position 4 |
| `a[a-\f]b` | a b c d e f | x: pattern 'a[a-\\f]b' does not compile: bad character range a-\\ at position 7 |

## After the change

- 4209 patterns, 129 paths each: 542961 pairs, 27 s. git version 2.50.1 (Apple Git-155).
- Patterns read, not refused, that disagree on some path: **0** (0 miss a path git matches, 0 match a path git does not).
- Patterns refused at load: 792, of which git matches some path with 2.

Refused here though git matches something (the 20 shortest):

| Pattern | git matches | refusal |
|---|---|---|
| `a[!é]b` | \x01 \x02 \x03 \x04 \x05 \x06 \x07 \x08 and 118 more | x: pattern 'a[!é]b' holds 'é' inside brackets: git compares bytes, so a letter outside ASCII is never matched there; write one pattern per letter |
| `a[a-é]b` | a b c d e f g h and 23 more | x: pattern 'a[a-é]b' holds 'é' inside brackets: git compares bytes, so a letter outside ASCII is never matched there; write one pattern per letter |
