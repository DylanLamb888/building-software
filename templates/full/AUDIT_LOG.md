# AUDIT LOG: [project name]

One entry per unit, written at the end of the unit, newest last. Waivers, reviewer reports and release checks get entries too. Record what actually happened, including what failed first.

Entry format:

```
## Unit N: name — YYYY-MM-DD

**Verify:** MECHANICAL CHECKS PASSED / UNIT FAILED (what failed, the cause, the fix)
**Run-it check:** the action taken and the real result seen.
**Tests added:** each test, the contract line it checks, and the failure message seen before the code existed.
**Access tests:** which tests prove "not logged in is refused" and "user A cannot reach user B's data", or why none apply.
**New dependencies:** each one and why it is needed, or "none".
**Commit:** hash and message, or "not committed".

**Review:** up to three principles that applied, each with the file where it shows. Any problem found and what was done.
**Three standards:** scale / security / understanding, one line each.
**Not verified:** anything that was not checked, and why.
```

---
