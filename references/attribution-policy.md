# attribution policy

## goal

Show the user where savings came from without pretending to have more precision than the evidence supports.

## preferred categories

- history compaction
- tool output trimming
- duplicate-read avoidance
- skill or schema overhead avoidance
- cache preservation
- model right-sizing
- unattributed

## evidence levels

### exact

Use exact attribution only when you have direct before/after measurements or structured action-level counters.

### estimated

Use estimated attribution when the split is inferred from context detail, tool-output sizes, or planned-vs-actual steps.

### unsupported

Do not report unsupported attribution.

## allocation rules

- keep exact and estimated items separate when possible
- allow unattributed savings instead of forcing a split
- when one action dominates, mark it as primary source
- if the total attributed savings exceeds the measured total, scale down proportionally and label the split estimated
- only report up to three attribution lines in the default user-facing output
