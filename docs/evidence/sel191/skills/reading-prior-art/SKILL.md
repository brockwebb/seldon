---
name: reading-prior-art
description: Read the field's problem decomposition before building in a mature domain. Use before designing or building a system in a domain with published prior art (entity resolution, record linkage, retrieval, clustering, anything with decades of papers), or when a setup feels too novel for the standard parts to apply.
---

# Read the Prior Art Before Building in a Mature Domain

Moved from `~/GitHub/CLAUDE.md` section 7.5 (SEL-191). The section number still resolves there to a pointer here.

The file-reading discipline (`~/GitHub/CLAUDE.md` section 14: never overwrite a file you haven't read) applies to *literature* exactly as it applies to *files*. Before building a system in a domain with mature prior art (entity resolution, record linkage, retrieval, clustering — anything with decades of papers), spend the cheap hour reading the domain's **problem decomposition** first, specifically to separate what is genuinely novel in your configuration from what is a solved sub-problem you are about to re-derive at full cost.

**A novel configuration does not make the sub-problems novel.** A genuinely unusual setup (local-only, no reference KB, graph-native, personal scale) licenses re-examining the field's *prescriptions*, which may not fit your constraints. It does **not** license re-deriving the field's *decomposition*, which is usually constraint-independent. The trap: letting real novelty-of-the-whole convince you the standard parts don't apply to you. They almost always do.

**The sequencing rule: cheap read before expensive build.** Reading "geometric similarity cannot separate homonyms that share documents" is one hour. Discovering it by watching three successive gates fail is two-plus hours of build plus the false confidence of shipping a flawed component. The understanding from *feeling* a failure is real, but "I had to feel it to learn it" is also the universal excuse for never reading first. Test which applies: *could one hour of reading the domain survey before building have produced the same understanding at a quarter the cost?* If yes, the rediscovery was waste. If the finding is genuinely specific to your data and absent from the literature, it is earned — capture it. Both can be true in one exercise; don't let the earned part launder the wasted part.

`~/GitHub/CLAUDE.md` section 7 covers evaluating *tools*. This covers the *conceptual decomposition of the problem itself*. "We read how the field frames this and adopted or rejected its decomposition because Y" is the required artifact. "Our situation felt special so we started building" is not.
