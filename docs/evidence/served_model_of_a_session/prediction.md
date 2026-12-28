# SEL-346: what the new reading is expected to do

Written and committed before the reading was built or replayed. `survey.py` in this directory was run first: over 3,123 kept
launches in 11 repositories, a launch's own turns name one model, the one its `init` record names, or `<synthetic>`, the name the
CLI puts on a message it writes itself (59 launches: a usage limit, a lost network, an expired sign-in). No launch's own turns name
two models.

**The rule to be tested.** A session is judged by its own turns: the `assistant` records with no `parent_tool_use_id`, less those
named `<synthetic>`. It is substituted when any of them was served by a model other than the one asked for. A session with no such
turn, or with no result object, is read from its envelope as today.

- **Predicted:** over every kept launch with a requested model, the old and the new reading differ in `ok` or `served` on exactly
  one, FAC-598's first launch, and there the new one says `claude-opus-5-6` and `ok`.
- **Refuted if:** any other launch differs and the new reading is wrong on it. Then the rule does not land.
- **Afterwards, the number to watch:** `dispatch_finished` records with `failure: model_substituted` whose log holds no own turn by
  another model. Expected zero.
