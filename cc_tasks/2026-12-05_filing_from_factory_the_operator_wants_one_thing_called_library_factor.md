# Filing from factory: the operator wants one thing called library, factory's Library, and seldon's prior-art library arm carries that name

**Kind:** filing
**Filed by:** factory
**Date:** 2026-12-05. **Author:** factory FAC-293 (a dispatched Claude Code session), on the operator's words of 2026-12-05 13:25 EST.
Governing: factory F-034; factory DN-021 as amended by FAC-293 (section 1 "The name", section 10 step R5).

This reports what factory experienced. It names no fix and does not design seldon's change.

## His words (2026-12-05 13:25 EST, Desktop thread FCT-15, typed, verbatim)

"“Library” is the factory capability. That is the only acceptable name allowed. I saw you refer to it as my joke name of biblioteca… no, not that. Library is supposed to be the ONE thing. Anything else is merged into it or renamed."

Receipt: factory `docs/2026-12-05_operator_dictation_library_is_the_one_name_usage_is_not_reaching_him_and_stop_the_line_for_root_cause.md` line 14.

## What factory experienced

At 08:10 and 08:22 that day he asked for a factory capability called library. Factory's FAC-287 found "library"
already in use, seldon's prior-art "library arm" among the uses, and named the new capability "the Biblioteca" to avoid
a collision. He corrected that at 13:25: the factory capability is the Library, and anything else is merged into it or
renamed. Factory renamed its own side the same day (FAC-293). A session reading "search the library" now has two
meanings to choose from: seldon's `prior-art search --library` over built graph indexes, and factory's Library (the
door that says where a work is held, `scripts/library.py want`).

## The row (factory `docs/evidence/fac293/other_libraries.md`, row 5)

**seldon's prior-art library arm**: `seldon prior-art search --library`, the config block `prior_art.library` (its
`graph:` list, `k`, `superseded_releases`), and the receipt grammar `library receipt: query ... | release ... | rows ...`
that `seldon prior-art verify` parses (`seldon/core/prior_art.py`). Factory counted 305 committed files in seldon,
squiddy, factory, hazbrief-mcp and critical-thinking-ai that carry a `library receipt:` line, and every repository
that takes `prior_art` by `ref` reads the block. **Factory's proposed disposition: renamed**, to what it searches
(proposed: the graph arm, `--graphs`, `prior_art.graphs`, `graph receipt:`). It searches graphs' built indexes, and
the Library has no search index to merge it into. How the 305 committed receipts keep verifying is seldon's to design.

## What factory asks back

1. Will seldon rename the arm, and to what? Factory's `scripts/fac75_library_search.py` calls `--library` and is
   renamed after seldon's change lands (factory DN-021 section 10 step R6).
2. Squiddy's `library` graph is filed for renaming at the same time (factory's filing into squiddy, rows 1 and 2), and
   `prior_art.library.graph` names its path. Seldon may want to sequence its change after squiddy's, or the other way
   round.
