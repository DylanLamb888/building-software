# RELEASE: [project name]

The harden and ship gates. Each item is closed in one of two ways, and both need the Evidence line filled in:

- `[x]` done. Evidence: the command run and what it printed, the address checked, the report file, the date. "Looks fine" is not evidence.
- `[w]` waived by the owner. Evidence: the owner's reason, in their words, and the date.

An item marked done with an empty Evidence line counts as not done.

## Harden

Make it hard to break and hard to misuse, in development, before any real user arrives.

- [ ] **H1 Acceptance criteria.** Every line of CONTRACT.md §1 was checked by hand against the running system.
  - Evidence:
- [ ] **H2 Access control.** With two test accounts: a request with no login is refused by every protected interface, and account A cannot read or change account B's data. Checked against the real database rules, not only through the screens.
  - Evidence:
- [ ] **H3 Secrets.** The secret scan passes on the whole repository, no environment file is tracked by Git, and no server-only key name appears in any file sent to the browser (the built output was searched, not only the source).
  - Evidence:
- [ ] **H4 Bad input.** Each interface was sent missing, oversized and wrongly typed input and answered with its named contract error, not a crash or a raw stack trace.
  - Evidence:
- [ ] **H5 Dependencies.** The lockfile is committed, the audit command reports no known high or critical vulnerability, and every dependency has a stated reason in AUDIT_LOG.md.
  - Evidence:
- [ ] **H6 Contract review.** The `building-software:contract-reviewer` agent compared code to contract in a fresh context. Every finding is fixed or answered in writing.
  - Evidence:
- [ ] **H7 Breaker review.** The `building-software:breaker` agent tried to break access control, input handling and repeated requests. Every finding is fixed or answered in writing.
  - Evidence:
- [ ] **H8 Abuse and cost.** Every public interface has a rate limit, and every paid service has a spending cap or an alert set in its own dashboard.
  - Evidence:
- [ ] **H9 Platform checklists.** Each checklist named in ARCHITECTURE.md §9 was read again, and its items are listed below as P1, P2, ... with each one passed or waived.
  - Evidence:
- [ ] **H10 Login and encryption.** Login is the platform's or a well-known library's, and all encryption uses a standard library. Nothing home-made.
  - Evidence:

### Platform items

<!-- One line per item from each platform's official production checklist, in the same format: - [ ] **P1 Short name.** What the item requires. Then its Evidence line. Delete this comment when the items are listed. -->

## Ship

Put it in front of real users, and prove it can be watched and recovered.

- [ ] **S1 Two environments.** Development and production are separate, with separate data. The build session holds no production credential.
  - Evidence:
- [ ] **S2 Pipeline.** Every push runs `python3 .build/verify.py --ci` and a failed run blocks the release. Production changes only through this pipeline and approved migrations.
  - Evidence:
- [ ] **S3 Live check.** The main happy path was done by hand at the production address, with a real account.
  - Evidence:
- [ ] **S4 Monitoring.** An error raised on purpose in production appeared in the error monitor, with enough detail to find its cause, and the owner was alerted.
  - Evidence:
- [ ] **S5 Rollback.** A release was rolled back to the previous version once, on purpose, and the time it took is written here.
  - Evidence:
- [ ] **S6 Backup restore.** A backup of the production data was restored into a scratch database and the data was checked. A backup that has never been restored is not a backup. If nothing is stored, mark done and say so.
  - Evidence:
- [ ] **S7 People's data.** If PRD.md §8 is not "None": a privacy notice is published that matches §8, and one person's data can be deleted on request. The deletion was tried once. This is a minimum, not legal advice.
  - Evidence:
- [ ] **S8 One real user.** A person who did not build it completed the main task without help, and their session shows in the error monitor or logs.
  - Evidence:
