# DESIGN: [project name]

<!-- The visual system. DESIGN_SPEC.md says what the interface does; this file says what it looks like, with values exact enough that two developers would make the same choices. Each value is a named token (a named value used everywhere, so a change is made in one place). -->

## 1. Direction
<!-- Two or three sentences on the feel. -->

## 2. Colour

| Token | Value | Used for |
|---|---|---|

## 3. Typography

| Token | Family | Size | Weight | Line height | Used for |
|---|---|---|---|---|---|

## 4. Spacing
<!-- The base unit and the standard steps built from it. -->

## 5. Shape and surface
<!-- Corner radius, borders, shadows, any texture or blur. -->

## 6. Motion
<!-- Durations, easing, what moves and what never moves. What changes under reduced-motion settings. -->

## 7. Components
<!-- For each shared component: its parts, its states (default, hover, focus, disabled), which tokens it uses. -->

## 8. Accessibility floor
<!-- Minimum contrast, visible focus, minimum touch target size, keyboard reachability. -->

---

## Review checklist (owner)

- [ ] Every colour, size and spacing value has a token name and one stated use.
- [ ] Equivalent elements use the same tokens everywhere.
- [ ] The accessibility floor has numbers, not adjectives.
- [ ] I can point at any element on screen and say which tokens it uses.
