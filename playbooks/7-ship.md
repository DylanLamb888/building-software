# Stage 7: Ship

**Goal:** put the system in front of real people, and prove it can be watched and recovered when something goes wrong.
**Produces:** `RELEASE.md` items S1 to S8, each with evidence.
**Gate:** `python3 .build/check_docs.py ship`

Shipping is not the deploy. Unit 1 already deployed. Shipping is showing that the live system is safe to rely on.

## Who does what

**Companion skill:** if `mattpocock-skills:wizard` is available, use it to write the owner's steps as a script they run themselves. The script asks the owner for each production value; no value is written into it.

Several steps here touch production, and the build session holds no production credential. For those, write out exactly what the owner should do, wait while they do it in the platform's own dashboard or through the pipeline, and record what they report or show. Do not ask the owner to paste a production secret into the conversation.

## Steps

1. **Run** `python3 .build/status.py --require ship`.
   Done when: it does not print BLOCKED.

2. **S1 Two environments.** Confirm development and production are separate, with separate data. Check the build session's environment files hold no production value (`python3 .build/verify.py` checks `production_markers`).
   Done when: both are named with their addresses, and the check passes.

3. **S2 Pipeline.** Confirm every push runs `python3 .build/verify.py --ci`, and that a failing run blocks the release. Prove it once: push a branch with a deliberately failing test and see the release refused. Then delete the branch.
   Done when: the red run and the refused release were seen, with a link or run number as evidence.

4. **S3 Live check.** At the production address, with a real account, do the main happy path by hand.
   Done when: the action and the result seen are written down.

5. **S4 Monitoring.** Set up an error monitor (a service that records every error with its details and alerts the owner) and make sure server logs are kept. Then cause one error in production on purpose, in a harmless way.
   Done when: the error appeared in the monitor with enough detail to find its cause, and the owner received the alert.

6. **S5 Rollback.** Return production to the previous release once, on purpose, using the platform's rollback. Then release the current version again.
   Done when: both were done, and the time the rollback took is written down.

7. **S6 Backup restore.** Take or find a backup of the production data. Restore it into a scratch database, never over production. Check a few known records are there.
   Done when: the restore was done and checked. If nothing is stored, the item says so.

8. **S7 People's data.** If `PRD.md` §8 is not "None": publish a privacy notice that says what is held, why, and who can see it, matching §8 exactly. Make sure one person's data can be deleted on request, and try it once with a test account.
   Done when: the notice's address is recorded and the deletion was seen to work. Tell the owner plainly: this is a minimum, not legal advice; if the product handles payments, health data, children's data, or users in places with strict privacy law, they should get proper advice before launch.

9. **S8 One real user.** A person who did not build it does the main task with no help.
   Done when: they finished it, what confused them is written down, and their session shows in the monitor or logs.

10. **Run the gate.** Show the output. Then read `playbooks/after-launch.md` with the owner.
    Done when: it prints `ship: complete`.

## Principles for this stage

### 1. Production is somewhere else
**Rule:** the place real users touch is separate from the place work happens, and nothing reaches it except through the release pipeline.
**Why:** experiments break things; that is their job. If experiments and users share a database, every experiment is a risk to real people. A separate production that only the pipeline can change means a mistake in development stays in development.
**Sketch:** the build session's database is a local copy with made-up data. The production database's address is not on the machine at all.
**Broken when:** someone fixes a problem by editing production directly, or a build session runs a command against live data.
**When not to apply:** a tool that runs only on your own machine for you alone.

### 2. You cannot fix what you cannot see
**Rule:** before users arrive, make sure every error is recorded with enough detail to find its cause, and that someone is told.
**Why:** users rarely report problems; they leave. Without a monitor, the first sign of a failure is silence. Proving it with a deliberate error matters, because monitoring that was set up but never fired is often not connected.
**Sketch:** a test error raised in production shows up in the monitor within a minute, with the request and the line of code.
**Broken when:** the only way to learn of an error is a user's message.
**When not to apply:** never, once anyone else depends on it.

### 3. Every release can be undone
**Rule:** know how to return to the previous version, and have done it once.
**Why:** some releases will be bad however careful the checks. What matters then is how long users are affected. With a practised rollback that is minutes. Without one it is however long a fix takes under pressure.
**Sketch:** one click or one command restores the last release, and it has been tried.
**Broken when:** the plan for a bad release is "fix it quickly".
**When not to apply:** changes to stored data cannot always be undone by rolling back code. That is why those go through reviewed migrations and backups.

### 4. A backup is real only after a restore
**Rule:** restore a backup into a scratch database and check the data, before relying on it.
**Why:** backups fail quietly: wrong schedule, wrong database, unreadable format, missing permission. The only test is to restore one. People have learned this on the day they needed the backup.
**Sketch:** last night's backup, restored to a throwaway database, shows yesterday's records.
**Broken when:** "the platform does backups" is the whole answer.
**When not to apply:** nothing is stored.

### 5. Release small and often, through a gate
**Rule:** every change reaches production the same way: pushed, checked automatically, released only if the checks pass.
**Why:** small releases are easy to check and easy to blame when something breaks. An automatic gate does not get tired or skip a step on a busy day. Teams that release small changes often have fewer failures and recover faster than teams that release rarely.
**Sketch:** one unit, one commit, one pipeline run, one release.
**Broken when:** releases are large, rare, and done by hand from someone's machine.
**When not to apply:** never.

### 6. Tell people what you hold, and let them remove it
**Rule:** say plainly what information about people is kept and why, and be able to delete one person's data when they ask.
**Why:** it is their information. It is also the law in many places, and the cost of adding deletion later, after the data has spread through tables and logs, is far higher than building it in.
**Sketch:** a short notice matching PRD §8, and one procedure that removes a user's rows everywhere.
**Broken when:** nobody can say everywhere a user's data is stored.
**When not to apply:** the product holds nothing about people, and PRD §8 says "None".

## Common failures at this stage

- Treating the first deploy as the launch, with no monitor and no rollback tried.
- Restoring a backup over production "to test it".
- The owner pasting a production key into the chat so the session can "just do it".
- A privacy notice copied from elsewhere that does not match what is actually stored.
