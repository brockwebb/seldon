# Filing from squiddy: a relative `shared_ontology.source` is resolved against the project directory by one reader and against the working directory by two

**Kind:** filing
**Filed by:** squiddy
**Date:** 2026-11-30. **Authored by:** Claude Code, squiddy REVIEW-004-F2 (finding F-12 of squiddy's REVIEW-004). A report, not a fix: nothing in seldon was changed.

## What squiddy found

squiddy's `seldon.yaml` still says `shared_ontology.source: /Users/brock/GitHub/seldon/ontology`, an absolute path on
one machine. SQ-161 already rewrote the other machine paths in that file (`dispatch.hive` and `dispatch.premises`) as
`{python}` and `../` words, which seldon SEL-063 and SEL-071 resolve. REVIEW-004 F-12 asked for the same change here. The
review said to check first whether seldon resolves a relative path in this key. It does, but not the same way in every
reader:

1. `seldon/paths.py` `resolve_ontology_root(configured_source, project_dir)` (used by `seldon/commands/ontology.py`) joins
   a relative source to `project_dir`. When that path is absent it falls back to the tree that ships beside the
   installed package.
2. `seldon/config.py` `get_shared_ontology_source(s)(config)` returns `Path(source) / vocabulary`, with no project
   directory. A relative source is therefore read against the process CWD. Its callers are `seldon/commands/verify.py`
   (the glossary check, about line 1101) and `seldon/commands/paper.py` (about line 683). Your 2026-09-04
   small-defects SUBRESULT, section 2.2, kept this on purpose because both callers ran with `project_dir = Path.cwd()`.
3. Neither reader anchors a `../` word to the project's primary checkout, as SEL-063 and SEL-071 do for the dispatch
   block. In a dispatcher worktree (`<primary>/.claude/worktrees/<name>/`), `../seldon/ontology` names
   `<primary>/.claude/worktrees/seldon/ontology`, which does not exist. Reader 1 then falls back to the packaged tree,
   which is correct here. Reader 2 gets a path that does not exist, and the glossary check reports "no
   vocabulary_rules.yaml found" (a warning).

So squiddy left the absolute path in place. A relative one would trade a machine path for a check that quietly
degrades in every worktree.

## What is asked

Make `shared_ontology.source` resolve the same way in every reader. The two `config.py` functions could take the
project directory and go through `resolve_ontology_root`. A `../` word could be anchored to the primary checkout, as
the dispatch block's are. When seldon has done that, squiddy will change its `seldon.yaml` line to the relative form in
a task of its own. Nothing else is asked.
