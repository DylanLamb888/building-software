# After launch

**Read this when:** `status.py` reports every gate passed or waived.

The gates got the system live safely. These habits keep it that way. None is a gate; go through the list with the owner once at launch and again whenever the product changes in a real way.

## Every change

- A new feature is a new unit in `BUILD_SEQUENCE.md`, with its proof named first, built through the same loop (`playbooks/5-build.md`). If it changes a promise, change `CONTRACT.md` first.
- A bug fix starts with a test that fails because of the bug (`playbooks/debugging.md`).
- Every change goes through the pipeline. Nothing is edited in production by hand.
- A change to the structure of stored data is a migration: written, reviewed by the owner, tried on a copy of the data first, and released with a backup taken just before.

## Every week, while people use it

- Read the error monitor. An error seen three times is a bug; make it a unit.
- Run the audit command. Update dependencies that have a known vulnerability, one at a time, through the pipeline.
- Look at what each paid service has cost against its cap.

## Every few months

- Restore a backup into a scratch database again.
- Fetch the platform checklists again and compare them with `RELEASE.md`. Platforms change their advice.
- Replace long-lived keys with new ones (rotate them), and remove access nobody uses.
- Read `ARCHITECTURE.md`. If it no longer matches the code, fix whichever is wrong.

## When something goes wrong in production

1. Stop the harm first: roll back to the last good release. Fix forward only when rolling back cannot help.
2. Tell affected users plainly what happened, if their data or their work was affected.
3. Then find the cause with `playbooks/debugging.md`, write the test, fix it, release it.
4. Write a short entry in `AUDIT_LOG.md`: what happened, how it was noticed, the cause, what now prevents it. Blame the gap in the system, not the person.

## Ideas to learn next, when the product needs them

Each of these solves a problem you will recognise when it arrives. Do not add one before then.

- **Feature flags:** release code switched off, then turn it on for a few users first.
- **Staging environment:** a third environment that mirrors production, for trying releases and migrations.
- **Load testing:** find how many users the system holds before it slows.
- **Timeouts, retries and circuit breakers:** keep one slow outside service from stalling everything.
- **Queues and background jobs:** do slow work after answering the user.
- **Structured logs and tracing:** follow one request through every part.
- **Service level objectives:** agree how reliable is reliable enough, and measure it.
