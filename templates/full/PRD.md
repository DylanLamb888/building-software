# PRD: [project name]

<!-- Product requirements document. It answers: who is this for, what problem does it solve, what is in and out of scope, and how do we know it succeeded. It says nothing about how the thing is built. Write it by interviewing the owner one question at a time. Keep it to one or two pages. Delete every guidance comment like this one once its section is written; the frame gate stays open while any remain. -->

## 1. Vision
<!-- Two or three sentences. What this is and why it should exist. -->

## 2. Users
<!-- One to three concrete people in a real situation, not demographics. For each: who they are, what they are trying to do, what gets in the way today. -->

## 3. Problem
<!-- The one problem this solves, in the user's words. -->

## 4. Features

### Must have
<!-- Without these the product does not solve the problem. Each is one line and can be checked. -->

### Should have
<!-- Valuable, but the first release works without them. -->

### Nice to have
<!-- Ideas. Not built until every must-have is done and verified. Write "None" if there are none. -->

## 5. Out of scope
<!-- What this will not do, written down so nobody builds it by accident. As important as the feature list. -->

## 6. Constraints
<!-- Limits from outside: platforms it must run on, services it must use, budget, deadline, how many users at once. Do not choose the stack here. The stack is chosen in ARCHITECTURE.md from these constraints. -->

## 7. Success criteria
<!-- Measurable and checkable by hand. "A signed-in user sees their 50 most recent messages within 5 seconds", not "the inbox works well". These become the acceptance criteria in CONTRACT.md §1. -->

## 8. Data we hold about people
<!-- Every piece of information about a real person that this product stores or passes on: names, email addresses, messages, payment details, locations, login tokens. For each: what it is, why it is needed, who can see it. If the product holds none, write "None". If this list is not empty, the ship gate requires a privacy notice and a way to delete a person's data. -->

---

## Review checklist (owner)

- [ ] The vision describes the product I actually want.
- [ ] Each user is a concrete person with a situation, not a category.
- [ ] Every must-have is truly required for the first release.
- [ ] The out-of-scope list names the things I was tempted to include.
- [ ] Every success criterion can be checked by hand, and I know how.
- [ ] Section 8 lists every piece of personal information, or says "None".
- [ ] I can explain each section without reading it.
