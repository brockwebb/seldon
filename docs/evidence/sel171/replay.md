# SEL-171 Part B step 4: SEL-169's 7 days of merges, planned by the built planner

106 merges since 2026-11-29T13:00 (SEL-169's list), 85 of which change a `.py` file. Each was planned by `gate_plan.plan` at its own commit against the commit before it, with this branch's gate block, against the one table (recorded on `5c8607768c`, after every merge) with its staleness checks off: the same counterfactual as SEL-169's reading C, a current table for every merge (`tools/replay_built.py` says why). Weights: test-seconds per file from the gate's whole-suite junit, 16,013 test-seconds over 321 files, 2,760 s of wall time at `-n 6`.

| | plans full | plans selected | median share of test-seconds | 25th to 75th | worst | mean | more than half | 10% or less |
|---|---|---|---|---|---|---|---|---|
| built planner | 6 | 79 | 0.710 | 0.213 to 0.832 | 1.00 | 0.580 | 58 | 15 |
| SEL-169 reading C, as measured | 6 | 79 | 0.781 | | 1.00 | 0.648 | | |
| reading C, files that existed at the merge | 6 | 79 | 0.707 | | 1.00 | 0.580 | | |

**Plans forced whole, by named path:** `conftest: tests/conftest.py` 1; `full_path: pyproject.toml` 3; `gate_config_changed: seldon.yaml` 2. They are R32's own causes, the same 6 as reading C.

**Seconds over the week:** the 85 code changes would have run 789,188 test-seconds instead of 1,361,108; 571,921 saved, 35.7 whole-suite runs, about 27.4 hours of gate wall time at the junit's ratio of test-seconds to wall seconds (a scoped run at `-n 4` has its own start-up cost, so this is an estimate, not a measurement).

## Where it differs from reading C, and why

- **C's 0.781 median counted tests that did not exist yet.** C selected from the table's 321 test files; at an earlier merge some of them were not written. 1,623 such file-selections over the week. With them taken out, C's median is 0.707 and its mean 0.580, against the built planner's 0.710 and 0.580.
- **Like for like, 6 of 85 plans differ by more than one point; the largest by 0.079.** Two causes: the planner builds its name index from the merge's own tree, where C built it once from the table's later tree (a function that loads a changed name at one commit and not the other); and the planner adds the declared source readers and, for a function the merge's tree had and the table's commit did not (in the gate: one main gained after the table), every importer of its module (7 merges widened). In the gate the table and the tree are at most `max_age_s` apart, so the first cause shrinks to the drift since the last re-record.
- **No plan went full that C did not, and none the other way.**

## Every code change

| merge | branch | built | C | C, present | full by |
|---|---|---|---|---|---|
| `4ea20acb` | worktree-zany-zooming-fiddle | 0.646 | 0.847 | 0.646 |  |
| `777cac73` | worktree-streamed-discovering-castle | 0.699 | 0.971 | 0.699 |  |
| `b20a3e28` | worktree-twinkling-swimming-comet | full | full | full | full_path: pyproject.toml |
| `3e708f1f` | worktree-buzzing-meandering-jellyfish | 0.209 | 0.296 | 0.209 |  |
| `c96988e0` | worktree-snappy-swinging-bonbon | 0.735 | 0.969 | 0.707 |  |
| `a22544c5` | worktree-bright-prancing-quokka | 0.640 | 0.841 | 0.640 |  |
| `49e0f1e7` | worktree-parsed-frolicking-jellyfish | 0.699 | 0.935 | 0.702 |  |
| `ce5deb78` | worktree-resilient-knitting-rose | full | full | full | full_path: pyproject.toml |
| `c9e4ad74` | worktree-frolicking-noodling-metcalfe | 0.719 | 0.962 | 0.719 |  |
| `5810bab1` | worktree-joyful-imagining-tulip | 0.613 | 0.763 | 0.613 |  |
| `eb643cb9` | worktree-silly-booping-graham | 0.700 | 0.935 | 0.700 |  |
| `0e46c4b2` | worktree-eventual-splashing-gray | 0.575 | 0.742 | 0.575 |  |
| `58079eb9` | worktree-hashed-sniffing-wall | 0.753 | 1.000 | 0.753 |  |
| `24418c58` | worktree-floating-percolating-lobster | full | full | full | full_path: pyproject.toml |
| `18eb9dff` | worktree-wobbly-marinating-liskov | 0.245 | 0.276 | 0.245 |  |
| `6ee1ffec` | worktree-rosy-dancing-hearth | 0.659 | 0.837 | 0.659 |  |
| `f8d4d214` | worktree-foamy-sprouting-map | 0.700 | 0.883 | 0.700 |  |
| `6dd5d615` | worktree-eventual-popping-kite | 0.595 | 0.739 | 0.595 |  |
| `6f391fbf` | worktree-inherited-sauteeing-nest | 0.581 | 0.741 | 0.581 |  |
| `087c2f37` | worktree-nested-popping-pond | 0.714 | 0.932 | 0.714 |  |
| `615752be` | worktree-dreamy-petting-ladybug | 0.086 | 0.086 | 0.086 |  |
| `ca1abae5` | worktree-resilient-mixing-pancake | 0.780 | 0.972 | 0.755 |  |
| `44c6aa76` | worktree-cheerful-wishing-starlight | full | full | full | conftest: tests/conftest.py |
| `70525ef6` | worktree-frolicking-bouncing-snowflake | 0.094 | 0.094 | 0.094 |  |
| `07991b9b` | worktree-resilient-stirring-walrus | 0.094 | 0.094 | 0.094 |  |
| `f37c2902` | worktree-zany-shimmying-dove | 0.734 | 0.950 | 0.745 |  |
| `25942559` | worktree-nested-sleeping-pretzel | 0.729 | 0.931 | 0.728 |  |
| `8acce1f4` | worktree-refactored-discovering-popcorn | 0.127 | 0.134 | 0.127 |  |
| `cfdfc4ad` | worktree-breezy-sparking-horizon | 0.771 | 0.971 | 0.771 |  |
| `2baebcb7` | worktree-typed-bouncing-shore | full | full | full | gate_config_changed: seldon.yaml |
| `b0809572` | worktree-tingly-frolicking-shell | 0.775 | 0.956 | 0.775 |  |
| `9a4496ca` | worktree-compressed-percolating-valiant | 0.801 | 0.943 | 0.802 |  |
| `784283a0` | worktree-foamy-dreaming-knuth | 0.805 | 0.946 | 0.805 |  |
| `f9a1eb60` | worktree-pure-mixing-hinton | 0.834 | 0.968 | 0.834 |  |
| `b8313c93` | worktree-synchronous-wandering-whistle | 0.091 | 0.093 | 0.091 |  |
| `c7edbecd` | worktree-fancy-plotting-kernighan | 0.633 | 0.708 | 0.633 |  |
| `928ae338` | worktree-scalable-scribbling-hejlsberg | 0.085 | 0.085 | 0.085 |  |
| `74c1051e` | worktree-hidden-mixing-widget | 0.860 | 0.969 | 0.860 |  |
| `1507927f` | worktree-sunny-doodling-hamster | 0.648 | 0.696 | 0.641 |  |
| `8f16a8e3` | worktree-jiggly-orbiting-forest | 0.147 | 0.188 | 0.147 |  |
| `16ad76fb` | worktree-typed-questing-sloth | 0.085 | 0.085 | 0.085 |  |
| `6eb24625` | worktree-zany-swimming-gray | 0.832 | 0.931 | 0.832 |  |
| `829eb36f` | worktree-mutable-wiggling-umbrella | 0.628 | 0.750 | 0.707 |  |
| `779cb8ea` | worktree-vast-doodling-summit | 0.710 | 0.746 | 0.709 |  |
| `bcf5535e` | worktree-drifting-hopping-reef | 0.720 | 0.750 | 0.719 |  |
| `a141d203` | worktree-calm-beaming-bubble | 0.928 | 1.000 | 0.928 |  |
| `98d674f6` | worktree-immutable-noodling-cosmos | 0.757 | 0.760 | 0.714 |  |
| `60a4e990` | worktree-dynamic-gathering-stroustrup | 0.054 | 0.054 | 0.054 |  |
| `8335ab3e` | worktree-moonlit-launching-trinket | 0.189 | 0.190 | 0.189 |  |
| `6cdac681` | worktree-typed-exploring-thompson | 0.085 | 0.085 | 0.085 |  |
| `b134b610` | worktree-compressed-launching-canyon | 0.855 | 0.919 | 0.855 |  |
| `c21da305` | worktree-partitioned-cuddling-pixel | 0.898 | 0.962 | 0.898 |  |
| `4ab7a497` | worktree-abstract-stargazing-beaver | 0.217 | 0.241 | 0.217 |  |
| `bdef4909` | worktree-memoized-finding-patterson | 0.104 | 0.111 | 0.104 |  |
| `e29f3ec9` | worktree-glimmering-marinating-oasis | 0.944 | 1.000 | 0.944 |  |
| `83a0bea0` | worktree-fuzzy-chasing-donut | 0.786 | 0.811 | 0.786 |  |
| `d14d5c7f` | worktree-precious-cooking-breeze | 0.952 | 1.000 | 0.952 |  |
| `60765c9a` | worktree-zippy-watching-whistle | 0.891 | 0.933 | 0.891 |  |
| `7f0de17c` | worktree-parsed-waddling-kay | 0.043 | 0.049 | 0.043 |  |
| `53df9af4` | worktree-sprightly-inventing-bumblebee | 0.657 | 0.671 | 0.656 |  |
| `9e9a57ff` | worktree-squishy-enchanting-stallman | 0.863 | 0.943 | 0.909 |  |
| `522f680b` | worktree-smooth-conjuring-brook | 0.154 | 0.161 | 0.148 |  |
| `a363e43f` | worktree-modular-percolating-hartmanis | 0.771 | 0.787 | 0.770 |  |
| `5ee02ffc` | worktree-squishy-humming-wigderson | 0.730 | 0.737 | 0.729 |  |
| `db91817c` | worktree-generic-tickling-matsumoto | 0.265 | 0.269 | 0.265 |  |
| `269c8ce6` | worktree-dreamy-forging-mccarthy | 0.923 | 0.943 | 0.923 |  |
| `988116c2` | worktree-compiled-discovering-shore | 0.370 | 0.377 | 0.370 |  |
| `a230439e` | worktree-snappy-crafting-meerkat | 0.742 | 0.750 | 0.742 |  |
| `87217461` | worktree-sharded-booping-grove | 0.875 | 0.890 | 0.875 |  |
| `d8b6184d` | worktree-dapper-enchanting-snowflake | 0.225 | 0.226 | 0.219 |  |
| `2f8d8c2c` | worktree-jiggly-dreaming-sketch | 0.895 | 0.906 | 0.895 |  |
| `c1203cc0` | worktree-cheerful-popping-pizza | 0.772 | 0.781 | 0.773 |  |
| `515b63b7` | worktree-fancy-baking-galaxy | 0.832 | 0.843 | 0.832 |  |
| `a6bdff66` | worktree-partitioned-dreaming-jellyfish | full | full | full | gate_config_changed: seldon.yaml |
| `fe627be1` | worktree-functional-floating-knuth | 0.087 | 0.087 | 0.087 |  |
| `48f69f64` | worktree-tranquil-prancing-acorn | 0.909 | 0.919 | 0.909 |  |
| `189c2da1` | worktree-composed-booping-origami | 0.022 | 0.022 | 0.022 |  |
| `895e8dc4` | worktree-frolicking-inventing-mist | 0.016 | 0.016 | 0.016 |  |
| `d6329bf1` | worktree-prancy-marinating-thimble | 0.757 | 0.765 | 0.757 |  |
| `fc61916d` | worktree-delightful-percolating-cray | 0.731 | 0.737 | 0.730 |  |
| `ed64e8b8` | worktree-melodic-launching-fairy | 0.086 | 0.086 | 0.086 |  |
| `672938c5` | worktree-inherited-zooming-yao | 0.263 | 0.263 | 0.263 |  |
| `741e3589` | worktree-twinkly-wondering-peach | 0.085 | 0.085 | 0.085 |  |
| `1b2dd8fb` | worktree-foamy-orbiting-map | 0.915 | 0.915 | 0.915 |  |
| `9cf555c0` | worktree-velvety-tumbling-haven | 0.085 | 0.085 | 0.085 |  |
