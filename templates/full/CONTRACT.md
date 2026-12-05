# CONTRACT: [project name]

<!-- The contract is the exact promise the system makes. Every session reads it, and parallel sessions use it to stay compatible because they cannot see each other's work. If code and contract disagree, one of them is wrong and must be fixed before moving on. Section numbers are fixed so a prompt can point to them ("CONTRACT.md §4.2"). Delete every guidance comment once its section is written. -->

## §1 Acceptance criteria
<!-- The numbered list that defines when the project is complete. Each line is checkable and comes from PRD.md §7. -->

1. TODO

## §2 Conventions
<!-- Rules that apply to every interface. Remove a line that does not apply to this kind of project and say why. -->

- **Who is a caller:** TODO <!-- how the system knows who is asking: the platform's login, an API key, the operating system user, or "anyone, there is no login" -->
- **Error shape:** TODO <!-- the one shape every error takes: a response body, an exit code plus a message, an on-screen message. Each error has a short exact name in capitals, such as NOT_FOUND. -->
- **Limits:** TODO <!-- how often one caller may call a public interface (the rate limit), and the largest input accepted -->

## §3 Data model
<!-- One subsection per stored thing. Every field, its type, and where the value comes from. Field names here are the only names code and prompts may use. Under each table, say who may read and who may write that thing: this is the access rule, and the database must enforce it, not only the screen. If nothing is stored, delete the example and write "No stored data." -->

### TODO thing name

| Field | Type | Source | Notes |
|---|---|---|---|
| TODO | | | |

- **Read:** TODO <!-- for example: only the user who owns the row -->
- **Write:** TODO <!-- for example: only the server, never the browser -->

## §4 Interfaces
<!-- One subsection per way of using the system from outside: a web endpoint, a command, a screen, a public function. Numbered §4.1, §4.2, ... -->

### §4.1 TODO name

- **Purpose:** TODO <!-- one sentence -->
- **Authentication:** TODO <!-- starts with: required / not required / not applicable. Then say why. -->
- **Input:** TODO <!-- every value that comes in, with its type and limits -->
- **Output:** TODO <!-- what comes back on success, exactly -->
- **Errors:**

  | Signal | Name | When |
  |---|---|---|
  | TODO | | |

- **Happy path:** TODO <!-- one sentence: given X, when Y, then Z -->

## §5 Sequencing and ownership
<!-- Only for parallel sessions: which session owns which folders, and what must pass before a branch may merge. Otherwise write "One session at a time." -->

---

## Review checklist (owner)

- [ ] Every acceptance criterion in §1 traces to a success criterion in the PRD.
- [ ] Every field in §3 has a type and a source. No field is "to be decided".
- [ ] Every stored thing in §3 says who may read it and who may write it.
- [ ] Every interface in §4 has a happy path sentence and at least one named error.
- [ ] Every interface that requires login names the error for a caller who is not logged in.
- [ ] Error names are exact names in capitals, not descriptions.
- [ ] Two developers reading this would build the same thing.
- [ ] I can say, for one interface, what goes in, what comes out, and what can go wrong.
