# risk policy

## low-risk examples

- run compaction on an obviously bloated session
- ask tools for filtered output instead of raw dumps
- stop repeated reads of the same file during one diagnosis
- keep responses concise when the user did not ask for detail
- skip irrelevant skill or reference loads

## high-risk examples

- edit gateway or agent config
- change cache retention or heartbeat defaults
- lower bootstrap or image limits in persistent config
- change shared skill metadata or tool exposure
- delete files, memory, or user content

## classification rule

If an action is persistent, shared, destructive, or could materially alter the task outcome, treat it as high-risk.
