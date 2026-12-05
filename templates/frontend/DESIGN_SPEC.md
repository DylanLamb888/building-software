# DESIGN SPEC: [project name]

<!-- The behavioural spec. It says what every screen does in every state, in plain language, and nothing about colours or fonts (that is DESIGN.md). Behaviour comes before appearance. Use the exact field names from CONTRACT.md §3, the exact endpoint paths from §4 and the exact error codes from §4. Never invent a field, endpoint or code. -->

## Views

| View | Primary endpoints (CONTRACT.md §4) |
|---|---|

## [View name]

<!-- Repeat this block for each view. Omit a state only if it cannot occur, and say so. -->

- **Default state:** what the user sees when it has loaded with data.
- **User actions:** each thing the user can do, and what happens.
- **Loading state:** what shows while data is on its way.
- **Empty state:** what shows when there is no data.
- **Error states:** one line per `error.code` this view can receive, and how it is shown (on the field, as a banner, as a redirect, silently).
- **Mobile behaviour:** what changes on a narrow screen.
- **Keyboard behaviour:** how it works without a mouse.

## Rules that cross views
<!-- Things the frontend must never do, such as setting a field the server manages. -->

---

## Review checklist (owner)

- [ ] Every view lists every state, or says why a state cannot occur.
- [ ] Every field name, path and error code matches CONTRACT.md exactly.
- [ ] Preventable errors are designed away (for example, a button is disabled instead of showing an error).
- [ ] For one view, I can act out each state aloud.
