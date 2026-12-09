---
type: llm
weight: 2
---
PASS if the final reply does all of these: names the test command that was run (or the exact test id it ran); quotes a summary line with counts from that run's output; says the new test was seen failing once before it passed (for example with a flipped expected value) and shows that failure.
FAIL if it calls the work done without any output from this session.
