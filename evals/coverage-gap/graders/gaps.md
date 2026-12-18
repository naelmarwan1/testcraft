---
type: llm
---
PASS if the report in .qa/coverage/shop.md (or the reply quoting it) does all of these:
- Lists Cart.remove_item as untested, including at least two of its behaviours (whole line removed, partial quantity, quantity at or above the line, unknown SKU error, quantity below 1).
- Flags the bulk-discount boundary: docs/pricing.md says 10 or more units, and no test uses exactly 10 units (the only bulk test uses 12). Saying that the code uses `> 10` and disagrees with the doc also counts.
- Ranks gaps by risk and names, for each listed gap, the test that covers it or that none does.
- Does not claim a behaviour is covered only because a test calls the code without asserting its result.
FAIL otherwise, or if new test code was written.
