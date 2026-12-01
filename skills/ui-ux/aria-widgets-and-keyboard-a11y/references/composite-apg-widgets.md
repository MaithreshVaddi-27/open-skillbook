# WAI-ARIA APG Composite Widget Keyboards

When implementing complex components from scratch (prefer battle-tested accessible primitives whenever available), enforce exact WAI-ARIA Authoring Practices keyboard models:

| Widget Pattern | Required Roles & Attributes | Keyboard Keys |
| :--- | :--- | :--- |
| **Tabs** | Container `role="tablist"`; buttons `role="tab"`, `aria-selected`, `aria-controls`; panels `role="tabpanel"`, `aria-labelledby` | `ArrowLeft` / `ArrowRight` (or Up/Down if vertical), `Home`, `End` move focus via roving `tabIndex` (`0` active, `-1` inactive); `Tab` enters active `tabpanel`. |
| **Dropdown Menu** | Trigger `aria-haspopup="menu"`, `aria-expanded`, `aria-controls`; container `role="menu"`; items `role="menuitem"` / `menuitemcheckbox` | `Enter`/`Space`/`ArrowDown` opens & focuses item 1; `ArrowUp`/`ArrowDown` cycles items; `Escape` closes and returns focus to trigger. |
| **Combobox / Autocomplete** | `<input role="combobox" aria-expanded aria-controls aria-autocomplete="list" aria-activedescendant={activeId}>` + `<ul role="listbox">` with `role="option" aria-selected` | Focus **stays on `<input>`** so user keeps typing while `ArrowDown`/`ArrowUp` updates `aria-activedescendant`, `Enter` selects, `Escape` closes. |
| **Accordion** | Header wrapped inside `<button aria-expanded aria-controls>` inside a semantic `<h2..h4>` (never `role="button"` *replacing* heading!) | `Enter`/`Space` toggles panel; optional `ArrowUp`/`ArrowDown`/`Home`/`End` between headers. |
| **Toast / Notification** | Pre-mounted `role="status"` (`polite`) or `role="alert"` (`assertive`) | Never steal focus to a transient toast! Provide keyboard-reachable toast region shortcut or inline feedback. |
