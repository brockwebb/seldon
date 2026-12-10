## Tests carrying a ceiling, by SEL-188R class and whether AD-041's migration moves them

| class | moves / stays | tests |
|---|---|---|
| R1 | moves | 23 |
| R1 | stays | 35 |
| R2 | moves | 11 |
| R2 | stays | 9 |
| W | stays | 22 |
| W-adapter | stays | 22 |
| not a scaffold test | - | 99 |
| all | | 221 |

## Baseline of the number to watch

| ISO week | gates with a JUnit | red gates (1 to 10 failed tests) | of those, every failed test passed again later on an unchanged test file |
|---|---|---|---|
| 2026-W49 | 70 | 5 | 4 |
| 2026-W50 | 67 | 10 | 9 |
